
import sqlite3

DB_NAME = "internship.db"


def connect_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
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
            role TEXT NOT NULL,
            gpa REAL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS Companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS Internships (
            internship_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            title TEXT NOT NULL,
            min_gpa REAL NOT NULL,
            capacity INTEGER NOT NULL,
            start_date TEXT,
            FOREIGN KEY (company_id) REFERENCES Companies(company_id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS Applications (
            application_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            internship_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            grade REAL,
            FOREIGN KEY (student_id) REFERENCES Users(user_id),
            FOREIGN KEY (internship_id) REFERENCES Internships(internship_id),
            UNIQUE(student_id, internship_id)
        )
    """)

    conn.commit()
    conn.close()
