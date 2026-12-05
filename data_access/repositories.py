
from database.database import connect_db


def get_user_by_email(email):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM Users WHERE email = ?",
        (email,)
    )

    user = cursor.fetchone()
    conn.close()

    return user


def get_available_internships():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            Internships.*,
            Companies.company_name
        FROM Internships
        JOIN Companies
        ON Internships.company_id = Companies.company_id
        WHERE Internships.capacity > 0
    """)

    internships = cursor.fetchall()
    conn.close()

    return internships


def add_company(company_name, email):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Companies (company_name, email)
        VALUES (?, ?)
    """, (company_name, email))

    conn.commit()
    conn.close()


def add_internship(company_id, title, min_gpa, capacity, start_date):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Internships
        (company_id, title, min_gpa, capacity, start_date)
        VALUES (?, ?, ?, ?, ?)
    """, (company_id, title, min_gpa, capacity, start_date))

    conn.commit()
    conn.close()


def apply_for_internship(student_id, internship_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Applications (student_id, internship_id)
        VALUES (?, ?)
    """, (student_id, internship_id))

    conn.commit()
    conn.close()


def get_pending_applications():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Applications.*, Users.full_name,
               Internships.title
        FROM Applications
        JOIN Users
        ON Applications.student_id = Users.user_id
        JOIN Internships
        ON Applications.internship_id = Internships.internship_id
        WHERE Applications.status = 'Pending'
    """)

    applications = cursor.fetchall()
    conn.close()

    return applications


def update_application_status(app_id, status):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE Applications
        SET status = ?
        WHERE application_id = ?
    """, (status, app_id))

    conn.commit()
    conn.close()


def get_student_applications(student_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Applications.*, Internships.title
        FROM Applications
        JOIN Internships
        ON Applications.internship_id = Internships.internship_id
        WHERE Applications.student_id = ?
    """, (student_id,))

    applications = cursor.fetchall()
    conn.close()

    return applications
