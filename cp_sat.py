import json
import csv
import time
from ortools.sat.python import cp_model

from hard_constraints import add_hard_constraints
from soft_constraints import add_soft_constraints
from tabu_search import compute_cost


# =============================================================================
# VARIABLE CREATION
# =============================================================================
def create_assignment_vars(model: cp_model.CpModel, data: dict) -> dict:
    assignments = {}

    block_courses      = data["block_courses"]
    day_slot_pairs     = data["day_slot_pairs"]
    course_valid_rooms = data["course_valid_rooms"]
    course_instructors = data["course_instructors"]
    room_capacity      = data["room_capacity"]
    block_size         = data["block_size"]

    skipped_no_room  = []
    skipped_no_instr = []

    for block, courses in block_courses.items():
        size = block_size.get(block, 0)
        for course in courses:
            valid_rooms = [
                r for r in course_valid_rooms.get(course, [])
                if room_capacity.get(r, 0) >= size
            ]
            qualified = course_instructors.get(course, [])

            if not valid_rooms:
                skipped_no_room.append((block, course))
                continue
            if not qualified:
                skipped_no_instr.append((block, course))
                continue

            for day, tslot in day_slot_pairs:
                for room in valid_rooms:
                    for instr in qualified:
                        key = (block, course, day, tslot, room, instr)
                        assignments[key] = model.new_bool_var(
                            f"x_{block}_{course}_{day}_{tslot}_{room}_{instr}"
                        )

    if skipped_no_room:
        for pair in skipped_no_room:
            print(f"  [WARN] No valid room for {pair}")
    if skipped_no_instr:
        for pair in skipped_no_instr:
            print(f"  [WARN] No qualified instructor for {pair}")

    return assignments


# =============================================================================
# SOLVE
# =============================================================================
def solve(data: dict, time_limit_seconds: int = 5, num_workers: int = 8):
    model = cp_model.CpModel()
    assignments = create_assignment_vars(model, data)

    if not assignments:
        print("ERROR: No assignment variables created. Check data.")
        return "INFEASIBLE", [], {}

    add_hard_constraints(model, assignments, data)
    penalty = add_soft_constraints(model, assignments, data)
    model.minimize(penalty)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_seconds
    solver.parameters.num_search_workers  = num_workers
    solver.parameters.random_seed         = 42
    solver.parameters.log_search_progress = False

    t0     = time.time()
    status = solver.solve(model)
    elapsed = time.time() - t0

    status_name = solver.status_name(status)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("No feasible solution found.")
        return status_name, [], {}

    schedule = []
    for (block, course, day, tslot, room, instr), var in assignments.items():
        if solver.value(var) == 1:
            schedule.append({
                "block":      block,
                "course":     course,
                "day_pair":   day,
                "time_slot":  tslot,
                "room":       room,
                "instructor": instr,
            })

    schedule.sort(key=lambda x: (x["block"], x["day_pair"], x["time_slot"]))
    py_cost = compute_cost(schedule, data)

    stats = {
        "status":          status_name,
        "cost":            py_cost,
        "runtime":         round(elapsed, 2),
        "num_variables":   len(assignments),
        "num_constraints": len(model.proto.constraints),
    }

    return status_name, schedule, stats


# =============================================================================
# DISPLAY
# =============================================================================
def print_schedule(schedule: list[dict]):
    if not schedule:
        print("No schedule to display.")
        return

    current_block = None
    for entry in schedule:
        if entry["block"] != current_block:
            current_block = entry["block"]
            print(f"\n{'─'*70}")
            print(f"  BLOCK: {current_block}")
            print(f"{'─'*70}")
            print(f"  {'Course':<12} {'Day-pair':<20} {'Time':<14} {'Room':<14} Instructor")
            print(f"  {'─'*65}")
        print(
            f"  {entry['course']:<12} {entry['day_pair']:<20} "
            f"{entry['time_slot']:<14} {str(entry['room']):<14} {entry['instructor']}"
        )


def export_schedule_csv(schedule: list[dict], path: str = "initial_schedule.csv"):
    if not schedule:
        print("Nothing to export.")
        return
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=schedule[0].keys())
        writer.writeheader()
        writer.writerows(schedule)
    print(f"\nSchedule saved to {path}")


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from data_pipeline import load_and_preprocess

    data = load_and_preprocess("dataset.xlsx")
    status, schedule, stats = solve(data, time_limit_seconds=5)

    if schedule:
        print_schedule(schedule)
        export_schedule_csv(schedule, "initial_schedule.csv")
    import json
    try:
        with open("runtime_stats.json") as f:
            rt = json.load(f)
    except FileNotFoundError:
        rt = {}
    rt["cp_runtime"] = stats.get("runtime", 0)
    with open("runtime_stats.json", "w") as f:
        json.dump(rt, f)

    print("\n── CP-SAT Results ──")
    print(f"  {'Status':<20}: {stats.get('status', 'N/A')}")
    print(f"  {'Cost':<20}: {stats.get('cost', 'N/A')}")
    print(f"  {'Runtime':<20}: {stats.get('runtime', 'N/A')}s")
    print(f"  {'Variables':<20}: {stats.get('num_variables', 'N/A'):,}")
    print(f"  {'Constraints':<20}: {stats.get('num_constraints', 'N/A'):,}")