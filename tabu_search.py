from copy import deepcopy
from collections import defaultdict
import random

from cp_sat import generate_initial_solution
import data as d


# =========================
# COST FUNCTION
# =========================
def compute_cost(schedule, data):

    cost = 0

    # same weights as soft_constraints.py
    W_BALANCE = 5
    W_WEEKLY = 4
    W_CLUSTER = 4
    W_GAPS = 6
    W_ROOM = 6
    W_PREF = 3

    # =========================
    # PREFERENCE PENALTY
    # =========================
    for c, (day, time), room, instructor, block in schedule:

        preferred = data.preferred_schedule.get((c, block), [])

        if preferred and (day, time) not in preferred:
            cost += W_PREF

        # room utilization
        waste = data.room_capacity - data.block_sizes[block]

        if waste > 0:
            cost += W_ROOM * waste

    # =========================
    # BALANCED DAILY LOAD
    # =========================
    for block in data.all_blocks:

        daily_count = {}

        for day in data.days:
            daily_count[day] = 0

        for c, (day, time), room, instructor, b in schedule:
            if b == block:
                daily_count[day] += 1

        values = list(daily_count.values())

        if values:
            cost += W_WEEKLY * (max(values) - min(values))

    return cost


# =========================
# CHECK VALIDITY
# =========================
def is_valid(schedule):

    used_rooms = set()
    used_instructors = set()
    used_blocks = set()

    for c, (day, time), room, instructor, block in schedule:

        room_key = (day, time, room)
        instructor_key = (day, time, instructor)
        block_key = (day, time, block)

        # room conflict
        if room_key in used_rooms:
            return False

        # instructor conflict
        if instructor_key in used_instructors:
            return False

        # block conflict
        if block_key in used_blocks:
            return False

        used_rooms.add(room_key)
        used_instructors.add(instructor_key)
        used_blocks.add(block_key)

    return True


# =========================
# TABU SEARCH
# =========================
def tabu_search(initial_solution, data, max_iter=100, tabu_size=10):

    current = deepcopy(initial_solution)
    best = deepcopy(initial_solution)

    best_cost = compute_cost(best, data)

    tabu_list = []

    print(f"Initial Cost: {best_cost}")

    for iteration in range(max_iter):

        neighbors = []

        # =========================
        # GENERATE NEIGHBORS
        # =========================
        for idx, (c, (day, time), room, instructor, block) in enumerate(current):

            for new_day in data.days:
                for new_time in data.time_slots:

                    if (new_day, new_time) != (day, time):

                        neighbor = deepcopy(current)

                        neighbor[idx] = (
                            c,
                            (new_day, new_time),
                            room,
                            instructor,
                            block
                        )

                        move = (idx, new_day, new_time)

                        if move not in tabu_list:

                            if is_valid(neighbor):
                                neighbors.append((neighbor, move))

        # no neighbors
        if not neighbors:
            break

        # =========================
        # FIND BEST NEIGHBOR
        # =========================
        best_neighbor = None
        best_neighbor_cost = float("inf")
        best_move = None

        for neighbor, move in neighbors:

            cost = compute_cost(neighbor, data)

            if cost < best_neighbor_cost:

                best_neighbor = neighbor
                best_neighbor_cost = cost
                best_move = move

        # =========================
        # UPDATE CURRENT
        # =========================
        current = best_neighbor

        tabu_list.append(best_move)

        if len(tabu_list) > tabu_size:
            tabu_list.pop(0)

        # =========================
        # UPDATE BEST
        # =========================
        if best_neighbor_cost < best_cost:

            best = deepcopy(best_neighbor)
            best_cost = best_neighbor_cost

            print(f"Iteration {iteration + 1}: Improved Cost = {best_cost}")

    print(f"\nFinal Best Cost: {best_cost}")

    return best


# =========================
# PRINT TIMETABLE
# =========================
def print_schedule(schedule, data):

    grouped = defaultdict(list)

    for c, t, r, i, b in schedule:
        grouped[b].append((c, t, r, i))

    for block in sorted(grouped.keys()):

        print("\n" + "=" * 60)
        print(f"TABU RESULT - BLOCK: {block}")
        print("=" * 60)

        by_day = defaultdict(list)

        for c, (day, time), r, i in grouped[block]:
            by_day[day].append((time, c, r, i))

        for day in data.days:

            print(f"\n--- {day} ---")

            for time, c, r, i in sorted(by_day[day]):
                print(f"{time} | {c} | Room {r} | {i}")


# =========================
# RUN TABU SEARCH
# =========================
if __name__ == "__main__":

    initial_solution = generate_initial_solution()

    if initial_solution:

        print("\nRunning Tabu Search...\n")

        improved_solution = tabu_search(initial_solution, d)

        print_schedule(improved_solution, d)

    else:
        print("No initial solution found.")