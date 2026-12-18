import sqlite3
from pathlib import Path

from data.sample_data import add_initial_offers, add_new_placements, seed_demo_data


DATABASE = Path(__file__).resolve().parent.parent / "student_training.db"

# Demo accounts use hashed passwords. The sign-in details are in the README.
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


def database_version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def prepare_database():
    db = connect_db()
    try:
        if database_version(db) == 4:
            return
        # Another window can finish setup while we wait for the write lock.
        db.execute("BEGIN IMMEDIATE")
        version = database_version(db)
        if version == 4:
            return
        if version not in (0, 1, 2, 3):
            raise sqlite3.DatabaseError("Unsupported database version")

        if version < 3:
            prepare_tables(db, version)
        add_new_placements(db)
        db.execute("PRAGMA user_version = 4")
        db.commit()
    finally:
        db.close()


def prepare_tables(db, version):
    # Version zero can mean a new file or an older database with real requests.
    tables = []
    for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'"):
        tables.append(row[0])
    fresh = version == 0 and not tables

    if version == 0 and "users" not in tables:
        create_users(db)
    elif version < 2:
        add_profile_columns(db)

    old_offers = version < 2 and "internships" in tables
    if version < 2:
        create_companies(db)
        if old_offers:
            convert_internships(db)
        else:
            create_internships(db)
            add_initial_offers(db)
    else:
        db.execute("DROP VIEW IF EXISTS internship_catalog")

    if "applications" in tables:
        convert_applications(db)
    else:
        create_applications(db)
    # Remove the old internships only after moving the applications that refer to them.
    if old_offers:
        db.execute("DROP TABLE previous_internships")

    create_catalog_view(db)
    seed_demo_data(db, fresh)


def create_users(db):
    db.execute("""CREATE TABLE users (
        email TEXT PRIMARY KEY NOT NULL COLLATE NOCASE,
        role TEXT NOT NULL CHECK (role IN ('student', 'supervisor', 'admin')),
        password_hash TEXT,
        full_name TEXT,
        gpa REAL CHECK (gpa BETWEEN 0 AND 4)
    )""")
    sql = "INSERT INTO users (email, role, password_hash) VALUES (?, ?, ?)"
    db.executemany(sql, DEMO_ACCOUNTS)


def create_companies(db):
    db.execute("""CREATE TABLE companies (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL COLLATE NOCASE UNIQUE
    )""")


def create_internships(db):
    db.execute("""CREATE TABLE internships (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        company_id INTEGER NOT NULL REFERENCES companies(id),
        weeks INTEGER NOT NULL CHECK (weeks > 0),
        is_open INTEGER NOT NULL DEFAULT 1,
        description TEXT NOT NULL DEFAULT '',
        min_gpa REAL CHECK (min_gpa BETWEEN 0 AND 4),
        capacity INTEGER CHECK (capacity >= 0),
        start_date TEXT
    )""")


def create_applications(db):
    # The same student can apply to several internships, once per internship.
    db.execute("""CREATE TABLE applications (
        student_email TEXT NOT NULL REFERENCES users(email),
        internship_id INTEGER NOT NULL REFERENCES internships(id),
        status TEXT NOT NULL DEFAULT 'Pending'
            CHECK (status IN ('Pending', 'Accepted', 'Rejected')),
        supervisor_email TEXT REFERENCES users(email),
        training_status TEXT NOT NULL DEFAULT 'Not started'
            CHECK (training_status IN ('Not started', 'In progress', 'Completed')),
        grade REAL CHECK (grade BETWEEN 0 AND 100),
        PRIMARY KEY (student_email, internship_id)
    )""")


def create_catalog_view(db):
    # Remaining seats = capacity minus accepted applications. Pending requests use no seats.
    db.execute("""CREATE VIEW internship_catalog AS
        SELECT i.id, i.title, c.name AS company, i.weeks, i.is_open,
               i.description, i.min_gpa, i.capacity, i.start_date,
               i.capacity - (SELECT COUNT(*) FROM applications
                             WHERE internship_id = i.id AND status = 'Accepted') AS available_seats
        FROM internships AS i JOIN companies AS c ON c.id = i.company_id
    """)


# Older databases only. Keep student accounts, internship IDs and grades.
def add_profile_columns(db):
    columns = []
    for row in db.execute("PRAGMA table_info(users)"):
        columns.append(row[1])
    if "full_name" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
    if "gpa" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN gpa REAL CHECK (gpa BETWEEN 0 AND 4)")


def convert_internships(db):
    # Older versions stored the company name instead of a company ID.
    db.execute("ALTER TABLE internships RENAME TO previous_internships")
    db.execute("INSERT OR IGNORE INTO companies (name) SELECT company FROM previous_internships ORDER BY id")
    create_internships(db)
    db.execute("""
        INSERT INTO internships (id, title, company_id, weeks, is_open)
        SELECT i.id, i.title, c.id, i.weeks, i.is_open
        FROM previous_internships AS i JOIN companies AS c ON c.name = i.company
    """)


def convert_applications(db):
    db.execute("ALTER TABLE applications RENAME TO previous_applications")
    create_applications(db)
    # Keep records with missing accounts, without giving those accounts a password.
    db.execute("""INSERT OR IGNORE INTO users (email, role)
                  SELECT DISTINCT student_email, 'student' FROM previous_applications""")
    status_names = {"قيد المراجعة": "Pending", "مقبول": "Accepted", "مرفوض": "Rejected"}
    training_names = {"لم يبدأ": "Not started", "قيد التدريب": "In progress", "مكتمل": "Completed"}
    sql = """INSERT INTO applications (rowid, student_email, internship_id, status,
                                       supervisor_email, training_status, grade)
             VALUES (?, ?, ?, ?, ?, ?, ?)"""
    rows = db.execute("SELECT rowid, * FROM previous_applications")
    rows.row_factory = sqlite3.Row
    for row in rows:
        old = dict(row)
        supervisor = old.get("supervisor_email")
        if supervisor is not None:
            db.execute("INSERT OR IGNORE INTO users (email, role) VALUES (?, 'supervisor')", (supervisor,))
        status = old.get("status", "Pending")
        training = old.get("training_status", "Not started")
        db.execute(sql, (old["rowid"], old["student_email"], old["internship_id"],
                         status_names.get(status, status), supervisor,
                         training_names.get(training, training), old.get("grade")))
    db.execute("DROP TABLE previous_applications")
