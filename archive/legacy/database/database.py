
import sqlite3
from pathlib import Path

# Older installations stored this database beside the project entry point.
DB_NAME = Path(__file__).resolve().parents[3] / "internship.db"


def connect_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK (
                role IN ('Student', 'Admin', 'Supervisor')
            ),
            gpa REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Internships (
            internship_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            min_gpa REAL NOT NULL,
            capacity INTEGER NOT NULL CHECK (capacity >= 0),
            start_date TEXT,
            FOREIGN KEY (company_id)
                REFERENCES Companies(company_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Applications (
            application_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            internship_id INTEGER NOT NULL,
            supervisor_id INTEGER,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN (
                    'Pending', 'Accepted', 'Rejected'
                )),
            training_status TEXT NOT NULL DEFAULT 'Not Started'
                CHECK (training_status IN (
                    'Not Started', 'In Progress', 'Completed'
                )),
            grade REAL,
            FOREIGN KEY (student_id)
                REFERENCES Users(user_id),
            FOREIGN KEY (internship_id)
                REFERENCES Internships(internship_id),
            FOREIGN KEY (supervisor_id)
                REFERENCES Users(user_id),
            UNIQUE(student_id, internship_id)
        )
    """)

    conn.commit()
    conn.close()
