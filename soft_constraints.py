def add_soft_constraints(model, x, data):

    # =========================
    # SOFT CONSTRAINT WEIGHTS
    # =========================

    W_DIST = 4      # Balanced schedule distribution (students)
    W_CLUSTER = 4   # Avoid subject clustering
    W_GAPS = 4      # Minimized idle gaps
    W_ROOM = 5      # Efficient room utilization
    W_LOAD = 3      # Balanced academic load (students)
    W_TEACH = 4     # Balanced teaching load (instructors)
    W_PREF = 2      # Recommended time slots

    # =========================
    # SOFT CONSTRAINT 1:
    # Balanced schedule distribution (GE vs PROF across week)
    # =========================

    ge_count = {}
    prof_count = {}
    imbalance = {}

    for b in data.all_blocks:
        for d in data.days:

            ge_count[(b, d)] = model.NewIntVar(0, 100, f"ge_{b}_{d}")
            prof_count[(b, d)] = model.NewIntVar(0, 100, f"prof_{b}_{d}")
            imbalance[(b, d)] = model.NewIntVar(0, 100, f"imb_{b}_{d}")

            model.Add(
                ge_count[(b, d)] ==
                sum(
                    x[(c, (d, t), r, i, b)]
                    for c in data.courses[b]
                    for t in data.time_slots
                    for r in data.course_valid_rooms[c]
                    for i in data.course_instructors[c]
                    if data.subject_type[c] == "GE"
                )
            )

            model.Add(
                prof_count[(b, d)] ==
                sum(
                    x[(c, (d, t), r, i, b)]
                    for c in data.courses[b]
                    for t in data.time_slots
                    for r in data.course_valid_rooms[c]
                    for i in data.course_instructors[c]
                    if data.subject_type[c] == "PROF"
                )
            )

            model.Add(imbalance[(b, d)] >= ge_count[(b, d)] - prof_count[(b, d)])
            model.Add(imbalance[(b, d)] >= prof_count[(b, d)] - ge_count[(b, d)])

    # =========================
    # SOFT CONSTRAINT 2:
    # Avoid subject clustering (GE-only or PROF-only days)
    # =========================

    clustering_penalty = {}

    for b in data.all_blocks:
        for d in data.days:

            clustering_penalty[(b, d)] = model.NewIntVar(0, 100, f"cluster_{b}_{d}")

            model.Add(clustering_penalty[(b, d)] >= (5 - ge_count[(b, d)]))
            model.Add(clustering_penalty[(b, d)] >= (5 - prof_count[(b, d)]))

    # =========================
    # SOFT CONSTRAINT 3:
    # Minimized idle gaps (first–last class spread)
    # =========================

    slot_index = {t: idx for idx, t in enumerate(data.time_slots)}

    gap_penalty = {}

    for b in data.all_blocks:
        for d in data.days:

            first_class = model.NewIntVar(0, len(data.time_slots), f"first_{b}_{d}")
            last_class = model.NewIntVar(0, len(data.time_slots), f"last_{b}_{d}")
            gap_penalty[(b, d)] = model.NewIntVar(0, len(data.time_slots), f"gap_{b}_{d}")

            slot_vars = []

            for c in data.courses[b]:
                for t in data.time_slots:
                    for r in data.course_valid_rooms[c]:
                        for i in data.course_instructors[c]:

                            key = (c, (d, t), r, i, b)

                            if key in x:
                                v = model.NewIntVar(0, len(data.time_slots), f"v_{c}_{b}_{d}_{t}")

                                model.Add(v == slot_index[t]).OnlyEnforceIf(x[key])
                                model.Add(v == 0).OnlyEnforceIf(x[key].Not())

                                slot_vars.append(v)

            if slot_vars:
                model.AddMinEquality(first_class, slot_vars)
                model.AddMaxEquality(last_class, slot_vars)

            model.Add(gap_penalty[(b, d)] == last_class - first_class)

    # =========================
    # SOFT CONSTRAINT 4:
    # Efficient room utilization
    # =========================

    room_waste = {}

    for b in data.all_blocks:
        for c in data.courses[b]:
            for t in data.time_combinations:
                for r in data.course_valid_rooms[c]:
                    for i in data.course_instructors[c]:

                        key = (c, t, r, i, b)

                        if key in x:
                            room_waste[key] = model.NewIntVar(
                                0, data.room_capacity,
                                f"waste_{c}_{b}_{t}"
                            )

                            model.Add(
                                room_waste[key] ==
                                (data.room_capacity - data.block_sizes[b]) * x[key]
                            )

    # =========================
    # SOFT CONSTRAINT 5:
    # Balanced academic load (students per day)
    # =========================

    daily_load = {}
    load_imbalance = {}

    for b in data.all_blocks:

        for d in data.days:
            daily_load[(b, d)] = model.NewIntVar(0, 100, f"load_{b}_{d}")

            model.Add(
                daily_load[(b, d)] ==
                sum(
                    x[(c, (d, t), r, i, b)]
                    for c in data.courses[b]
                    for t in data.time_slots
                    for r in data.course_valid_rooms[c]
                    for i in data.course_instructors[c]
                )
            )

        for i in range(len(data.days)):
            for j in range(i + 1, len(data.days)):

                d1, d2 = data.days[i], data.days[j]

                load_imbalance[(b, d1, d2)] = model.NewIntVar(
                    0, 100, f"load_imb_{b}_{d1}_{d2}"
                )

                model.Add(load_imbalance[(b, d1, d2)] >= daily_load[(b, d1)] - daily_load[(b, d2)])
                model.Add(load_imbalance[(b, d1, d2)] >= daily_load[(b, d2)] - daily_load[(b, d1)])

    # =========================
    # SOFT CONSTRAINT 6:
    # Balanced teaching load (instructors)
    # =========================

    teaching_imbalance = {}

    for i in data.all_instructors:

        teaching_imbalance[i] = model.NewIntVar(0, 100, f"teach_{i}")

        model.Add(
            teaching_imbalance[i] ==
            sum(
                x[(c, t, r, i, b)] * data.course_units[c]
                for c in data.all_courses
                for b in data.all_blocks
                for t in data.time_slots
                for r in data.course_valid_rooms[c]
                if (c, t, r, i, b) in x
            )
        )

    # =========================
    # SOFT CONSTRAINT 7:
    # Recommended time slots (GE / PE / non-prof)
    # =========================

    preference_penalty = {}

    for b in data.all_blocks:
        for c in data.courses[b]:

            preferred = data.proposed_schedule.get((c, b), [])

            for t in data.time_combinations:
                for r in data.course_valid_rooms[c]:
                    for i in data.course_instructors[c]:

                        key = (c, t, r, i, b)

                        if key in x:
                            preference_penalty[key] = model.NewBoolVar(f"pref_{c}_{b}_{t}")

                            if (t[0], t[1]) in preferred:
                                model.Add(preference_penalty[key] == 0)
                            else:
                                model.Add(preference_penalty[key] == x[key])

    # =========================
    # FINAL OBJECTIVE
    # =========================

    model.Minimize(
        W_DIST * sum(imbalance[(b, d)] for b in data.all_blocks for d in data.days)
        +
        W_CLUSTER * sum(clustering_penalty[(b, d)] for b in data.all_blocks for d in data.days)
        +
        W_GAPS * sum(gap_penalty[(b, d)] for b in data.all_blocks for d in data.days)
        +
        W_ROOM * sum(room_waste[key] for key in room_waste)
        +
        W_LOAD * sum(load_imbalance[(b, d1, d2)] for (b, d1, d2) in load_imbalance)
        +
        W_TEACH * sum(teaching_imbalance[i] for i in data.all_instructors)
        +
        W_PREF * sum(preference_penalty[key] for key in preference_penalty)
    )