# =========================
# 1. PROGRAMS & BLOCKS
# =========================

programs = ["CS", "IT"]

blocks = {
    "CS": ["CS251", "CF251"],
    "IT": ["IT251", "IT252", "IT253"]
}

# List of all blocks
all_blocks = [b for program_blocks in blocks.values() for b in program_blocks]

block_sizes = {
    "CS251": 18,
    "CF251": 35,
    "IT251": 34,
    "IT252": 35,
    "IT253": 28
}

# =========================
# 2. COURSES & UNITS
# =========================

courses = {
    "CS251": ["ARTAPRE", "DISCRET", "DASTRUC", "GETHICS", "QUAMET1", "OPESYST", "PEDUONE"],
    "CF251": ["ARTAPRE", "DISCRET", "DASTRUC", "GETHICS", "QUAMET1", "OPESYST", "PEDUONE"],
    "IT251": ["ARTAPRE", "DASTRUC", "BUSPROS", "MATWORL", "DNETCOM", "PEDUONE"],
    "IT252": ["ARTAPRE", "DASTRUC", "BUSPROS", "MATWORL", "DNETCOM", "PEDUONE"],
    "IT253": ["ARTAPRE", "DASTRUC", "BUSPROS", "MATWORL", "DNETCOM", "PEDUONE"]
}

# List of all courses 
all_courses = sorted({c for blks in courses.values() for c in blks})

course_units = {
    "ARTAPRE": 3,
    "DISCRET": 3,
    "DASTRUC": 3,
    "GETHICS": 3,
    "QUAMET1": 3,
    "OPESYST": 3,
    "BUSPROS": 3,
    "MATWORL": 3,
    "DNETCOM": 3,
    "PEDUONE": 2
}

# =========================
# 3. ROOMS
# =========================

rooms = [
    "203", "205", "207",
    "1014", "1016",
    "204", "206", "208", "314", "316", "318", "502", "506", "508A",
    "Gym/Court"
]

room_type = {
    "203": "lecture_room",
    "205": "lecture_room",
    "207": "lecture_room",

    "1014": "ge_room",
    "1016": "ge_room",

    "204": "bootcamp_pbl_lab",
    "206": "bootcamp_lab",
    "208": "thesis_lab",

    "314": "computer_lab",
    "316": "computer_lab",
    "318": "computer_lab",

    "502": "os_security_lab",
    "506": "network_cloud_lab",
    "508A": "computer_lab",

    "Gym/Court": "pe_room"
}

room_capacity = 36

# =========================
# 4. COURSE ROOM RULES
# =========================

course_room_compatibility = {
    "ARTAPRE": ["ge_room"],
    "BUSPROS": ["computer_lab", "lecture_room"],
    "DISCRET": ["lecture_room"],
    "DASTRUC": ["computer_lab"],
    "MATWORL": ["ge_room"],
    "GETHICS": ["ge_room"],
    "QUAMET1": ["computer_lab", "lecture_room"],
    "DNETCOM": ["network_cloud_lab"],
    "OPESYST": ["os_security_lab"],
    "PEDUONE": ["pe_room"]
}

# Maps each course to all rooms that satisfy its required room type
course_valid_rooms = {
    c: [
        r for r in rooms
        if c in course_room_compatibility
        and r in room_type
        and room_type[r] in course_room_compatibility[c]
    ]
    for c in all_courses
}

# =========================
# 5. SUBJECT TYPE 
# =========================

subject_type = {
    "ARTAPRE": "GE",
    "MATWORL": "GE",
    "GETHICS": "GE",

    "DISCRET": "PROF",
    "DASTRUC": "PROF",
    "QUAMET1": "PROF",
    "OPESYST": "PROF",
    "DNETCOM": "PROF",
    "BUSPROS": "PROF",

    "PEDUONE": "PE"
}

# =========================
# 6. INSTRUCTORS
# =========================

