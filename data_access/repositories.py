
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
