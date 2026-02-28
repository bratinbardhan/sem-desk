import sqlite3

DEFAULT_DB = "semdesk.db"


def get_conn(db_path=DEFAULT_DB):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=DEFAULT_DB):
    with get_conn(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS subjects ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "code TEXT NOT NULL UNIQUE, "
            "name TEXT NOT NULL, "
            "credits REAL NOT NULL DEFAULT 3.0, "
            "attended INTEGER NOT NULL DEFAULT 0, "
            "total_classes INTEGER NOT NULL DEFAULT 0, "
            "grade TEXT DEFAULT '')"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS syllabus_units ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "subject_id INTEGER NOT NULL, "
            "title TEXT NOT NULL, "
            "done INTEGER NOT NULL DEFAULT 0, "
            "FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS deadlines ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "subject_code TEXT NOT NULL DEFAULT 'GEN', "
            "title TEXT NOT NULL, "
            "due_date TEXT NOT NULL, "
            "kind TEXT NOT NULL DEFAULT 'assignment', "
            "done INTEGER NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS attendance_log ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "subject_id INTEGER NOT NULL, "
            "present INTEGER NOT NULL, "
            "logged_at TEXT DEFAULT CURRENT_TIMESTAMP, "
            "FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE)"
        )
