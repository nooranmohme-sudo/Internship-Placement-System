import sqlite3
from contextlib import closing, contextmanager

from data.database import connect_db


def fetch_all(sql, params=(), named_rows=False):
    """Run one SELECT and close the connection after reading the rows."""
    with closing(connect_db()) as db:
        if named_rows:
            db.row_factory = sqlite3.Row
        cursor = db.execute(sql, params)
        return cursor.fetchall()


@contextmanager
def write_transaction():
    # Keep the check and the write together so two admins cannot take the last seat.
    with closing(connect_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        # The with block commits on success and rolls back on error.
        yield db


# Applications and decisions
def application_details(db, email, internship_id):
    sql = """
        SELECT u.email, u.gpa, i.min_gpa, i.available_seats
        FROM internship_catalog AS i
        JOIN users AS u ON u.email = ?
        WHERE i.id = ? AND i.is_open = 1
          AND u.role = 'student' AND u.password_hash IS NOT NULL
    """
    cursor = db.execute(sql, (email, internship_id))
    return cursor.fetchone()


def insert_application(db, email, internship_id):
    # A duplicate request leaves the original status and grade unchanged.
    sql = """
        INSERT INTO applications (student_email, internship_id)
        VALUES (?, ?)
        ON CONFLICT(student_email, internship_id) DO NOTHING
    """
    cursor = db.execute(sql, (email, internship_id))
    return cursor.rowcount == 1


def pending_offer(db, email, internship_id):
    sql = """
        SELECT i.available_seats
        FROM applications AS a
        JOIN internship_catalog AS i ON i.id = a.internship_id
        WHERE a.student_email = ? AND a.internship_id = ? AND a.status = 'Pending'
    """
    cursor = db.execute(sql, (email, internship_id))
    return cursor.fetchone()


def accepted_training(db, email):
    sql = """
        SELECT i.title
        FROM applications AS a
        JOIN internships AS i ON i.id = a.internship_id
        WHERE a.student_email = ? COLLATE NOCASE AND a.status = 'Accepted'
        ORDER BY i.id LIMIT 1
    """
    cursor = db.execute(sql, (email,))
    return cursor.fetchone()


def update_decision(db, email, internship_id, decision):
    sql = """
        UPDATE applications
        SET status = ?
        WHERE student_email = ? AND internship_id = ? AND status = 'Pending'
    """
    cursor = db.execute(sql, (decision, email, internship_id))
    return cursor.rowcount == 1


def accepted_count(db, offer_id):
    sql = "SELECT COUNT(*) FROM applications WHERE internship_id = ? AND status = 'Accepted'"
    cursor = db.execute(sql, (offer_id,))
    return cursor.fetchone()[0]


# Companies, internships and student profiles
def insert_company(db, name):
    sql = "INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING"
    cursor = db.execute(sql, (name,))
    return cursor.rowcount == 1


def store_offer(db, title, company, weeks, minimum, seats, start, description, offer_id):
    # Reuse the same company ID when a company offers several internships.
    insert_company(db, company)
    cursor = db.execute("SELECT id FROM companies WHERE name = ?", (company,))
    company_id = cursor.fetchone()[0]
    values = (title, company_id, weeks, minimum, seats, start, description)

    if offer_id is None:
        sql = """
            INSERT INTO internships (title, company_id, weeks, min_gpa, capacity, start_date, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor = db.execute(sql, values)
        return cursor.lastrowid

    sql = """
        UPDATE internships
        SET title = ?, company_id = ?, weeks = ?, min_gpa = ?,
            capacity = ?, start_date = ?, description = ?
        WHERE id = ?
    """
    cursor = db.execute(sql, values + (offer_id,))
    if cursor.rowcount == 0:
        return None
    return offer_id


def update_student_profile(email, name, gpa):
    sql = """
        UPDATE users SET full_name = ?, gpa = ?
        WHERE email = ? AND role = 'student'
    """
    with write_transaction() as db:
        cursor = db.execute(sql, (name, gpa, email))
        return cursor.rowcount == 1
