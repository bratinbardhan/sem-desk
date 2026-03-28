from db import get_conn, init_db

SAMPLE_SUBJECTS = [
    ("PCC-CS301", "Data Structures and Algorithms", 4.0, 14, 17, "O"),
    ("PCC-CS302", "Computer Organization", 3.0, 11, 15, "E"),
    ("BSC-301", "Discrete Mathematics", 4.0, 16, 18, "O"),
    ("ESC-301", "Analog and Digital Electronics", 3.0, 10, 14, "A"),
    ("HSMC-301", "Economics for Engineers", 2.0, 9, 10, "E"),
]

SAMPLE_UNITS = {
    "PCC-CS301": ["Stacks & Queues", "Linked Lists", "Trees & BST", "Graphs & Shortest Paths"],
    "PCC-CS302": ["Boolean Logic", "CPU Datapath", "Pipelining", "Cache Memory"],
}

SAMPLE_DEADLINES = [
    ("PCC-CS301", "DSA Lab Assignment 3 (Trees)", "2026-03-14", "lab"),
    ("BSC-301", "Graph Theory Problem Sheet", "2026-03-19", "assignment"),
]


def main():
    init_db()
    with get_conn() as conn:
        for code, name, cr, att, tot, gr in SAMPLE_SUBJECTS:
            conn.execute(
                "INSERT OR IGNORE INTO subjects (code, name, credits, attended, total_classes, grade) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (code, name, cr, att, tot, gr),
            )
            sub = conn.execute("SELECT id FROM subjects WHERE code = ?", (code,)).fetchone()
            if sub and code in SAMPLE_UNITS:
                existing = conn.execute("SELECT COUNT(*) FROM syllabus_units WHERE subject_id = ?", (sub["id"],)).fetchone()[0]
                if existing == 0:
                    conn.executemany(
                        "INSERT INTO syllabus_units (subject_id, title) VALUES (?, ?)",
                        [(sub["id"], u) for u in SAMPLE_UNITS[code]],
                    )
        existing_dl = conn.execute("SELECT COUNT(*) FROM deadlines").fetchone()[0]
        if existing_dl == 0:
            conn.executemany(
                "INSERT INTO deadlines (subject_code, title, due_date, kind) VALUES (?, ?, ?, ?)",
                SAMPLE_DEADLINES,
            )
    print("Seeded sample semester data into semdesk.db")


if __name__ == "__main__":
    main()
