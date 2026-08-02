import csv
import time
from tabu_search import compute_cost   


# =============================================================================
# LOAD SCHEDULES
# =============================================================================
def load_schedule(path: str) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# =============================================================================
# 1. FEASIBILITY EVALUATION
# Binary: F(S) = 1 if no hard constraint violations, 0 otherwise
# =============================================================================
def evaluate_feasibility(schedule: list[dict], data: dict) -> dict:
    # Check all 7 hard constraints on a schedule.
    # Returns a dict with per-constraint pass/fail and overall feasibility.
    course_valid_rooms = data["course_valid_rooms"]
    course_instructors = data["course_instructors"]
    room_capacity      = data["room_capacity"]
    block_size         = data["block_size"]
    block_courses      = data["block_courses"]

    results = {
        "HC1_unique_assignment":     True,
        "HC2_no_block_conflict":     True,
        "HC3_no_room_conflict":      True,
        "HC4_no_instructor_conflict":True,
        "HC5_room_type_compatible":  True,
        "HC6_room_capacity":         True,
        "HC7_instructor_qualified":  True,
    }
    violations = {k: [] for k in results}

    seen_block_course = set()
    seen_block_slot   = set()
    seen_room_slot    = set()
    seen_instr_slot   = set()

    for e in schedule:
        block  = e["block"];  course = e["course"]
        day    = e["day_pair"]; tslot = e["time_slot"]
        room   = e["room"];   instr  = e["instructor"]

        # HC1
        bc = (block, course)
        if bc in seen_block_course:
            results["HC1_unique_assignment"] = False
            violations["HC1_unique_assignment"].append(f"{block}/{course} assigned twice")
        seen_block_course.add(bc)

        # HC2
        bs = (block, day, tslot)
        if bs in seen_block_slot:
            results["HC2_no_block_conflict"] = False
            violations["HC2_no_block_conflict"].append(f"{block} @ {day} {tslot}")
        seen_block_slot.add(bs)

        # HC3
        rs = (room, day, tslot)
        if rs in seen_room_slot:
            results["HC3_no_room_conflict"] = False
            violations["HC3_no_room_conflict"].append(f"Room {room} @ {day} {tslot}")
        seen_room_slot.add(rs)

        # HC4
        is_ = (instr, day, tslot)
        if is_ in seen_instr_slot:
            results["HC4_no_instructor_conflict"] = False
            violations["HC4_no_instructor_conflict"].append(f"{instr} @ {day} {tslot}")
        seen_instr_slot.add(is_)

        # HC5
        if room not in course_valid_rooms.get(course, []):
            results["HC5_room_type_compatible"] = False
            violations["HC5_room_type_compatible"].append(f"{course} in {room}")

        # HC6
        if room_capacity.get(room, 0) < block_size.get(block, 0):
            results["HC6_room_capacity"] = False
            violations["HC6_room_capacity"].append(
                f"{room} cap={room_capacity.get(room,0)} < block {block} size={block_size.get(block,0)}"
            )

        # HC7
        if instr not in course_instructors.get(course, []):
            results["HC7_instructor_qualified"] = False
            violations["HC7_instructor_qualified"].append(f"{instr} not qualified for {course}")

    # HC1 completeness — all block-courses assigned
    assigned = {(e["block"], e["course"]) for e in schedule}
    required = {(b, c) for b, cs in block_courses.items() for c in cs}
    missing  = required - assigned
    if missing:
        results["HC1_unique_assignment"] = False
        for pair in missing:
            violations["HC1_unique_assignment"].append(f"Missing assignment: {pair}")

    feasible = all(results.values())
    return {
        "feasible":   feasible,
        "F_S":        1 if feasible else 0,
        "per_constraint": results,
        "violations": violations,
    }


