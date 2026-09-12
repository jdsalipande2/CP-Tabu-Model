import json
import sys

from data_pipeline import load_and_preprocess
from tabu_search import (
	compute_cost,
	export_schedule_csv,
	is_feasible,
	load_schedule_csv,
	tabu_search,
)


INPUT_PATH = "heuristic_schedule.csv"
OUTPUT_PATH = "tabu_standalone_schedule.csv"


if __name__ == "__main__":
	print("Loading data ...")
	data = load_and_preprocess("Dataset.xlsx")

	print(f"Loading heuristic schedule from {INPUT_PATH} ...")
	try:
		initial_schedule = load_schedule_csv(INPUT_PATH)
	except FileNotFoundError:
		print(f"ERROR: {INPUT_PATH} not found. Run constructive_heuristic.py first.")
		sys.exit(1)

	if not is_feasible(initial_schedule, data):
		print(f"ERROR: {INPUT_PATH} violates a hard constraint.")
		sys.exit(1)

	initial_cost = compute_cost(initial_schedule, data)
	print(f"Heuristic initial cost: {initial_cost:.1f}")

	best_schedule, best_cost, stats = tabu_search(initial_schedule, data)
	export_schedule_csv(best_schedule, OUTPUT_PATH)

	try:
		with open("runtime_stats.json") as runtime_file:
			runtime_stats = json.load(runtime_file)
	except FileNotFoundError:
		runtime_stats = {}
	runtime_stats["tabu_standalone_runtime"] = stats["runtime_seconds"]
	with open("runtime_stats.json", "w") as runtime_file:
		json.dump(runtime_stats, runtime_file)

	print("\nStandalone Tabu Search results")
	print(f"  Initial cost : {initial_cost:.1f}")
	print(f"  Final cost   : {best_cost:.1f}")
	print(f"  Iterations   : {stats['iterations']}")
	print(f"  Runtime      : {stats['runtime_seconds']:.2f}s")
