
import hashlib
import hmac
import secrets
import sqlite3

from contextlib import closing
from ..database.database import connect_db
from ..data_access import repositories as repo


class BusinessService:

    @staticmethod
    def hash_password(password):
        salt = secrets.token_hex(16)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            600000
        ).hex()

        return salt + ":" + hashed

    @staticmethod
    def verify_password(password, stored_password):
        if ":" not in stored_password:
            return False

        salt, stored_hash = stored_password.split(":", 1)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            600000
        ).hex()

        return hmac.compare_digest(hashed, stored_hash)


# =========================
# Login
# =========================

def login_user(email, password):
    user = repo.get_user_by_email(email.strip().lower())

    if user is None:
        return None

    if not BusinessService.verify_password(
        password, user["password"]
    ):
        return None

    user_data = dict(user)
    user_data.pop("password", None)

    return user_data


def has_role(user_id, role):
    user = repo.get_user_by_id(user_id)

    return user is not None and user["role"] == role


# =========================
# Student Registration
# =========================

def register_student(full_name, email, password, gpa):
    email = email.strip().lower()

    if not full_name.strip() or "@" not in email:
        return False, "Invalid name or email."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    try:
        gpa = float(gpa)
    except (ValueError, TypeError):
        return False, "Invalid GPA."

    if not 0 <= gpa <= 4:
        return False, "GPA must be between 0 and 4."

    if repo.get_user_by_email(email):
        return False, "Email already exists."

    hashed_password = BusinessService.hash_password(password)

    try:
        repo.add_user(
            full_name.strip(),
            email,
            hashed_password,
            "Student",
            gpa
        )
    except sqlite3.IntegrityError:
        return False, "Unable to create account."

    return True, "Account created successfully."


# =========================
# Student Operations
# =========================

def apply_internship(student_id, internship_id):

    student = repo.get_user_by_id(student_id)
    internship = repo.get_internship_by_id(internship_id)

    if student is None or student["role"] != "Student":
        return False, "Invalid student."

    if internship is None:
        return False, "Internship not found."

    if student["gpa"] is None:
        return False, "Student GPA is missing."

    if student["gpa"] < internship["min_gpa"]:
        return False, "Your GPA is below the minimum."

    if internship["capacity"] <= 0:
        return False, "No available seats."

    if repo.get_existing_application(
        student_id, internship_id
    ):
        return False, "You already applied."

    if repo.get_accepted_application(student_id):
        return False, "You already have an accepted internship."

    try:
        repo.apply_for_internship(
            student_id, internship_id
        )
    except sqlite3.IntegrityError:
        return False, "Unable to submit application."

    return True, "Application submitted successfully."


def view_available_internships():
    return repo.get_available_internships()


def view_student_applications(student_id):
    return repo.get_student_applications(student_id)


# =========================
# Admin Operations
# =========================

def create_company(admin_id, company_name, email):

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    if not company_name.strip():
        return False, "Company name is required."

    repo.add_company(company_name.strip(), email.strip())

    return True, "Company added successfully."


def create_internship(admin_id, company_id, title,
                      min_gpa, capacity, start_date,
                      description=""):

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    try:
        min_gpa = float(min_gpa)
        capacity = int(capacity)
    except (ValueError, TypeError):
        return False, "Invalid GPA or capacity."

    if not title.strip():
        return False, "Internship title is required."

    if not 0 <= min_gpa <= 4:
        return False, "Minimum GPA must be between 0 and 4."

    if capacity <= 0:
        return False, "Capacity must be greater than zero."

    try:
        repo.add_internship(
            company_id,
            title.strip(),
            min_gpa,
            capacity,
            start_date,
            description
        )
    except sqlite3.IntegrityError:
        return False, "Invalid company or internship data."

    return True, "Internship added successfully."


# =========================
# Applications Management
# =========================