course_instructors = {
    "ARTAPRE": ["Migi Remolador", "Marco Tayag", "Christian Viola"],
    "DISCRET": ["Paulo Cosio", "Joshua Ancheta"],
    "DASTRUC": ["Roselle Gardon", "Alvin Limpin"],
    "GETHICS": ["Nitch Alvia", "Roy Avecilla", "Normalyn Bachar", "Nilo Dela Cruz", "Maylene Mallari", "Audrey Palmenco", "Marco Tayag", "Christian Viola"],
    "QUAMET1": ["Paulo Cosio", "Joshua Ancheta", "Alain Bernard Ranola"],
    "OPESYST": ["Alvin Limpin"],
    "PEDUONE": ["Jhasfer Celestino", "Mar Jappeth Cheng", "Roselyn Algar"],
    "BUSPROS": ["Sonny Del Rosario", "Manuel Magbuhat", "Raymund Zamora", "Elvira Yambot"],
    "MATWORL": ["JC Hortelano", "Abet Lachica"],
    "DNETCOM": ["Jayvee Cabardo"]
}

# List of all instructors
all_instructors = sorted({
    i for inst_list in course_instructors.values() for i in inst_list
})

instructor_type = {
    # GE 
    "Migi Remolador": "part_time", 
    "Marco Tayag": "part_time",
    "Christian Viola": "part_time", 
    "Nitch Alvia": "part_time",
    "Roy Avecilla": "part_time",
    "Normalyn Bachar": "part_time",
    "Nilo Dela Cruz": "part_time",
    "Maylene Mallari": "part_time",
    "Audrey Palmenco": "part_time",
    "JC Hortelano": "part_time",
    "Abet Lachica": "part_time",

    # SOE 
    "Paulo Cosio": "full_time",
    "Joshua Ancheta": "part_time",
    "Alain Bernard Ranola": "part_time",

    # SOCIT 
    "Roselle Gardon": "full_time",
    "Alvin Limpin": "full_time",
    "Jayvee Cabardo": "full_time",

    # PE 
    "Jhasfer Celestino": "part_time",
    "Mar Jappeth Cheng": "part_time",
    "Roselyn Algar": "full_time",

    # SOM 
    "Sonny Del Rosario": "full_time",
    "Manuel Magbuhat": "full_time",
    "Raymund Zamora": "part_time",
    "Elvira Yambot": "part_time"
}

# Maximum teaching units per instructor type
max_teaching_units = {
    i: 18 if instructor_type[i] == "full_time" else 12
    for i in all_instructors
}

# =========================
# 7. TIME SLOTS
# =========================

# Wednesday excluded
# Removed Thursday and Friday  
days = ["Monday", "Tuesday"]  

time_slots = [
    "7:30-9:30",
    "9:30-11:30",
    "1:30-3:30",
    "3:30-5:30"
]

# Full combinations of time
time_combinations = [(d, t) for d in days for t in time_slots]

# =========================
# 8. PROPOSED TIMESLOTS FROM REGISTRAR
# =========================

proposed_schedule = {
    ("ARTAPRE", "CF251"): [("Monday", "7:30-9:30")],
    ("MATWORL", "IT251"): [("Monday", "9:30-11:30")],
    ("ARTAPRE", "IT252"): [("Monday", "9:30-11:30")],
    ("MATWORL", "IT253"): [("Monday", "1:30-3:30")],
    ("PEDUONE", "CS251"): [("Monday", "1:30-3:30")],
    ("PEDUONE", "IT252"): [("Monday", "3:30-5:30")],
    ("GETHICS", "CS251"): [("Tuesday", "7:30-9:30")],
    ("ARTAPRE", "IT251"): [("Tuesday", "7:30-9:30")],
    ("MATWORL", "IT252"): [("Tuesday", "9:30-11:30")],
    ("ARTAPRE", "IT253"): [("Tuesday", "9:30-11:30")],
    ("ARTAPRE", "CS251"): [("Tuesday", "1:30-3:30")],
    ("GETHICS", "CF251"): [("Tuesday", "1:30-3:30")],
    ("PEDUONE", "IT253"): [("Tuesday", "1:30-3:30")],
    ("PEDUONE", "CF251"): [("Thursday", "1:30-3:30")],
    ("PEDUONE", "IT251"): [("Friday", "1:30-3:30")]
}