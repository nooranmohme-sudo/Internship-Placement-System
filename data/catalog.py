import sqlite3
from contextlib import closing
from datetime import date

from data.database import connect_db


def list_companies():
    with closing(connect_db()) as db:
        return [name for (name,) in db.execute("SELECT name FROM companies ORDER BY name")]


def add_company(name):
    name = name.strip()
    if not name:
        raise ValueError("اكتب اسم الشركة.")
    with closing(connect_db()) as db, db:
        result = db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (name,))
        if result.rowcount == 0:
            raise ValueError("الشركة مسجلة بالفعل.")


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


def parse_gpa(value):
    if value is None or not str(value).strip():
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("اكتب المعدل من 0 إلى 4.")
    if not 0 <= number <= 4:
        raise ValueError("اكتب المعدل من 0 إلى 4.")
    return number


def save_offer(title, company, weeks, min_gpa="", capacity="", start_date="", description="", *, offer_id=None):
    title, company = title.strip(), company.strip()
    if not title or not company:
        raise ValueError("اكتب اسم التدريب واسم الشركة.")
    try:
        weeks = int(str(weeks).strip())
        seats = int(str(capacity).strip()) if capacity is not None and str(capacity).strip() else None
    except ValueError:
        raise ValueError("اكتب المدة وعدد المقاعد بأعداد صحيحة.")
    if not 1 <= weeks <= 2**63 - 1 or (seats is not None and not 0 <= seats <= 2**63 - 1):
        raise ValueError("المدة تبدأ من أسبوع وعدد المقاعد من صفر.")
    minimum = parse_gpa(min_gpa)
    start = (start_date or "").strip() or None
    if start:
        try:
            parsed = date.fromisoformat(start)
        except ValueError:
            raise ValueError("اكتب تاريخ البداية بالصيغة YYYY-MM-DD.")
        if parsed.isoformat() != start:
            raise ValueError("اكتب تاريخ البداية بالصيغة YYYY-MM-DD.")

    with closing(connect_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (company,))
        company_id = db.execute("SELECT id FROM companies WHERE name = ?", (company,)).fetchone()[0]
        values = (title, company_id, weeks, minimum, seats, start, description.strip())
        if offer_id is None:
            return db.execute("""
                INSERT INTO internships (title, company_id, weeks, min_gpa, capacity, start_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, values).lastrowid
        accepted = db.execute("""
            SELECT COUNT(*) FROM applications WHERE internship_id = ? AND status = 'مقبول'
        """, (offer_id,)).fetchone()[0]
        if seats is not None and seats < accepted:
            raise ValueError("إجمالي المقاعد أقل من عدد الطلاب المقبولين بالفعل.")
        changed = db.execute("""
            UPDATE internships SET title=?, company_id=?, weeks=?, min_gpa=?, capacity=?,
                                   start_date=?, description=? WHERE id=?
        """, values + (offer_id,))
        if not changed.rowcount:
            raise ValueError("فرصة التدريب لم تعد موجودة.")
        return offer_id


def student_profiles(email=None):
    query = "SELECT email, full_name, gpa FROM users WHERE role = 'student'"
    params = ()
    if email is not None:
        query += " AND email = ?"
        params = (email,)
    with closing(connect_db()) as db:
        return db.execute(query + " ORDER BY email", params).fetchall()


def save_student_profile(email, full_name, gpa):
    name = full_name.strip()
    if not name:
        raise ValueError("اكتب اسم الطالب.")
    with closing(connect_db()) as db, db:
        changed = db.execute("""
            UPDATE users SET full_name = ?, gpa = ? WHERE email = ? AND role = 'student'
        """, (name, parse_gpa(gpa), email))
        if not changed.rowcount:
            raise ValueError("اختَر طالبًا مسجّلًا.")
