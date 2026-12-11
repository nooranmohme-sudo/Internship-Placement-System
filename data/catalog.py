import sqlite3
from contextlib import closing

from business_logic.services import parse_gpa, save_offer, save_student_profile

from data.database import connect_db


def list_companies():
    with closing(connect_db()) as db:
        return [name for (name,) in db.execute("SELECT name FROM companies ORDER BY name")]


def add_company(name):
    name = name.strip()
    if not name:
        raise ValueError("Enter a company name.")
    with closing(connect_db()) as db, db:
        result = db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (name,))
        if result.rowcount == 0:
            raise ValueError("This company is already registered.")


def list_offers(student_email=None):
    query = "SELECT * FROM internship_catalog"
    params = ()
    if student_email is not None:
        query += """
            WHERE is_open = 1 AND (available_seats IS NULL OR available_seats > 0)
              AND id NOT IN (SELECT internship_id FROM applications WHERE student_email = ?)
        """
        params = (student_email,)
    with closing(connect_db()) as db:
        db.row_factory = sqlite3.Row
        return db.execute(query + " ORDER BY id", params).fetchall()


def student_profiles(email=None):
    query = "SELECT email, full_name, gpa FROM users WHERE role = 'student'"
    params = ()
    if email is not None:
        query += " AND email = ?"
        params = (email,)
    with closing(connect_db()) as db:
        return db.execute(query + " ORDER BY email", params).fetchall()
