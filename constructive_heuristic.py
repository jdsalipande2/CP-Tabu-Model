import csv
import json
import time

from data_pipeline import load_and_preprocess


def build_greedy_schedule(data: dict) -> list[dict]:
	# Build the first feasible schedule found by deterministic first-fit
	block_courses = data["block_courses"]
	day_slot_pairs = data["day_slot_pairs"]
	course_valid_rooms = data["course_valid_rooms"]
	course_instructors = data["course_instructors"]
	room_capacity = data["room_capacity"]
	block_size = data["block_size"]

	used_block_slots = set()
	used_room_slots = set()
	used_instructor_slots = set()
	schedule = []

	pairs = [(block, course) for block, courses in block_courses.items() for course in courses]

	def candidate_count(pair):
		block, course = pair
		valid_rooms = [
			room for room in course_valid_rooms.get(course, [])
			if room_capacity.get(room, 0) >= block_size.get(block, 0)
		]
		return len(valid_rooms) * len(course_instructors.get(course, []))

	pairs.sort(key=candidate_count)

	for block, course in pairs:
		valid_rooms = [
			room for room in course_valid_rooms.get(course, [])
			if room_capacity.get(room, 0) >= block_size.get(block, 0)
		]
		qualified_instructors = course_instructors.get(course, [])

		assignment = None
		for day, time_slot in day_slot_pairs:
			if (block, day, time_slot) in used_block_slots:
				continue
			for room in valid_rooms:
				if (room, day, time_slot) in used_room_slots:
					continue
				for instructor in qualified_instructors:
					if (instructor, day, time_slot) in used_instructor_slots:
						continue
					assignment = {
						"block": block,
						"course": course,
						"day_pair": day,
						"time_slot": time_slot,
						"room": room,
						"instructor": instructor,
					}
					break
				if assignment is not None:
					break
			if assignment is not None:
				break

		if assignment is None:
			raise ValueError(
				f"No feasible slot, room, and instructor for {block}/{course}"
			)

		schedule.append(assignment)
		used_block_slots.add((block, assignment["day_pair"], assignment["time_slot"]))
		used_room_slots.add((assignment["room"], assignment["day_pair"], assignment["time_slot"]))
		used_instructor_slots.add(
			(assignment["instructor"], assignment["day_pair"], assignment["time_slot"])
		)

	return schedule


def export_schedule_csv(schedule: list[dict], path: str = "heuristic_schedule.csv"):
	with open(path, "w", newline="") as schedule_file:
		writer = csv.DictWriter(schedule_file, fieldnames=schedule[0].keys())
		writer.writeheader()
		writer.writerows(schedule)


if __name__ == "__main__":
	start_time = time.perf_counter()
	data = load_and_preprocess("Dataset.xlsx")
	schedule = build_greedy_schedule(data)
	export_schedule_csv(schedule)
	heuristic_runtime = time.perf_counter() - start_time
	try:
		with open("runtime_stats.json") as runtime_file:
			runtime_stats = json.load(runtime_file)
	except FileNotFoundError:
		runtime_stats = {}
	runtime_stats["heuristic_runtime"] = heuristic_runtime
	with open("runtime_stats.json", "w") as runtime_file:
		json.dump(runtime_stats, runtime_file)
	print(
		f"Greedy schedule saved to heuristic_schedule.csv "
		f"({len(schedule)} assignments, {heuristic_runtime:.4f}s)"
	)
