from contextlib import closing

from business_logic.services import decide_application, submit_application
from data import catalog, repositories
from data.database import connect_db, prepare_database

TRAINING_STATES = ("Not started", "In progress", "Completed")
APPLICATION_STATUSES = ("Pending", "Accepted", "Rejected")


# Student dashboard
def available_internships(email):
    offers = []
    for row in catalog.list_offers(email):
        offers.append((row["id"], row["title"], row["company"], row["weeks"]))
    return offers


def student_applications(email):
    sql = """
        SELECT i.title, i.company, a.status, a.training_status, a.grade
        FROM applications AS a
        JOIN internship_catalog AS i ON i.id = a.internship_id
        WHERE a.student_email = ?
        ORDER BY a.rowid DESC
    """
    return repositories.fetch_all(sql, (email,))


# Admin dashboard
def add_internship(title, company, weeks):
    return catalog.save_offer(title, company, weeks)


def all_applications(search="", status=""):
    # An empty status includes every application.
    sql = """
        SELECT a.internship_id, a.status, i.company, i.title, a.student_email,
               COALESCE(a.supervisor_email, '—'), COALESCE(u.full_name, '—'), COALESCE(u.gpa, '—')
        FROM applications AS a
        JOIN internship_catalog AS i ON i.id = a.internship_id
        JOIN users AS u ON u.email = a.student_email
        WHERE (:status = '' OR a.status = :status)
    """
    params = {"status": status}
    search = search.strip()
    if search:
        # INSTR finds the exact text, even if the email contains _ or %.
        sql += """
            AND (instr(lower(u.full_name), lower(:search)) > 0
                 OR instr(lower(a.student_email), lower(:search)) > 0)
        """
        params["search"] = search

    sql += " ORDER BY a.rowid DESC"
    return repositories.fetch_all(sql, params)


def application_counts(db):
    # Include statuses that do not have any applications yet.
    counts = {}
    for status in APPLICATION_STATUSES:
        counts[status] = 0

    sql = "SELECT status, COUNT(*) FROM applications GROUP BY status"
    for status, total in db.execute(sql):
        counts[status] = total
    return counts


def seat_report(db):
    # LEFT JOIN keeps internships with no accepted students in the report.
    sql = """
        SELECT i.id, i.title, i.company, i.capacity,
               COUNT(a.student_email) AS accepted,
               i.capacity - COUNT(a.student_email) AS remaining
        FROM internship_catalog AS i
        LEFT JOIN applications AS a ON a.internship_id = i.id AND a.status = 'Accepted'
        GROUP BY i.id
        ORDER BY i.id
    """
    cursor = db.execute(sql)
    return cursor.fetchall()


def admin_reports():
    with closing(connect_db()) as db:
        # Both reports must reflect the same moment, even if another admin is working.
        db.execute("BEGIN")
        counts = application_counts(db)
        seats = seat_report(db)
        return counts, seats


def assign_supervisor(student_email, internship_id, supervisor_email):
    with repositories.write_transaction() as db:
        sql = """
            SELECT email FROM users
            WHERE email = ? AND role = 'supervisor' AND password_hash IS NOT NULL
        """
        cursor = db.execute(sql, (supervisor_email,))
        supervisor = cursor.fetchone()
        if supervisor is None:
            raise ValueError("Choose a supervisor from the list.")

        sql = """
            UPDATE applications SET supervisor_email = ?
            WHERE student_email = ? AND internship_id = ? AND status = 'Accepted'
        """
        cursor = db.execute(sql, (supervisor[0], student_email, internship_id))
        return cursor.rowcount == 1


# Supervisor dashboard
def assigned_students(supervisor_email):
    sql = """
        SELECT a.internship_id, a.grade, a.training_status, i.company, i.title,
               a.student_email, COALESCE(u.full_name, '—')
        FROM applications AS a
        JOIN internship_catalog AS i ON i.id = a.internship_id
        JOIN users AS u ON u.email = a.student_email
        WHERE a.supervisor_email = ? AND a.status = 'Accepted'
        ORDER BY a.student_email, a.internship_id
    """
    return repositories.fetch_all(sql, (supervisor_email,))


def parse_grade(value):
    # An empty field means no grade yet. A grade of zero is valid.
    if value is None or str(value).strip() == "":
        return None
    try:
        grade = float(value)
    except (TypeError, ValueError):
        raise ValueError("Enter a numeric grade from 0 to 100.")
    if 0 <= grade <= 100:
        return grade
    raise ValueError("Grade must be between 0 and 100.")


def save_evaluation(supervisor_email, student_email, internship_id, training_status, grade,
                    previous_evaluation=None):
    if training_status not in TRAINING_STATES:
        raise ValueError("Select a valid training status.")
    grade = parse_grade(grade)

    sql = """
        UPDATE applications SET training_status = ?, grade = ?
        WHERE student_email = ? AND internship_id = ?
          AND supervisor_email = ? AND status = 'Accepted'
    """
    params = (training_status, grade, student_email, internship_id, supervisor_email)
    if previous_evaluation is not None:
        # Do not overwrite a newer evaluation. IS also compares missing grades.
        old_status, old_grade = previous_evaluation
        sql += " AND training_status = ? AND grade IS ?"
        params += (old_status, old_grade)

    with repositories.write_transaction() as db:
        cursor = db.execute(sql, params)
        return cursor.rowcount == 1
