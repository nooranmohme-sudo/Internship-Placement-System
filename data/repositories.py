from contextlib import closing, contextmanager

from data.database import connect_db


@contextmanager
def write_transaction():
    # The seat check and the following write must see the same committed data.
    with closing(connect_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def application_details(db, email, internship_id):
    return db.execute("""
        SELECT u.email, u.gpa, i.min_gpa, i.available_seats
        FROM internship_catalog AS i JOIN users AS u ON u.email = ?
        WHERE i.id = ? AND i.is_open = 1 AND u.role = 'student' AND u.password_hash IS NOT NULL
    """, (email, internship_id)).fetchone()


def insert_application(db, email, internship_id):
    return db.execute("""
        INSERT INTO applications (student_email, internship_id) VALUES (?, ?)
        ON CONFLICT(student_email, internship_id) DO NOTHING
    """, (email, internship_id)).rowcount == 1


def pending_offer(db, email, internship_id):
    return db.execute("""
        SELECT i.available_seats FROM applications AS a JOIN internship_catalog AS i ON i.id = a.internship_id
        WHERE a.student_email = ? AND i.id = ? AND a.status = 'قيد المراجعة'
    """, (email, internship_id)).fetchone()


def accepted_training(db, email):
    return db.execute("""
        SELECT i.title FROM applications AS a JOIN internships AS i ON i.id = a.internship_id
        WHERE a.student_email = ? COLLATE NOCASE AND a.status = 'مقبول'
        ORDER BY i.id LIMIT 1
    """, (email,)).fetchone()


def update_decision(db, email, internship_id, decision):
    return db.execute("""
        UPDATE applications SET status = ?
        WHERE student_email = ? AND internship_id = ? AND status = 'قيد المراجعة'
    """, (decision, email, internship_id)).rowcount == 1


def accepted_count(db, offer_id):
    return db.execute("SELECT COUNT(*) FROM applications WHERE internship_id = ? AND status = 'مقبول'",
                      (offer_id,)).fetchone()[0]


def store_offer(db, title, company, weeks, minimum, seats, start, description, offer_id):
    db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (company,))
    company_id = db.execute("SELECT id FROM companies WHERE name = ?", (company,)).fetchone()[0]
    values = (title, company_id, weeks, minimum, seats, start, description)
    if offer_id is None:
        return db.execute("""
            INSERT INTO internships (title, company_id, weeks, min_gpa, capacity, start_date, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, values).lastrowid
    changed = db.execute("""
        UPDATE internships SET title=?, company_id=?, weeks=?, min_gpa=?, capacity=?,
                               start_date=?, description=? WHERE id=?
    """, values + (offer_id,))
    return offer_id if changed.rowcount else None


def update_student_profile(email, name, gpa):
    with closing(connect_db()) as db, db:
        return db.execute("""
            UPDATE users SET full_name = ?, gpa = ? WHERE email = ? AND role = 'student'
        """, (name, gpa, email)).rowcount == 1
