import json
import sys

from data_pipeline import load_and_preprocess
from evaluation import (
	compute_quality_scores,
	count_violations,
	evaluate_feasibility,
	evaluate_improvement,
	evaluate_quality,
	load_schedule,
)


INITIAL_PATH = "heuristic_schedule.csv"
FINAL_PATH = "tabu_standalone_schedule.csv"
RUNTIME_PATH = "runtime_stats.json"


def load_runtime() -> tuple[float, float]:
	try:
		with open(RUNTIME_PATH) as runtime_file:
			runtime = json.load(runtime_file)
	except FileNotFoundError:
		return 0.0, 0.0

	return (
		runtime.get("heuristic_runtime", 0.0),
		runtime.get("tabu_standalone_runtime", runtime.get("tabu_wall_time", 0.0)),
	)


def print_report(initial_schedule, final_schedule, data, runtime: tuple[float, float]):
	feasibility_initial = evaluate_feasibility(initial_schedule, data)
	feasibility_final = evaluate_feasibility(final_schedule, data)
	quality_initial = evaluate_quality(initial_schedule, data)
	quality_final = evaluate_quality(final_schedule, data)
	violations_initial = count_violations(initial_schedule, data)
	violations_final = count_violations(final_schedule, data)
	improvement = evaluate_improvement(quality_initial["C_S"], quality_final["C_S"])
	scores_initial = compute_quality_scores(violations_initial, data)
	scores_final = compute_quality_scores(violations_final, data)
	heuristic_runtime, tabu_runtime = runtime

	print("\n" + "=" * 68)
	print("  CONSTRUCTIVE HEURISTIC -> STANDALONE TABU SEARCH EVALUATION")
	print("=" * 68)

	print("\n  1. FEASIBILITY")
	for label, result in [
		("Constructive heuristic", feasibility_initial),
		("Standalone Tabu Search", feasibility_final),
	]:
		status = "FEASIBLE [F(S) = 1]" if result["feasible"] else "INFEASIBLE [F(S) = 0]"
		print(f"    {label:<28}: {status}")
		for constraint, passed in result["per_constraint"].items():
			print(f"      {'PASS' if passed else 'FAIL':<5} {constraint}")
			if not passed:
				for violation in result["violations"][constraint][:3]:
					print(f"             {violation}")

	print("\n  2. SCHEDULE QUALITY C(S)")
	print(f"    {'Soft constraint':<35} {'Heuristic':>12} {'Tabu':>12} {'Delta':>10}")
	print(f"    {'-' * 69}")
	for name in quality_initial["breakdown"]:
		initial_cost = quality_initial["breakdown"][name]
		final_cost = quality_final["breakdown"][name]
		print(
			f"    {name:<35}"
			f" {initial_cost:>12.1f}"
			f" {final_cost:>12.1f}"
			f" {initial_cost - final_cost:>+10.1f}"
		)
	print(
		f"    {'TOTAL C(S)':<35}"
		f" {quality_initial['C_S']:>12.1f}"
		f" {quality_final['C_S']:>12.1f}"
		f" {quality_initial['C_S'] - quality_final['C_S']:>+10.1f}"
	)

	print("\n  3. SOFT-CONSTRAINT VIOLATIONS")
	print(f"    {'Soft constraint':<35} {'Heuristic':>12} {'Tabu':>12}")
	print(f"    {'-' * 59}")
	for name in violations_initial:
		print(f"    {name:<35} {violations_initial[name]:>12} {violations_final[name]:>12}")

	print("\n  Positive satisfaction scores (higher = better):")
	print(f"    {'Soft constraint':<35} {'Heuristic':>10} {'Tabu':>10} {'Delta':>10}")
	print(f"    {'-' * 67}")
	for name in scores_initial:
		if name == "overall":
			continue
		delta = scores_final[name] - scores_initial[name]
		print(f"    {name:<35} {scores_initial[name]:>9.1f}% {scores_final[name]:>9.1f}% {delta:>+9.1f}%")
	print(f"    {'OVERALL SCHEDULE QUALITY':<35} {scores_initial['overall']:>9.1f}% {scores_final['overall']:>9.1f}%")

	print("\n  3. OPTIMIZATION IMPROVEMENT")
	print(f"    Heuristic baseline cost C(S_h) : {improvement['C_S_cp']:>10.1f}")
	print(f"    Tabu final cost C(S_t)         : {improvement['C_S_final']:>10.1f}")
	print(f"    Absolute improvement            : {improvement['absolute_improvement']:>10.1f}")
	print(f"    Percentage improvement          : {improvement['pct_improvement']:>9.2f}%")

	print("\n  4. RUNTIME PERFORMANCE")
	print(f"    Constructive heuristic runtime : {heuristic_runtime:>8.2f}s")
	print(f"    Standalone Tabu runtime        : {tabu_runtime:>8.2f}s")
	total_runtime = heuristic_runtime + tabu_runtime
	print(f"    Total runtime                  : {total_runtime:>8.2f}s")
	if total_runtime > 0:
		print(f"\n    Heuristic share                : {heuristic_runtime / total_runtime * 100:.1f}%")
		print(f"    Standalone Tabu share          : {tabu_runtime / total_runtime * 100:.1f}%")
	print("\n" + "=" * 68)


if __name__ == "__main__":
	data = load_and_preprocess("Dataset.xlsx")

	try:
		initial_schedule = load_schedule(INITIAL_PATH)
		final_schedule = load_schedule(FINAL_PATH)
	except FileNotFoundError as error:
		print(f"ERROR: {error}")
		print("Run constructive_heuristic.py and tabu_search_standalone.py first.")
		sys.exit(1)

	print_report(initial_schedule, final_schedule, data, load_runtime())
