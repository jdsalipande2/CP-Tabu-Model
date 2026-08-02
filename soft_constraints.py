# Soft Constraints
# SC1  Teaching load             – penalise exceeding max_teaching_units 
# SC2  Proposed schedule         – reward matching the registrar's proposed schedules 
# SC3  Spread across week        – penalise imbalance in class count between day-pairs
# SC4  Prof/non-prof balance     – penalise clustering same course_type in one day-pair
# SC5  Instructor day balance    – penalise instructors with very uneven day loads
# SC6  Consecutive teaching      – penalise back-to-back slots for an instructor
# SC7  Idle instructors          – penalise leaving a qualified instructor with no classes
# SC8  Student idle gaps         – penalise gaps between a block's classes within a day-pair

# Weights (tune these to adjust priority)
# Higher weight = stronger preference.  
# All soft constraints as weighted penalty terms added to the objective.
# The solver minimises total penalty, so lower = better.

from ortools.sat.python import cp_model

# ── Weights ──────────────────────────────────────────────────────────────────
W_OVERLOAD          = 200  # SC1 
W_PROPOSED_MATCH    = 10   # SC2 
W_SPREAD            = 20   # SC3 
W_BALANCE           = 10   # SC4 
W_INSTR_BALANCE     = 10   # SC5 
W_CONSECUTIVE       = 10   # SC6 
W_IDLE              = 30   # SC7 
W_GAP               = 40   # SC8 


