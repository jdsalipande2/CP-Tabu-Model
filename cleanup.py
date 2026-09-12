# Deletes generated schedules and runtime data so the folder is ready
# for a fresh CP-SAT, Tabu Search, or standalone run.

import os

FILES_TO_DELETE = [
    "initial_schedule.csv",
    "runtime_stats.json",
    "final_schedule.csv",
    "heuristic_schedule.csv",
    "tabu_standalone_schedule.csv",
]

def main():
    deleted = []
    missing = []

    for filename in FILES_TO_DELETE:
        if os.path.exists(filename):
            os.remove(filename)
            deleted.append(filename)
        else:
            missing.append(filename)

    if deleted:
        print("Deleted:")
        for f in deleted:
            print(f"  - {f}")

    if missing:
        print("\nNot found (already clean, or run hasn't happened yet):")
        for f in missing:
            print(f"  - {f}")

    if not deleted and not missing:
        print("Nothing to clean up.")

if __name__ == "__main__":
    main()