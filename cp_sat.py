from ortools.sat.python import cp_model
import data as d
from hard_constraints import add_hard_constraints
from soft_constraints import add_soft_constraints


# =========================
# CP-SAT INITIAL SOLVER
# =========================
def generate_initial_solution():

    model = cp_model.CpModel()

    # =========================
    # DECISION VARIABLES
    # =========================
    x = {}

    for b in d.all_blocks:
        for c in d.courses[b]:   
            for t in d.time_combinations:
                for r in d.course_valid_rooms[c]:
                    for i in d.course_instructors[c]:

                        x[(c, t, r, i, b)] = model.NewBoolVar(
                            f"x_{c}_{b}_{t[0]}_{t[1]}_{r}_{i}"
                        )

    print("Total decision variables:", len(x))

    # =========================
    # CONSTRAINTS
    # =========================
    add_hard_constraints(model, x, d)
    add_soft_constraints(model, x, d)

    # =========================
    # SOLVER
    # =========================
    solver = cp_model.CpSolver()
    # solver.parameters.max_time_in_seconds = 30  
    status = solver.Solve(model)

    # =========================
    # EXTRACT SOLUTION
    # =========================
    solution = []

    if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:

        for (c, t, r, i, b), var in x.items():
            if solver.Value(var) == 1:
                solution.append((c, t, r, i, b))

        print("Solution size:", len(solution))
        return solution

    else:
        print("No valid schedule could be generated.")
        return None


# =========================
# SHOW CP-SAT SOLUTION
# =========================
if __name__ == "__main__":

    sol = generate_initial_solution()

    if sol:

        from collections import defaultdict

        grouped = defaultdict(list)

        # group by block
        for c, t, r, i, b in sol:
            grouped[b].append((c, t, r, i))

        # time ordering fix
        slot_order = {t: idx for idx, t in enumerate(d.time_slots)}

        # =========================
        # PRINT PER BLOCK TIMETABLE
        # =========================
        for block in sorted(grouped.keys()):

            print("\n" + "=" * 60)
            print(f"BLOCK: {block}")
            print("=" * 60)

            by_day = defaultdict(list)

            for c, (day, time), r, i in grouped[block]:
                by_day[day].append((time, c, r, i))

            for day in d.days:

                print(f"\n--- {day} ---")

                if day in by_day:

                    for time, c, r, i in sorted(
                        by_day[day],
                        key=lambda x: slot_order[x[0]]
                    ):
                        print(f"{time} | {c} | Room {r} | {i}")

                else:
                    print("No classes")

    else:
        print("No solution to display.")