def add_soft_constraints(
    model: cp_model.CpModel,
    assignments: dict,
    data: dict,
) -> cp_model.LinearExprT:

    block_courses       = data["block_courses"]
    day_slot_pairs      = data["day_slot_pairs"]
    days                = data["days"]
    time_slots          = data["time_slots"]
    course_type         = data["course_type"]
    course_units        = data["course_units"]
    course_valid_rooms  = data["course_valid_rooms"]
    course_instructors  = data["course_instructors"]
    all_instructors     = data["all_instructors"]
    max_teaching_units  = data["max_teaching_units"]
    proposed_schedule   = data["proposed_schedule"]

    penalties = []

    # ── Helper: get all assignment vars filtered by field ─────────────────────
    def vars_where(**kwargs):
        field_map = {
            "block": 0, "course": 1, "day": 2,
            "tslot": 3, "room": 4, "instr": 5
        }
        result = []
        for key, v in assignments.items():
            if all(key[field_map[k]] == val for k, val in kwargs.items()):
                result.append(v)
        return result

    # ── SC1 – Teaching load ─────────────────────────────────────────────────
    # Penalise each unit an instructor exceeds their max_teaching_units.
    for instr in all_instructors:
        limit = max_teaching_units.get(instr, 12)
        instr_vars  = []
        instr_coefs = []
        for key, v in assignments.items():
            if key[5] == instr:
                instr_vars.append(v)
                instr_coefs.append(course_units.get(key[1], 3))

        if not instr_vars:
            continue

        total_units = cp_model.LinearExpr.weighted_sum(instr_vars, instr_coefs)
        overload = model.new_int_var(0, 100, f"overload_{instr}")
        model.add(overload >= total_units - limit)
        model.add(overload >= 0)
        penalties.append(W_OVERLOAD * overload)

    # ── SC2 – Proposed schedule match ─────────────────────────────────────────
    # Reward assignments that match the registrar's proposed (day, tslot).
    for (course, block), proposed_slots in proposed_schedule.items():
        if block not in block_courses:
            continue
        if course not in block_courses.get(block, []):
            continue
        for p_day, p_tslot in proposed_slots:
            matched = vars_where(block=block, course=course, day=p_day, tslot=p_tslot)
            if matched:
                match_var = model.new_bool_var(
                    f"proposed_match_{block}_{course}_{p_day}_{p_tslot}"
                )
                model.add(sum(matched) >= match_var)
                penalties.append(-W_PROPOSED_MATCH * match_var)

    # ── SC3 – Spread courses evenly across both day-pairs ────────────────────
    # Penalise the absolute difference in class count between the two day-pairs.
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for block, courses in block_courses.items():
            if len(courses) <= 1:
                continue
            d0_vars = vars_where(block=block, day=d0)
            d1_vars = vars_where(block=block, day=d1)

            count_d0 = model.new_int_var(0, len(courses), f"spread_cnt_{block}_{d0}")
            count_d1 = model.new_int_var(0, len(courses), f"spread_cnt_{block}_{d1}")
            model.add(count_d0 == sum(d0_vars) if d0_vars else count_d0 == 0)
            model.add(count_d1 == sum(d1_vars) if d1_vars else count_d1 == 0)

            spread_diff = model.new_int_var(0, len(courses), f"spread_diff_{block}")
            model.add_abs_equality(spread_diff, count_d0 - count_d1)
            penalties.append(W_SPREAD * spread_diff)

    # ── SC4 – Prof / non-prof balance per block per day-pair ──────────────────
    # Penalise a day-pair that has only professional OR only non-professional subjects when the block has both types.
    for block, courses in block_courses.items():
        prof_courses    = [c for c in courses if course_type.get(c) == "prof"]
        nonprof_courses = [c for c in courses if course_type.get(c) == "non_prof"]
        if not prof_courses or not nonprof_courses:
            continue

        for day in days:
            prof_vars    = vars_where(block=block, day=day)
            prof_vars    = [v for key, v in assignments.items()
                           if key[0] == block and key[1] in prof_courses and key[2] == day]
            nonprof_vars = [v for key, v in assignments.items()
                           if key[0] == block and key[1] in nonprof_courses and key[2] == day]

            if not prof_vars or not nonprof_vars:
                continue

            has_prof    = model.new_bool_var(f"has_prof_{block}_{day}")
            has_nonprof = model.new_bool_var(f"has_nonprof_{block}_{day}")

            model.add(sum(prof_vars) >= 1).only_enforce_if(has_prof)
            model.add(sum(prof_vars) == 0).only_enforce_if(has_prof.negated())
            model.add(sum(nonprof_vars) >= 1).only_enforce_if(has_nonprof)
            model.add(sum(nonprof_vars) == 0).only_enforce_if(has_nonprof.negated())

            unbalanced = model.new_bool_var(f"unbalanced_{block}_{day}")
            model.add(has_prof + has_nonprof <= 1 + unbalanced)
            model.add(has_prof + has_nonprof >= 2 - unbalanced * 10)
            penalties.append(W_BALANCE * unbalanced)

    # ── SC5 – Instructor day balance ──────────────────────────────────────────
    # Penalise large difference in class count between the two day-pairs.
    if len(days) == 2:
        d0, d1 = days[0], days[1]
        for instr in all_instructors:
            d0_vars = vars_where(instr=instr, day=d0)
            d1_vars = vars_where(instr=instr, day=d1)
            if not d0_vars or not d1_vars:
                continue

            count_d0 = model.new_int_var(0, 20, f"cnt_{instr}_{d0}")
            count_d1 = model.new_int_var(0, 20, f"cnt_{instr}_{d1}")
            model.add(count_d0 == sum(d0_vars))
            model.add(count_d1 == sum(d1_vars))

            diff = model.new_int_var(0, 20, f"diff_{instr}")
            model.add_abs_equality(diff, count_d0 - count_d1)
            penalties.append(W_INSTR_BALANCE * diff)

    # ── SC6 – Consecutive teaching slots ──────────────────────────────────────
    # Penalise an instructor teaching both slots in a truly adjacent pair.
    consecutive_pairs = [(0, 1), (2, 3)]
    for instr in all_instructors:
        for day in days:
            slot_vars = []
            for tslot in time_slots:
                sv = vars_where(instr=instr, day=day, tslot=tslot)
                has_class = model.new_bool_var(f"has_{instr}_{day}_{tslot}")
                if sv:
                    model.add(sum(sv) >= 1).only_enforce_if(has_class)
                    model.add(sum(sv) == 0).only_enforce_if(has_class.negated())
                else:
                    model.add(has_class == 0)
                slot_vars.append(has_class)

            for i, j in consecutive_pairs:
                consec = model.new_bool_var(f"consec_{instr}_{day}_{i}_{j}")
                model.add(slot_vars[i] + slot_vars[j] >= 2).only_enforce_if(consec)
                model.add(slot_vars[i] + slot_vars[j] <= 1).only_enforce_if(consec.negated())
                penalties.append(W_CONSECUTIVE * consec)

    # ── SC7 – Idle instructor penalty ─────────────────────────────────────────
    # Penalise any qualified instructor who ends up with zero assignments.
    for instr in all_instructors:
        instr_vars = [v for key, v in assignments.items() if key[5] == instr]
        if not instr_vars:
            continue  # not qualified for anything in this dataset

        is_idle = model.new_bool_var(f"idle_{instr}")
        model.add(sum(instr_vars) == 0).only_enforce_if(is_idle)
        model.add(sum(instr_vars) >= 1).only_enforce_if(is_idle.negated())
        penalties.append(W_IDLE * is_idle)

    # ── SC8 – Minimize idle gaps for students (per block per day-pair) ────────
    # Penalise gaps between consecutive classes for a block on the same day.
    # Slot order within a day: 0=7:30, 1=9:30, 2=1:30, 3=3:30
    time_slot_index = {ts: i for i, ts in enumerate(data["time_slots"])}

    for block in data["all_blocks"]:
        for day in data["days"]:
            day_vars_by_slot = {}
            for key, v in assignments.items():
                if key[0] == block and key[2] == day:
                    si = time_slot_index.get(key[3], -1)
                    if si >= 0:
                        day_vars_by_slot.setdefault(si, []).append(v)

            if len(day_vars_by_slot) < 2:
                continue

            slot_indices = sorted(day_vars_by_slot.keys())
            for ii in range(len(slot_indices)):
                for jj in range(ii + 1, len(slot_indices)):
                    si, sj = slot_indices[ii], slot_indices[jj]

                    if si <= 1 and sj >= 2:
                        continue

                    gap = sj - si - 1
                    if gap <= 0:
                        continue

                    vars_i = day_vars_by_slot[si]
                    vars_j = day_vars_by_slot[sj]

                    active_i = model.new_bool_var(f"gap_active_{block}_{day}_{si}")
                    active_j = model.new_bool_var(f"gap_active_{block}_{day}_{sj}")

                    model.add(sum(vars_i) >= 1).only_enforce_if(active_i)
                    model.add(sum(vars_i) == 0).only_enforce_if(active_i.negated())
                    model.add(sum(vars_j) >= 1).only_enforce_if(active_j)
                    model.add(sum(vars_j) == 0).only_enforce_if(active_j.negated())

                    both_active = model.new_bool_var(f"gap_both_{block}_{day}_{si}_{sj}")
                    model.add_bool_and([active_i, active_j]).only_enforce_if(both_active)
                    model.add_bool_or([active_i.negated(), active_j.negated()]).only_enforce_if(both_active.negated())

                    penalties.append(W_GAP * gap * both_active)

    # ── SC8 – Penalise fragmented days ─────────────────────────────────────────
    # Penalise this to encourage clustering all classes into one session.
    for block in data["all_blocks"]:
        for day in data["days"]:
            morning_vars = []
            afternoon_vars = []
            for key, v in assignments.items():
                if key[0] == block and key[2] == day:
                    si = time_slot_index.get(key[3], -1)
                    if si in (0, 1):
                        morning_vars.append(v)
                    elif si in (2, 3):
                        afternoon_vars.append(v)

            if not morning_vars or not afternoon_vars:
                continue

            # count morning and afternoon classes
            morning_count   = model.new_int_var(0, 4, f"morn_cnt_{block}_{day}")
            afternoon_count = model.new_int_var(0, 4, f"aftn_cnt_{block}_{day}")
            model.add(morning_count   == sum(morning_vars))
            model.add(afternoon_count == sum(afternoon_vars))

            # fragmented = has exactly 1 morning AND exactly 1 afternoon
            is_single_morning   = model.new_bool_var(f"single_morn_{block}_{day}")
            is_single_afternoon = model.new_bool_var(f"single_aftn_{block}_{day}")

            model.add(morning_count   == 1).only_enforce_if(is_single_morning)
            model.add(morning_count   != 1).only_enforce_if(is_single_morning.negated())
            model.add(afternoon_count == 1).only_enforce_if(is_single_afternoon)
            model.add(afternoon_count != 1).only_enforce_if(is_single_afternoon.negated())

            fragmented = model.new_bool_var(f"fragmented_{block}_{day}")
            model.add_bool_and([is_single_morning, is_single_afternoon]).only_enforce_if(fragmented)
            model.add_bool_or([is_single_morning.negated(), is_single_afternoon.negated()]).only_enforce_if(fragmented.negated())

            penalties.append(W_GAP * fragmented)

    # ── Return total penalty ───────────────────────────────────────────────────
    if not penalties:
        return cp_model.LinearExpr.sum([])
    return cp_model.LinearExpr.sum(penalties)