# =============================================================================
# 2. SCHEDULE QUALITY (penalty cost function)
# C(S) = sum of w_i * v_i for all soft constraints
# =============================================================================
def evaluate_quality(schedule: list[dict], data: dict) -> dict:
    # Compute C(S) and break it down per soft constraint.
    from tabu_search import (
        W_OVERLOAD, W_PROPOSED_MATCH, W_SPREAD, W_BALANCE,
        W_INSTR_BALANCE, W_CONSECUTIVE, W_IDLE, W_GAP
    )

    course_units       = data["course_units"]
    max_teaching_units = data["max_teaching_units"]
    course_type        = data["course_type"]
    block_courses      = data["block_courses"]
    days               = data["days"]
    time_slots         = data["time_slots"]
    proposed_schedule  = data["proposed_schedule"]
    all_instructors    = data["all_instructors"]
    course_instructors = data["course_instructors"]
    all_courses        = data["all_courses"]

    by_instr = {}
    by_block = {}
    assigned_set = set()
    for e in schedule:
        by_instr.setdefault(e["instructor"], []).append(e)
        by_block.setdefault(e["block"],      []).append(e)
        assigned_set.add((e["block"], e["course"], e["day_pair"], e["time_slot"]))

    time_slot_index = {ts: i for i, ts in enumerate(time_slots)}

    # SC1
    sc1 = sum(
        W_OVERLOAD * max(0, sum(course_units.get(e["course"], 3) for e in entries)
                         - max_teaching_units.get(instr, 12))
        for instr, entries in by_instr.items()
    )

    # SC2
    sc2 = 0
    for (course, block), proposed_slots in proposed_schedule.items():
        if block not in block_courses: continue
        if course not in block_courses.get(block, []): continue
        for p_day, p_tslot in proposed_slots:
            if (block, course, p_day, p_tslot) in assigned_set:
                sc2 -= W_PROPOSED_MATCH

    # SC3
    sc3 = 0
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for block, entries in by_block.items():
            if len(block_courses.get(block, [])) <= 1: continue
            c0 = sum(1 for e in entries if e["day_pair"] == d0)
            c1 = sum(1 for e in entries if e["day_pair"] == d1)
            sc3 += W_SPREAD * abs(c0 - c1)

    # SC4
    sc4 = 0
    for block, entries in by_block.items():
        courses = block_courses.get(block, [])
        has_prof    = any(course_type.get(c) == "prof"     for c in courses)
        has_nonprof = any(course_type.get(c) == "non_prof" for c in courses)
        if not has_prof or not has_nonprof: continue
        for day in days:
            types = {course_type.get(e["course"]) for e in entries if e["day_pair"] == day}
            if len(types) == 1:
                sc4 += W_BALANCE

    # SC5
    sc5 = 0
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for instr, entries in by_instr.items():
            c0 = sum(1 for e in entries if e["day_pair"] == d0)
            c1 = sum(1 for e in entries if e["day_pair"] == d1)
            sc5 += W_INSTR_BALANCE * abs(c0 - c1)

    # SC6
    sc6 = 0
    for instr, entries in by_instr.items():
        for day in days:
            taught = {e["time_slot"] for e in entries if e["day_pair"] == day}
            for i, j in [(0, 1), (2, 3)]:
                if time_slots[i] in taught and time_slots[j] in taught:
                    sc6 += W_CONSECUTIVE

    # SC7
    sc7 = 0
    assigned_instrs = {e["instructor"] for e in schedule}
    for instr in all_instructors:
        if instr not in assigned_instrs:
            has_section = any(
                instr in course_instructors.get(c, [])
                and any(c in block_courses.get(b, []) for b in block_courses)
                for c in all_courses
            )
            if has_section:
                sc7 += W_IDLE

    # SC8
    sc8 = 0
    for block, entries in by_block.items():
        for day in days:
            day_entries = [e for e in entries if e["day_pair"] == day]
            if not day_entries: continue
            slots = {time_slot_index.get(e["time_slot"], -1) for e in day_entries}
            slots.discard(-1)
            has_morning   = bool(slots & {0, 1})
            has_afternoon = bool(slots & {2, 3})
            if not has_morning or not has_afternoon: continue
            if not {0, 1}.issubset(slots): sc8 += W_GAP
            if not {2, 3}.issubset(slots): sc8 += W_GAP

    total = sc1 + sc2 + sc3 + sc4 + sc5 + sc6 + sc7 + sc8

    return {
        "C_S":       total,
        "breakdown": {
            "SC1_teaching_overload":   sc1,
            "SC2_proposed_match":      sc2,
            "SC3_day_spread":          sc3,
            "SC4_prof_balance":        sc4,
            "SC5_instructor_balance":  sc5,
            "SC6_consecutive":         sc6,
            "SC7_idle_instructors":    sc7,
            "SC8_cross_lunch_gaps":    sc8,
        }
    }


# =============================================================================
# 3. OPTIMIZATION IMPROVEMENT
# Delta = C(S_cp) - C(S_final)
# % improvement = (Delta / |C(S_cp)|) * 100
# =============================================================================
def evaluate_improvement(cp_cost: float, final_cost: float) -> dict:
    absolute = cp_cost - final_cost
    pct = (absolute / abs(cp_cost) * 100) if cp_cost != 0 else 0.0
    return {
        "C_S_cp":              cp_cost,
        "C_S_final":           final_cost,
        "absolute_improvement": absolute,
        "pct_improvement":     pct,
        "improved":            absolute > 0,
    }


