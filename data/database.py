import sqlite3
from contextlib import closing
from pathlib import Path

from data.sample_data import add_new_placements, seed_demo_data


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
        if db.execute("PRAGMA user_version").fetchone()[0] == 4:
            return
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 4:
            return
        if version not in (0, 1, 2, 3):
            raise sqlite3.DatabaseError("Unsupported database version")
        # Existing installations get the sample directory, but keep their application history.
        fresh = version == 0 and not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' LIMIT 1"
        ).fetchone()
        if version == 0:
            prepare_users_and_applications(db)
        if version < 2:
            prepare_catalog(db)
        elif version == 2:
            db.execute("DROP VIEW IF EXISTS internship_catalog")
            prepare_applications(db, rebuild=True)
        if version < 3:
            create_catalog_view(db)
            seed_demo_data(db, fresh)
        add_new_placements(db)
        db.execute("PRAGMA user_version = 4")


def prepare_users_and_applications(db):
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
                ("Data Analytics", "Horizon Analytics", 6),
                ("Python Application Development", "Core Software", 8),
                ("Software Testing", "Orbit Quality", 4),
            ],
        )
    prepare_applications(db)


def prepare_applications(db, rebuild=False):
    old_columns = [row[1] for row in db.execute("PRAGMA table_info(applications)")]
    links = {
        (row[3], row[2]) for row in db.execute("PRAGMA foreign_key_list(applications)")
    }
    if not rebuild and links == {("student_email", "users"), ("supervisor_email", "users"), ("internship_id", "internships")}:
        return
    if old_columns:
        # SQLite requires rebuilding this table to add foreign keys to existing columns.
        db.execute("ALTER TABLE applications RENAME TO previous_applications")
    db.execute("""
        CREATE TABLE applications (
            student_email TEXT NOT NULL REFERENCES users(email),
            internship_id INTEGER NOT NULL REFERENCES internships(id),
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'Accepted', 'Rejected')),
            supervisor_email TEXT REFERENCES users(email),
            training_status TEXT NOT NULL DEFAULT 'Not started'
                CHECK (training_status IN ('Not started', 'In progress', 'Completed')),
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
    # Translate stored states while copying the rows into the new constrained table.
    expressions = {
        "status": """CASE status WHEN 'قيد المراجعة' THEN 'Pending' WHEN 'مقبول' THEN 'Accepted'
                    WHEN 'مرفوض' THEN 'Rejected' ELSE status END""",
        "training_status": """CASE training_status WHEN 'لم يبدأ' THEN 'Not started'
                    WHEN 'قيد التدريب' THEN 'In progress' WHEN 'مكتمل' THEN 'Completed'
                    ELSE training_status END""",
    }
    values = ", ".join(["rowid"] + [expressions.get(name, name) for name in fields if name in old_columns])
    db.execute(f"INSERT INTO applications ({columns}) SELECT {values} FROM previous_applications")
    db.execute("DROP TABLE previous_applications")


def prepare_catalog(db):
    db.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
    db.execute("ALTER TABLE users ADD COLUMN gpa REAL CHECK (gpa BETWEEN 0 AND 4)")
    db.execute("""
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE
        )
    """)
    db.execute("ALTER TABLE internships RENAME TO previous_internships")
    db.execute("INSERT OR IGNORE INTO companies (name) SELECT company FROM previous_internships ORDER BY id")
    db.execute("""
        CREATE TABLE internships (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            company_id INTEGER NOT NULL REFERENCES companies(id),
            weeks INTEGER NOT NULL CHECK (weeks > 0),
            is_open INTEGER NOT NULL DEFAULT 1,
            description TEXT NOT NULL DEFAULT '',
            min_gpa REAL CHECK (min_gpa BETWEEN 0 AND 4),
            capacity INTEGER CHECK (capacity >= 0),
            start_date TEXT
        )
    """)
    db.execute("""
        INSERT INTO internships (id, title, company_id, weeks, is_open)
        SELECT i.id, i.title, c.id, i.weeks, i.is_open
        FROM previous_internships AS i JOIN companies AS c ON c.name = i.company
    """)
    # SQLite retargets child keys on rename. Relink the applications before dropping the old parent.
    prepare_applications(db)
    db.execute("DROP TABLE previous_internships")


def create_catalog_view(db):
    db.execute("""
        CREATE VIEW internship_catalog AS
        SELECT i.id, i.title, c.name AS company, i.weeks, i.is_open,
               i.description, i.min_gpa, i.capacity, i.start_date,
               i.capacity - (SELECT COUNT(*) FROM applications AS a
                             WHERE a.internship_id = i.id AND a.status = 'Accepted') AS available_seats
        FROM internships AS i JOIN companies AS c ON c.id = i.company_id
    """)
