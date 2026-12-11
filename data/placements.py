from contextlib import closing

from business_logic.services import decide_application, submit_application
from data import catalog
from data.database import connect_db, prepare_database

TRAINING_STATES = ("Not started", "In progress", "Completed")
APPLICATION_STATUSES = ("Pending", "Accepted", "Rejected")


def available_internships(email):
    return [(r["id"], r["title"], r["company"], r["weeks"]) for r in catalog.list_offers(email)]


def student_applications(email):
    with closing(connect_db()) as db:
        return db.execute("""
            SELECT i.title, i.company, applications.status,
                   applications.training_status, applications.grade
            FROM applications JOIN internship_catalog AS i ON i.id = applications.internship_id
            WHERE applications.student_email = ?
            ORDER BY applications.rowid DESC
        """, (email,)).fetchall()


def add_internship(title, company, weeks):
    return catalog.save_offer(title, company, weeks)


def all_applications(search="", status=""):
    with closing(connect_db()) as db:
        return db.execute("""
            SELECT a.internship_id, a.status, i.company, i.title, a.student_email,
                   COALESCE(a.supervisor_email, '—'), COALESCE(u.full_name, '—'), COALESCE(u.gpa, '—')
            FROM applications AS a JOIN internship_catalog AS i ON i.id = a.internship_id
            JOIN users AS u ON u.email = a.student_email
            WHERE (:status = '' OR a.status = :status)
              AND (:search = ''
                   OR instr(lower(u.full_name), lower(:search)) > 0
                   OR instr(lower(a.student_email), lower(:search)) > 0)
            ORDER BY a.rowid DESC
        """, {"search": search.strip(), "status": status}).fetchall()


def admin_reports():
    with closing(connect_db()) as db:
        # Read both reports from the same snapshot if another admin accepts a request.
        db.execute("BEGIN")
        status_counts = dict.fromkeys(APPLICATION_STATUSES, 0)
        status_counts.update(db.execute("SELECT status, COUNT(*) FROM applications GROUP BY status"))
        seats = db.execute("""
            SELECT i.id, i.title, i.company, i.capacity, COUNT(a.student_email) AS accepted,
                   i.capacity - COUNT(a.student_email) AS remaining
            FROM internship_catalog AS i
            LEFT JOIN applications AS a ON a.internship_id = i.id AND a.status = 'Accepted'
            GROUP BY i.id
            ORDER BY i.id
        """).fetchall()
        return status_counts, seats


def assign_supervisor(student_email, internship_id, supervisor_email):
    with closing(connect_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        supervisor = db.execute("""
            SELECT email FROM users WHERE email = ? AND role = 'supervisor'
              AND password_hash IS NOT NULL
        """, (supervisor_email,)).fetchone()
        if supervisor is None:
            raise ValueError("Choose a supervisor from the list.")
        result = db.execute("""
            UPDATE applications SET supervisor_email = ?
            WHERE student_email = ? AND internship_id = ? AND status = 'Accepted'
        """, (supervisor[0], student_email, internship_id))
        return result.rowcount == 1


def assigned_students(supervisor_email):
    with closing(connect_db()) as db:
        return db.execute("""
            SELECT a.internship_id, a.grade, a.training_status, i.company, i.title, a.student_email,
                   COALESCE(u.full_name, '—')
            FROM applications AS a JOIN internship_catalog AS i ON i.id = a.internship_id
            JOIN users AS u ON u.email = a.student_email
            WHERE a.supervisor_email = ? AND a.status = 'Accepted'
            ORDER BY a.student_email, a.internship_id
        """, (supervisor_email,)).fetchall()


def save_evaluation(supervisor_email, student_email, internship_id, training_status, grade,
                    previous_evaluation=None):
    if training_status not in TRAINING_STATES:
        raise ValueError("Select a valid training status.")
    if grade is None or str(grade).strip() == "":
        grade = None
    else:
        try:
            grade = float(grade)
        except (TypeError, ValueError):
            raise ValueError("Enter a numeric grade from 0 to 100.")
        if not 0 <= grade <= 100:
            raise ValueError("Grade must be between 0 and 100.")

    query = """
        UPDATE applications SET training_status = ?, grade = ?
        WHERE student_email = ? AND internship_id = ?
          AND supervisor_email = ? AND status = 'Accepted'
    """
    params = (training_status, grade, student_email, internship_id, supervisor_email)
    if previous_evaluation is not None:
        # IS also matches a grade that was still NULL when the form was opened.
        query += " AND training_status = ? AND grade IS ?"
        params += previous_evaluation
    with closing(connect_db()) as db, db:
        result = db.execute(query, params)
        return result.rowcount == 1
