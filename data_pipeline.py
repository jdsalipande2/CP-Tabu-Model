import pandas as pd

# =========================
# CONSTANTS
# =========================
TIME_SLOTS = [
    "7:30-9:30",
    "9:30-11:30",
    "1:30-3:30",
    "3:30-5:30"
]
# Each day-pair means Monday mirrors Thursday, Tuesday mirrors Friday.
# No classes on Wednesday and Saturday. The 11:30-1:30 break is implicitly excluded since it is not in excel file.
DAYS = ["Monday/Thursday", "Tuesday/Friday"]


# =========================
# LOAD & CLEAN
# =========================
def load_data(path="dataset.xlsx"):
    xls = pd.ExcelFile(path)
    sheets = [
        "Blocks", "Curriculum", "Courses", "Rooms",
        "RoomCompatibility", "Instructors",
        "InstructorQualifications", "ProposedSchedule"
    ]
    return {s: xls.parse(s) for s in sheets}


def clean_data(raw):
    cleaned = {}
    for key, df in raw.items():
        df = df.copy()
        df.columns = df.columns.str.strip()
        # Strip whitespace from all string columns
        for col in df.select_dtypes(include="object").columns:
            df[col] = df[col].astype(str).str.strip()
        cleaned[key] = df
    return cleaned


# =========================
# PREPROCESSING
# =========================
def preprocess(data):
    blocks_df        = data["Blocks"]
    courses_df       = data["Courses"]
    instructors_df   = data["Instructors"]
    rooms_df         = data["Rooms"]
    curriculum_df    = data["Curriculum"]
    room_compat_df   = data["RoomCompatibility"]
    instr_qual_df    = data["InstructorQualifications"]
    proposed_df      = data["ProposedSchedule"]

    # --------------------------------------------------
    # TIME STRUCTURE
    # day_slot_pairs: all (day, timeslot) combinations
    # --------------------------------------------------
    day_slot_pairs = [(d, t) for d in DAYS for t in TIME_SLOTS]

    # --------------------------------------------------
    # BLOCKS
    # --------------------------------------------------
    all_blocks = blocks_df["block_id"].tolist()
    block_size = dict(zip(blocks_df["block_id"], blocks_df["block_size"]))

    # --------------------------------------------------
    # COURSES
    # --------------------------------------------------
    all_courses = courses_df["course_code"].tolist()
    course_type  = dict(zip(courses_df["course_code"], courses_df["course_type"]))
    course_units = dict(zip(courses_df["course_code"], courses_df["units"]))

    # block -> list of courses a block must have
    block_courses = (
        curriculum_df
        .groupby("block_id")["course_code"]
        .apply(list)
        .to_dict()
    )

    # --------------------------------------------------
    # ROOMS
    # --------------------------------------------------
    all_rooms     = rooms_df["room_id"].tolist()
    room_capacity = dict(zip(rooms_df["room_id"], rooms_df["capacity"]))
    room_type     = dict(zip(rooms_df["room_id"], rooms_df["room_type"]))

    # course -> list of valid rooms for that course
    course_valid_rooms = {}
    for course in room_compat_df["course_code"].unique():
        allowed_types = room_compat_df[
            room_compat_df["course_code"] == course
        ]["room_type"].tolist()
        valid = rooms_df[rooms_df["room_type"].isin(allowed_types)]["room_id"].tolist()
        course_valid_rooms[course] = valid

    # --------------------------------------------------
    # INSTRUCTORS
    # --------------------------------------------------
    all_instructors     = instructors_df["instructor_name"].tolist()
    max_teaching_units  = dict(zip(instructors_df["instructor_name"], instructors_df["max_teaching_units"]))
    instructor_type     = dict(zip(instructors_df["instructor_name"], instructors_df["instructor_type"]))

    # course -> list of qualified instructors for that course
    course_instructors = (
        instr_qual_df
        .groupby("course_code")["instructor_name"]
        .apply(list)
        .to_dict()
    )


    # --------------------------------------------------
    # PROPOSED SCHEDULE  
    # ProposedSchedule uses individual days (Monday/Tuesday/Thursday/Friday) so we normalise to day-pairs here.
    # --------------------------------------------------
    day_normalise = {
        "Monday":   "Monday/Thursday",
        "Thursday": "Monday/Thursday",
        "Tuesday":  "Tuesday/Friday",
        "Friday":   "Tuesday/Friday",
    }
    proposed_schedule = {}
    for _, row in proposed_df.iterrows():
        course  = str(row["course_code"]).strip()
        block   = str(row["block_id"]).strip()
        day_raw = str(row["day"]).strip()
        tslot   = str(row["time_slot"]).strip()
        day_pair = day_normalise.get(day_raw, day_raw)
        key = (course, block)
        proposed_schedule.setdefault(key, []).append((day_pair, tslot))

    # --------------------------------------------------
    # RETURN
    # --------------------------------------------------
    return {
        # core
        "all_blocks":        all_blocks,
        "block_size":        block_size,
        "block_courses":     block_courses,
        "all_courses":       all_courses,
        # time
        "days":              DAYS,
        "time_slots":        TIME_SLOTS,
        "day_slot_pairs":    day_slot_pairs,
        # course maps
        "course_type":       course_type,
        "course_units":      course_units,
        "course_valid_rooms": course_valid_rooms,
        "course_instructors": course_instructors,
        # instructors
        "all_instructors":   all_instructors,
        "max_teaching_units": max_teaching_units,
        "instructor_type":   instructor_type,
        # rooms
        "all_rooms":         all_rooms,
        "room_capacity":     room_capacity,
        "room_type":         room_type,
        # proposed schedule from registrar 
        "proposed_schedule": proposed_schedule,
    }


def load_and_preprocess(path="dataset.xlsx"):
    return preprocess(clean_data(load_data(path)))


# =========================
# QUICK CHECK/DEBUG
# =========================
if __name__ == "__main__":
    d = load_and_preprocess()
    total = sum(len(v) for v in d["block_courses"].values())
    print(f"Blocks           : {len(d['all_blocks'])}")
    print(f"Rooms            : {len(d['all_rooms'])}")
    print(f"Instructors      : {len(d['all_instructors'])}")
    print(f"Day-slot pairs   : {len(d['day_slot_pairs'])}")
    print(f"Total assignments: {total}")
    print(f"Total room-slots : {len(d['all_rooms']) * len(d['day_slot_pairs'])}")

    print("\nCourses with tight instructor coverage:")
    for c, instrs in d["course_instructors"].items():
        blocks_needing = [b for b, cs in d["block_courses"].items() if c in cs]
        if len(instrs) < len(blocks_needing):
            print(f"  {c}: {len(instrs)} instructor(s) for {len(blocks_needing)} sections")