# =============================================================================
# 4. RUNTIME PERFORMANCE
# T_total = T_cpsat + T_tabu
# =============================================================================
def evaluate_runtime(cp_wall_time: float, tabu_wall_time: float) -> dict:
    return {
        "T_cpsat":  cp_wall_time,
        "T_tabu":   tabu_wall_time,
        "T_total":  cp_wall_time + tabu_wall_time,
    }


# =============================================================================
# VIOLATION COUNTS 
# =============================================================================
def count_violations(schedule: list[dict], data: dict) -> dict:
    # Count actual soft constraint violations per SC.
    course_units       = data["course_units"]
    max_teaching_units = data["max_teaching_units"]
    course_type        = data["course_type"]
    block_courses      = data["block_courses"]
    days               = data["days"]
    time_slots         = data["time_slots"]
    proposed_schedule  = data["proposed_schedule"]
    all_instructors    = data["all_instructors"]
    course_instructors = data["course_instructors"]
    all_courses        = data["all_courses"]

    by_instr = {}
    by_block = {}
    assigned_set = set()
    for e in schedule:
        by_instr.setdefault(e["instructor"], []).append(e)
        by_block.setdefault(e["block"],      []).append(e)
        assigned_set.add((e["block"], e["course"], e["day_pair"], e["time_slot"]))

    time_slot_index = {ts: i for i, ts in enumerate(time_slots)}

    sc1_v = sum(
        1 for instr, entries in by_instr.items()
        if sum(course_units.get(e["course"], 3) for e in entries) > max_teaching_units.get(instr, 12)
    )
    sc2_v = sum(
        1 for (course, block), slots in proposed_schedule.items()
        if block in block_courses and course in block_courses.get(block, [])
        for p_day, p_tslot in slots
        if (block, course, p_day, p_tslot) not in assigned_set
    )
    sc3_v = 0
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for block, entries in by_block.items():
            if len(block_courses.get(block, [])) <= 1: continue
            c0 = sum(1 for e in entries if e["day_pair"] == d0)
            c1 = sum(1 for e in entries if e["day_pair"] == d1)
            if abs(c0 - c1) > 0: sc3_v += 1

    sc4_v = 0
    for block, entries in by_block.items():
        courses = block_courses.get(block, [])
        has_prof    = any(course_type.get(c) == "prof"     for c in courses)
        has_nonprof = any(course_type.get(c) == "non_prof" for c in courses)
        if not has_prof or not has_nonprof: continue
        for day in days:
            types = {course_type.get(e["course"]) for e in entries if e["day_pair"] == day}
            if len(types) == 1: sc4_v += 1

    sc5_v = 0
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for instr, entries in by_instr.items():
            if abs(sum(1 for e in entries if e["day_pair"] == d0) -
                   sum(1 for e in entries if e["day_pair"] == d1)) > 0:
                sc5_v += 1

    sc6_v = 0
    for instr, entries in by_instr.items():
        for day in days:
            taught = {e["time_slot"] for e in entries if e["day_pair"] == day}
            for i, j in [(0, 1), (2, 3)]:
                if time_slots[i] in taught and time_slots[j] in taught:
                    sc6_v += 1

    sc7_v = 0
    assigned_instrs = {e["instructor"] for e in schedule}
    for instr in all_instructors:
        if instr not in assigned_instrs:
            if any(instr in course_instructors.get(c, [])
                   and any(c in block_courses.get(b, []) for b in block_courses)
                   for c in all_courses):
                sc7_v += 1

    sc8_v = 0
    for block, entries in by_block.items():
        for day in days:
            day_entries = [e for e in entries if e["day_pair"] == day]
            if not day_entries: continue
            slots = {time_slot_index.get(e["time_slot"], -1) for e in day_entries}
            slots.discard(-1)
            has_morning   = bool(slots & {0, 1})
            has_afternoon = bool(slots & {2, 3})
            if not has_morning or not has_afternoon: continue
            if not {0, 1}.issubset(slots) or not {2, 3}.issubset(slots):
                sc8_v += 1

    return {
        "SC1_instructors_overloaded":      sc1_v,
        "SC2_proposed_slots_unmatched":    sc2_v,
        "SC3_blocks_with_day_imbalance":   sc3_v,
        "SC4_unbalanced_subject_days":     sc4_v,
        "SC5_instructors_day_imbalanced":  sc5_v,
        "SC6_consecutive_teaching_pairs":  sc6_v,
        "SC7_idle_instructors":            sc7_v,
        "SC8_cross_lunch_violations":      sc8_v,
    }




