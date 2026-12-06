
from contextlib import closing
from ..database.database import connect_db


class Repository:

    @staticmethod
    def fetch_one(query, params=()):
        with closing(connect_db()) as conn:
            return conn.execute(query, params).fetchone()

    @staticmethod
    def fetch_all(query, params=()):
        with closing(connect_db()) as conn:
            return conn.execute(query, params).fetchall()

    @staticmethod
    def execute(query, params=()):
        with closing(connect_db()) as conn:
            with conn:
                cursor = conn.execute(query, params)
                return cursor.lastrowid


# =========================
# Users
# =========================

def get_user_by_email(email):
    return Repository.fetch_one(
        "SELECT * FROM Users WHERE email = ?",
        (email,)
    )


def get_user_by_id(user_id):
    return Repository.fetch_one(
        "SELECT * FROM Users WHERE user_id = ?",
        (user_id,)
    )


def add_user(full_name, email, password, role, gpa=None):
    return Repository.execute("""
        INSERT INTO Users
        (full_name, email, password, role, gpa)
        VALUES (?, ?, ?, ?, ?)
    """, (full_name, email, password, role, gpa))


# =========================
# Companies
# =========================

def add_company(company_name, email):
    return Repository.execute("""
        INSERT INTO Companies (company_name, email)
        VALUES (?, ?)
    """, (company_name, email))


def get_companies():
    return Repository.fetch_all(
        "SELECT * FROM Companies"
    )


# =========================
# Internships
# =========================

def add_internship(company_id, title, min_gpa,
                   capacity, start_date, description=""):
    return Repository.execute("""
        INSERT INTO Internships
        (company_id, title, min_gpa, capacity,
         start_date, description)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (company_id, title, min_gpa,
          capacity, start_date, description))


def get_internships():
    return Repository.fetch_all("""
        SELECT Internships.*, Companies.company_name
        FROM Internships
        JOIN Companies
        ON Internships.company_id = Companies.company_id
    """)


def get_available_internships():
    return Repository.fetch_all("""
        SELECT Internships.*, Companies.company_name
        FROM Internships
        JOIN Companies
        ON Internships.company_id = Companies.company_id
        WHERE Internships.capacity > 0
    """)


def get_internship_by_id(internship_id):
    return Repository.fetch_one("""
        SELECT * FROM Internships
        WHERE internship_id = ?
    """, (internship_id,))


def update_internship(internship_id, company_id,
                      title, min_gpa, capacity,
                      start_date, description=""):
    Repository.execute("""
        UPDATE Internships
        SET company_id = ?, title = ?, min_gpa = ?,
            capacity = ?, start_date = ?, description = ?
        WHERE internship_id = ?
    """, (company_id, title, min_gpa, capacity,
          start_date, description, internship_id))


def decrease_capacity(internship_id):
    with closing(connect_db()) as conn:
        with conn:
            cursor = conn.execute("""
                UPDATE Internships
                SET capacity = capacity - 1
                WHERE internship_id = ?
                AND capacity > 0
            """, (internship_id,))
            return cursor.rowcount == 1


# =========================
# Applications
# =========================

def apply_for_internship(student_id, internship_id):
    return Repository.execute("""
        INSERT INTO Applications
        (student_id, internship_id)
        VALUES (?, ?)
    """, (student_id, internship_id))


def get_all_applications():
    return Repository.fetch_all("""
        SELECT Applications.*, Users.full_name,
               Users.gpa, Internships.title,
               Companies.company_name
        FROM Applications
        JOIN Users
        ON Applications.student_id = Users.user_id
        JOIN Internships
        ON Applications.internship_id =
           Internships.internship_id
        JOIN Companies
        ON Internships.company_id = Companies.company_id
    """)


def get_pending_applications():
    return Repository.fetch_all("""
        SELECT Applications.*, Users.full_name,
               Users.gpa, Internships.title
        FROM Applications
        JOIN Users
        ON Applications.student_id = Users.user_id
        JOIN Internships
        ON Applications.internship_id =
           Internships.internship_id
        WHERE Applications.status = 'Pending'
    """)


def get_application_by_id(app_id):
    return Repository.fetch_one("""
        SELECT * FROM Applications
        WHERE application_id = ?
    """, (app_id,))


def get_student_applications(student_id):
    return Repository.fetch_all("""
        SELECT Applications.*, Internships.title,
               Companies.company_name
        FROM Applications
        JOIN Internships
        ON Applications.internship_id =
           Internships.internship_id
        JOIN Companies
        ON Internships.company_id = Companies.company_id
        WHERE Applications.student_id = ?
    """, (student_id,))


def get_existing_application(student_id, internship_id):
    return Repository.fetch_one("""
        SELECT * FROM Applications
        WHERE student_id = ?
        AND internship_id = ?
    """, (student_id, internship_id))


def get_accepted_application(student_id):
    return Repository.fetch_one("""
        SELECT * FROM Applications
        WHERE student_id = ?
        AND status = 'Accepted'
    """, (student_id,))


def update_application_status(app_id, status):
    Repository.execute("""
        UPDATE Applications
        SET status = ?
        WHERE application_id = ?
    """, (status, app_id))


# =========================
# Supervisors
# =========================

def get_supervisors():
    return Repository.fetch_all("""
        SELECT user_id, full_name, email
        FROM Users
        WHERE role = 'Supervisor'
    """)


def assign_supervisor(app_id, supervisor_id):
    Repository.execute("""
        UPDATE Applications
        SET supervisor_id = ?
        WHERE application_id = ?
        AND status = 'Accepted'
    """, (supervisor_id, app_id))


def get_supervisor_students(supervisor_id):
    return Repository.fetch_all("""
        SELECT Applications.*, Users.full_name,
               Users.gpa, Internships.title,
               Companies.company_name
        FROM Applications
        JOIN Users
        ON Applications.student_id = Users.user_id
        JOIN Internships
        ON Applications.internship_id =
           Internships.internship_id
        JOIN Companies
        ON Internships.company_id = Companies.company_id
        WHERE Applications.supervisor_id = ?
        AND Applications.status = 'Accepted'
    """, (supervisor_id,))


def update_evaluation(app_id, grade, training_status):
    Repository.execute("""
        UPDATE Applications
        SET grade = ?, training_status = ?
        WHERE application_id = ?
        AND status = 'Accepted'
    """, (grade, training_status, app_id))
