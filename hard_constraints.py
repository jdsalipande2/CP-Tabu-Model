def add_hard_constraints(model, x, data):

    # =========================
    # HARD CONSTRAINT 1:
    # Unique course assignment
    # Each course per block must be scheduled exactly once
    # =========================
    for b in data.all_blocks:
        for c in data.courses[b]:
            model.Add(
                sum(
                    x[(c, t, r, i, b)]
                    for t in data.time_combinations
                    for r in data.course_valid_rooms[c]
                    for i in data.course_instructors[c]
                    if (c, t, r, i, b) in x
                ) == 1
            )

    # =========================
    # HARD CONSTRAINT 2:
    # No block conflict
    # A block cannot have more than one class at the same time
    # =========================
    for t in data.time_combinations:
        for b in data.all_blocks:
            model.Add(
                sum(
                    x[(c, t, r, i, b)]
                    for c in data.courses[b]
                    for r in data.course_valid_rooms[c]
                    for i in data.course_instructors[c]
                    if (c, t, r, i, b) in x
                ) <= 1
            )

    # =========================
    # HARD CONSTRAINT 3:
    # No room conflict
    # A room cannot be used by more than one class at the same time
    # =========================
    for t in data.time_combinations:
        for r in data.rooms:
            model.Add(
                sum(
                    x[(c, t, r, i, b)]
                    for c in data.all_courses
                    for b in data.all_blocks
                    for i in data.course_instructors[c]
                    if (c, t, r, i, b) in x
                ) <= 1
            )

    # =========================
    # HARD CONSTRAINT 4:
    # No instructor conflict
    # An instructor cannot teach more than one class at the same time
    # =========================
    for t in data.time_combinations:
        for i in data.all_instructors:
            model.Add(
                sum(
                    x[(c, t, r, i, b)]
                    for c in data.all_courses
                    for b in data.all_blocks
                    for r in data.course_valid_rooms[c]
                    if (c, t, r, i, b) in x
                ) <= 1
            )

    # =========================
    # HARD CONSTRAINT 5:
    # Program/Curriculum alignment 
    # Courses must follow correct program and curriculum assignment
    # (Already enforced in dataset)
    # =========================

    # =========================
    # HARD CONSTRAINT 6:
    # Room type compatibility
    # Courses must use valid room types
    # (Already enforced in dataset)
    # =========================

    # =========================
    # HARD CONSTRAINT 7:
    # Room capacity constraint
    # Block size must fit room capacity
    # (Already enforced in dataset)
    # =========================

    # =========================
    # HARD CONSTRAINT 8:
    # Faculty expertise compatibility
    # Instructors can only teach allowed courses
    # =========================
    for c in data.all_courses:
        for b in data.all_blocks:
            for t in data.time_combinations:
                for r in data.course_valid_rooms[c]:
                    for i in data.course_instructors[c]:
                        # implicit: only instructors listed in course_instructors allowed
                        if i not in data.course_instructors[c]:
                            model.Add(
                                x[(c, t, r, i, b)] == 0
                            )

    # =========================
    # HARD CONSTRAINT 9:
    # Maximum teaching load (FT/PT)
    # Full-time: 18 units, Part-time: 12 units
    # =========================
    for i in data.all_instructors:
        model.Add(
            sum(
                x[(c, t, r, i, b)] * data.course_units[c]
                for (c, t, r, i2, b) in x
                if i2 == i
            )
            <= data.max_teaching_units[i]
        )

    # =========================
    # HARD CONSTRAINT 10:
    # Maximum consecutive teaching hours
    # =========================
    for i in data.all_instructors:
        for b in data.all_blocks:
            for d in data.days:

                # iterate through sliding windows of 3 consecutive time slots
                for t in range(len(data.time_slots) - 2):

                    model.Add(
                        sum(
                            x[(c, (d, data.time_slots[t + k]), r, i, b)]
                            for k in range(3)
                            for c in data.all_courses
                            for r in data.course_valid_rooms[c]
                            if (c, (d, data.time_slots[t + k]), r, i, b) in x
                        )
                        <= 2
                    )    

    # =========================
    # HARD CONSTRAINT 11:
    # Weekly schedule mirroring
    # (Already enforced in dataset)
    # =========================

    # =========================
    # HARD CONSTRAINT 12:
    # Break time restriction
    # No classes 11:30 AM–1:30 PM
    # (Already enforced in dataset)
    # =========================
    
    # =========================
    # HARD CONSTRAINT 13:
    # No classes on Wednesdays and Saturdays
    # (Already enforced in dataset)
    # =========================