# =============================================================================
# POSITIVE QUALITY SCORES
# Satisfaction rate per SC = 1 - (violations / max_possible_violations)
# Overall quality = weighted average across all SCs
# =============================================================================
def compute_quality_scores(violations: dict, data: dict) -> dict:
    # Convert violation counts to positive satisfaction rates (0-100%).
    block_courses     = data["block_courses"]
    all_instructors   = data["all_instructors"]
    all_blocks        = data["all_blocks"]
    days              = data["days"]
    all_courses       = data["all_courses"]
    proposed_schedule = data["proposed_schedule"]

    max_violations = {
        "SC1_instructors_overloaded":     len(all_instructors),
        "SC2_proposed_slots_unmatched":   sum(len(v) for v in proposed_schedule.values()),
        "SC3_blocks_with_day_imbalance":  len([b for b, cs in block_courses.items() if len(cs) > 1]) * len(days),
        "SC4_unbalanced_subject_days":    len(all_blocks) * len(days),
        "SC5_instructors_day_imbalanced": len(all_instructors),
        "SC6_consecutive_teaching_pairs": len(all_instructors) * len(days) * 2,
        "SC7_idle_instructors":           len(all_instructors),
        "SC8_cross_lunch_violations":     len(all_blocks) * len(days),
    }

    scores = {}
    for sc, max_v in max_violations.items():
        actual = violations.get(sc, 0)
        scores[sc] = round((1 - actual / max_v) * 100, 1) if max_v > 0 else 100.0

    # Overall quality = simple average across all SCs
    scores["overall"] = round(sum(scores[sc] for sc in max_violations) / len(max_violations), 1)
    return scores

