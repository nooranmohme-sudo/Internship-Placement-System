import sqlite3
from pathlib import Path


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


def prepare_database():
    db = connect_db()
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            # Another window may finish setup while we wait for the write lock.
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 4:
            return

        # Leave any other existing database untouched.
        if version != 0 or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
            raise sqlite3.DatabaseError("Unsupported database format.")

        create_users(db)
        create_companies(db)
        create_internships(db)
        create_applications(db)
        create_catalog_view(db)
        db.execute("PRAGMA user_version = 4")
        db.commit()
    finally:
        db.close()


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
