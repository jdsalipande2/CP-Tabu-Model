# Hard Constraints
# HC1  Each block-course assigned exactly once (slot + room + instructor)
# HC2  No block conflict        – a block has at most one class per time slot
# HC3  No room conflict         – a room holds at most one class per time slot
# HC4  No instructor conflict   – an instructor teaches at most one class per time slot
# HC5  Room type compatibility  – course assigned only to a valid room type
# HC6  Room capacity            – room capacity >= block size
# HC7  Instructor qualification – instructor must be qualified for the course

from ortools.sat.python import cp_model


def add_hard_constraints(model: cp_model.CpModel, assignments: dict, data: dict):

    block_courses    = data["block_courses"]
    day_slot_pairs   = data["day_slot_pairs"]
    all_rooms        = data["all_rooms"]
    room_capacity    = data["room_capacity"]
    block_size       = data["block_size"]
    course_valid_rooms  = data["course_valid_rooms"]
    course_instructors  = data["course_instructors"]
    all_instructors  = data["all_instructors"]

    # ------------------------------------------------------------------
    # HC1 – Each (block, course) is scheduled exactly once
    # ------------------------------------------------------------------
    for block, courses in block_courses.items():
        for course in courses:
            valid_rooms = course_valid_rooms.get(course, [])
            qualified   = course_instructors.get(course, [])

            model.add_exactly_one(
                assignments[(block, course, day, tslot, room, instr)]
                for day, tslot in day_slot_pairs
                for room in valid_rooms
                for instr in qualified
                if (block, course, day, tslot, room, instr) in assignments
            )

    # ------------------------------------------------------------------
    # HC2 – No block conflict: at most 1 class per (block, day, tslot)
    # ------------------------------------------------------------------
    for block, courses in block_courses.items():
        for day, tslot in day_slot_pairs:
            vars_in_slot = [
                assignments[(block, course, day, tslot, room, instr)]
                for course in courses
                for room in course_valid_rooms.get(course, [])
                for instr in course_instructors.get(course, [])
                if (block, course, day, tslot, room, instr) in assignments
            ]
            if vars_in_slot:
                model.add_at_most_one(vars_in_slot)

    # ------------------------------------------------------------------
    # HC3 – No room conflict: at most 1 class per (room, day, tslot)
    # ------------------------------------------------------------------
    for room in all_rooms:
        for day, tslot in day_slot_pairs:
            vars_in_slot = [
                v for key, v in assignments.items()
                if key[3] == tslot and key[2] == day and key[4] == room
            ]
            if vars_in_slot:
                model.add_at_most_one(vars_in_slot)

    # ------------------------------------------------------------------
    # HC4 – No instructor conflict: at most 1 class per (instr, day, tslot)
    # ------------------------------------------------------------------
    for instr in all_instructors:
        for day, tslot in day_slot_pairs:
            vars_in_slot = [
                v for key, v in assignments.items()
                if key[5] == instr and key[2] == day and key[3] == tslot
            ]
            if vars_in_slot:
                model.add_at_most_one(vars_in_slot)

    # ------------------------------------------------------------------
    # HC5 – Room type compatibility
    # (already enforced structurally)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # HC6 – Room capacity >= block size
    # (also enforced structurally)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # HC7 – Instructor qualification
    # (already enforced structurally)
    # ------------------------------------------------------------------#