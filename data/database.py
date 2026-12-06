import sqlite3
from contextlib import closing
from pathlib import Path


DATABASE = Path(__file__).resolve().parent.parent / "student_training.db"

# Each public demo credential has its own salt. The login details are in the README.
DEMO_ACCOUNTS = (
    ("student@example.com", "student",
     "pbkdf2_sha256$600000$6ebbef8f1f671a802bb3797abfd2ea87$"
     "244f2279af678f7f7c7ef24b132c56694c46809d814b1e3874a370a827b27a50"),
    ("supervisor@example.com", "supervisor",
     "pbkdf2_sha256$600000$447eb329e8e8766e68aa0505581d8170$"
     "7bb99870511f9d28d33104f68d150409b2dfa153ab6dfc49c498ebec5b623cba"),
    ("admin@example.com", "admin",
     "pbkdf2_sha256$600000$fe565e970fe86ea1a2c5411871e40973$"
     "3a597bd45db9026f48ba1164efd76c43789ecc4e7b58a3c25c90e46d66ac4e35"),
)


def connect_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def prepare_database():
    with closing(connect_db()) as db, db:
        if db.execute("PRAGMA user_version").fetchone()[0] == 1:
            return
        # Competing app windows must see either the complete old or complete new schema.
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("PRAGMA table_info(users)").fetchone():
            db.execute("""
                CREATE TABLE users (
                    email TEXT PRIMARY KEY NOT NULL COLLATE NOCASE,
                    role TEXT NOT NULL CHECK (role IN ('student', 'supervisor', 'admin')),
                    password_hash TEXT
                )
            """)
            db.executemany(
                "INSERT INTO users (email, role, password_hash) VALUES (?, ?, ?)", DEMO_ACCOUNTS
            )

        if not db.execute("PRAGMA table_info(internships)").fetchone():
            db.execute("""
                CREATE TABLE internships (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    weeks INTEGER NOT NULL,
                    is_open INTEGER NOT NULL DEFAULT 1
                )
            """)
            db.executemany(
                "INSERT INTO internships (title, company, weeks) VALUES (?, ?, ?)",
                [
                    ("تحليل البيانات", "شركة أفق", 6),
                    ("تطوير تطبيقات بايثون", "شركة نواة", 8),
                    ("اختبار البرمجيات", "شركة مدار", 4),
                ],
            )
        prepare_applications(db)
        db.execute("PRAGMA user_version = 1")


def prepare_applications(db):
    old_columns = [row[1] for row in db.execute("PRAGMA table_info(applications)")]
    user_links = {
        row[3] for row in db.execute("PRAGMA foreign_key_list(applications)")
        if row[2] == "users" and row[4] == "email"
    }
    if user_links == {"student_email", "supervisor_email"}:
        return
    if old_columns:
        # SQLite requires rebuilding this table to add foreign keys to existing columns.
        db.execute("ALTER TABLE applications RENAME TO previous_applications")
    db.execute("""
        CREATE TABLE applications (
            student_email TEXT NOT NULL REFERENCES users(email),
            internship_id INTEGER NOT NULL REFERENCES internships(id),
            status TEXT NOT NULL DEFAULT 'قيد المراجعة'
                CHECK (status IN ('قيد المراجعة', 'مقبول', 'مرفوض')),
            supervisor_email TEXT REFERENCES users(email),
            training_status TEXT NOT NULL DEFAULT 'لم يبدأ'
                CHECK (training_status IN ('لم يبدأ', 'قيد التدريب', 'مكتمل')),
            grade REAL CHECK (grade BETWEEN 0 AND 100),
            PRIMARY KEY (student_email, internship_id)
        )
    """)
    if not old_columns:
        return

    # Historical identities without a known password keep their records but cannot log in.
    db.execute("""
        INSERT OR IGNORE INTO users (email, role)
        SELECT DISTINCT student_email, 'student' FROM previous_applications
    """)
    if "supervisor_email" in old_columns:
        db.execute("""
            INSERT OR IGNORE INTO users (email, role)
            SELECT DISTINCT supervisor_email, 'supervisor' FROM previous_applications
            WHERE supervisor_email IS NOT NULL
        """)
    fields = ("student_email", "internship_id", "status", "supervisor_email", "training_status", "grade")
    columns = ", ".join(["rowid"] + [name for name in fields if name in old_columns])
    db.execute(f"INSERT INTO applications ({columns}) SELECT {columns} FROM previous_applications")
    db.execute("DROP TABLE previous_applications")