# =============================================================================
# PRINT REPORT
# =============================================================================
def print_report(
    feasibility_cp:    dict,
    feasibility_final: dict,
    quality_cp:        dict,
    quality_final:     dict,
    improvement:       dict,
    runtime:           dict,
    violations_cp:     dict,
    violations_final:  dict,
    data:              dict,
):
    W = 62
    print("\n" + "="*W)
    print("  CP-TABU MODEL EVALUATION REPORT")
    print("="*W)

    # ── 1. Feasibility ──────────────────────────────────────────
    print(f"\n{'─'*W}")
    print("  1. FEASIBILITY EVALUATION")
    print(f"{'─'*W}")

    for label, feas in [("CP-SAT Schedule", feasibility_cp),
                         ("Tabu Search Schedule", feasibility_final)]:
        status = "FEASIBLE  [F(S) = 1]" if feas["feasible"] else "INFEASIBLE  [F(S) = 0]"
        print(f"\n  {label}: {status}")
        for hc, passed in feas["per_constraint"].items():
            icon = "[PASS]" if passed else "[FAIL]"
            print(f"    {icon}  {hc}")
            if not passed:
                for v in feas["violations"][hc][:3]:
                    print(f"         → {v}")

    # ── 2. Schedule Quality ─────────────────────────────────────
    print(f"\n{'─'*W}")
    print("  2. SCHEDULE QUALITY  C(S)")
    print(f"{'─'*W}")
    print(f"\n  {'Soft Constraint':<35} {'CP-SAT':>10} {'Tabu':>10} {'Δ':>10}")
    print(f"  {'─'*55}")

    total_cp = total_final = 0
    for sc in quality_cp["breakdown"]:
        v_cp    = quality_cp["breakdown"][sc]
        v_final = quality_final["breakdown"][sc]
        delta   = v_cp - v_final
        total_cp    += v_cp
        total_final += v_final
        arrow = "↓" if delta > 0 else ("↑" if delta < 0 else "–")
        print(f"  {sc:<35} {v_cp:>10.1f} {v_final:>10.1f} {arrow}{abs(delta):>8.1f}")

    print(f"  {'─'*55}")
    print(f"  {'TOTAL  C(S)':<35} {total_cp:>10.1f} {total_final:>10.1f}")

    # ── Violation counts ─────────────────────────────────────────────────────
    print(f"\n  Violation counts (number of occurrences):")
    print(f"  {'Soft Constraint':<35} {'CP-SAT':>8} {'Tabu':>8}")
    print(f"  {'─'*52}")
    for sc in violations_cp:
        v_cp    = violations_cp[sc]
        v_final = violations_final[sc]
        print(f"  {sc:<35} {v_cp:>8} {v_final:>8}")

    # ── Positive Quality Scores ─────────────────────────────────────────────────────
    print(f"\n  Positive satisfaction scores (higher = better):")
    print(f"  {'Soft Constraint':<35} {'CP-SAT':>8} {'Tabu':>8} {'Δ':>8}")
    print(f"  {'─'*60}")

    # Compute quality scores
    qs_cp    = compute_quality_scores(violations_cp, data)
    qs_final = compute_quality_scores(violations_final, data)

    for sc in [k for k in qs_cp if k != 'overall']:
        qc = qs_cp[sc]
        qf = qs_final[sc]
        diff = qf - qc
        arrow = '↑' if diff > 0 else ('↓' if diff < 0 else '–')
        print(f"  {sc:<35} {qc:>7.1f}% {qf:>7.1f}% {arrow}{abs(diff):>5.1f}%")
    print(f"  {'─'*60}")
    print(f"  {'OVERALL SCHEDULE QUALITY':<35} {qs_cp['overall']:>7.1f}% {qs_final['overall']:>7.1f}%")

    # ── 3. Optimization Improvement ───────────────────────────────────────────
    print(f"\n{'─'*W}")
    print("  3. OPTIMIZATION IMPROVEMENT")
    print(f"{'─'*W}")
    print(f"\n  CP-SAT baseline cost    C(S_cp)  : {improvement['C_S_cp']:>10.1f}")
    print(f"  Tabu Search final cost  C(S_f)   : {improvement['C_S_final']:>10.1f}")
    print(f"  Absolute improvement    Δ        : {improvement['absolute_improvement']:>10.1f}")
    print(f"  Percentage improvement  %        : {improvement['pct_improvement']:>9.2f}%")
    improved_str = "Tabu Search improved the schedule" if improvement["improved"] \
                   else "No improvement over CP-SAT baseline"
    print(f"\n  {improved_str}")

    # ── 4. Runtime Performance ───────────────────────────────────────────────
    print(f"\n{'─'*W}")
    print("  4. RUNTIME PERFORMANCE")
    print(f"{'─'*W}")
    print(f"\n  CP-SAT phase runtime   T_cpsat  : {runtime['T_cpsat']:>8.2f}s")
    print(f"  Tabu Search runtime    T_tabu   : {runtime['T_tabu']:>8.2f}s")
    print(f"  Total runtime          T_total  : {runtime['T_total']:>8.2f}s")
    pct_cp   = runtime["T_cpsat"]  / runtime["T_total"] * 100
    pct_tabu = runtime["T_tabu"]   / runtime["T_total"] * 100
    print(f"\n  CP-SAT share    : {pct_cp:.1f}%")
    print(f"  Tabu Search share: {pct_tabu:.1f}%")

    print(f"\n{'='*W}")


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from data_pipeline import load_and_preprocess

    data = load_and_preprocess("dataset.xlsx")

    # Load schedules
    try:
        cp_schedule    = load_schedule("initial_schedule.csv")
        final_schedule = load_schedule("final_schedule.csv")
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        print("Run cp_sat.py then tabu_search.py first.")
        sys.exit(1)

    # Load runtime stats from saved JSON 
    import json
    try:
        with open("runtime_stats.json") as f:
            rt = json.load(f)
        cp_time   = rt.get("cp_runtime", 0)
        tabu_time = rt.get("tabu_runtime", 0)
    except FileNotFoundError:
        print("ERROR: runtime_stats.json not found. Run cp_sat.py and tabu_search.py first.")
        sys.exit(1)

    # Compute all metrics
    feasibility_cp    = evaluate_feasibility(cp_schedule, data)
    feasibility_final = evaluate_feasibility(final_schedule, data)
    quality_cp        = evaluate_quality(cp_schedule, data)
    quality_final     = evaluate_quality(final_schedule, data)
    improvement       = evaluate_improvement(quality_cp["C_S"], quality_final["C_S"])
    runtime           = evaluate_runtime(cp_time, tabu_time)
    violations_cp     = count_violations(cp_schedule, data)
    violations_final  = count_violations(final_schedule, data)

    print_report(
        feasibility_cp, feasibility_final,
        quality_cp, quality_final,
        improvement, runtime,
        violations_cp, violations_final,
        data,
    )