def accept_application(admin_id, app_id):

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    with closing(connect_db()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            application = conn.execute("""
                SELECT Applications.*, Users.gpa,
                       Internships.min_gpa,
                       Internships.capacity
                FROM Applications
                JOIN Users
                ON Applications.student_id = Users.user_id
                JOIN Internships
                ON Applications.internship_id =
                   Internships.internship_id
                WHERE application_id = ?
            """, (app_id,)).fetchone()

            if application is None:
                return False, "Application not found."

            if application["status"] != "Pending":
                return False, "Application already processed."

            if application["gpa"] is None:
                return False, "Student GPA is missing."

            if application["gpa"] < application["min_gpa"]:
                return False, "Student GPA is too low."

            if application["capacity"] <= 0:
                return False, "No available seats."

            accepted = conn.execute("""
                SELECT application_id
                FROM Applications
                WHERE student_id = ?
                AND status = 'Accepted'
            """, (application["student_id"],)).fetchone()

            if accepted:
                return False, "Student already accepted elsewhere."

            conn.execute("""
                UPDATE Applications
                SET status = 'Accepted'
                WHERE application_id = ?
            """, (app_id,))

            conn.execute("""
                UPDATE Internships
                SET capacity = capacity - 1
                WHERE internship_id = ?
            """, (application["internship_id"],))

    return True, "Application accepted successfully."


def reject_application(admin_id, app_id):

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    with closing(connect_db()) as conn:
        with conn:
            cursor = conn.execute("""
                UPDATE Applications
                SET status = 'Rejected'
                WHERE application_id = ?
                AND status = 'Pending'
            """, (app_id,))

            if cursor.rowcount != 1:
                return False, "Application not found or already processed."

    return True, "Application rejected successfully."


# =========================
# Supervisor Operations
# =========================

def assign_supervisor_to_student(
    admin_id, app_id, supervisor_id
):

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    if not has_role(supervisor_id, "Supervisor"):
        return False, "Invalid supervisor."

    application = repo.get_application_by_id(app_id)

    if application is None:
        return False, "Application not found."

    if application["status"] != "Accepted":
        return False, "Student must be accepted first."

    repo.assign_supervisor(app_id, supervisor_id)

    return True, "Supervisor assigned successfully."


def view_supervisor_students(supervisor_id):

    if not has_role(supervisor_id, "Supervisor"):
        return []

    return repo.get_supervisor_students(supervisor_id)


def save_evaluation(supervisor_id, app_id,
                    grade, training_status):

    if not has_role(supervisor_id, "Supervisor"):
        return False, "Access denied."

    application = repo.get_application_by_id(app_id)

    if application is None:
        return False, "Application not found."

    if application["supervisor_id"] != supervisor_id:
        return False, "This student is not assigned to you."

    if application["status"] != "Accepted":
        return False, "Student is not accepted."

    if training_status not in (
        "Not Started", "In Progress", "Completed"
    ):
        return False, "Invalid training status."

    if grade is None or grade == "":
        grade = None

        if training_status == "Completed":
            return False, "Final grade is required."

    else:
        try:
            grade = float(grade)
        except (ValueError, TypeError):
            return False, "Invalid grade."

        if not 0 <= grade <= 100:
            return False, "Grade must be between 0 and 100."

    repo.update_evaluation(
        app_id, grade, training_status
    )

    return True, "Evaluation saved successfully."
                        
def view_companies(admin_id):
    if not has_role(admin_id, "Admin"):
        return []

    return repo.get_companies()


def view_internships(admin_id):
    if not has_role(admin_id, "Admin"):
        return []

    return repo.get_internships()


def edit_internship(admin_id, internship_id,
                    company_id, title, min_gpa,
                    capacity, start_date,
                    description=""):

    from datetime import date

    if not has_role(admin_id, "Admin"):
        return False, "Access denied."

    if repo.get_internship_by_id(internship_id) is None:
        return False, "Internship not found."

    try:
        min_gpa = float(min_gpa)
        capacity = int(capacity)
        date.fromisoformat(start_date)

    except (ValueError, TypeError):
        return False, "Invalid GPA, capacity or date."

    if not title.strip():
        return False, "Title is required."

    if not 0 <= min_gpa <= 4:
        return False, "GPA must be between 0 and 4."

    if capacity < 0:
        return False, "Capacity cannot be negative."

    try:
        repo.update_internship(
            internship_id,
            company_id,
            title.strip(),
            min_gpa,
            capacity,
            start_date,
            description
        )

    except sqlite3.IntegrityError:
        return False, "Invalid internship data."

    return True, "Internship updated successfully."

def view_all_applications(admin_id):

    if not has_role(admin_id, "Admin"):
        return []

    return repo.get_all_applications()


def view_supervisors(admin_id):

    if not has_role(admin_id, "Admin"):
        return []

    return repo.get_supervisors()

