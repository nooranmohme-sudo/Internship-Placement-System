import sqlite3
from contextlib import closing
from pathlib import Path


DATABASE = Path(__file__).with_name("student_training.db")


def prepare_database():
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'internships'"
        ).fetchone()
        if existing is None:
            db.execute("""
                CREATE TABLE internships (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    weeks INTEGER NOT NULL,
                    is_open INTEGER NOT NULL DEFAULT 1
                )
            """)
            db.executemany(
                "INSERT INTO internships (title, company, weeks) VALUES (?, ?, ?)",
                [
                    ("تحليل البيانات", "شركة أفق", 6),
                    ("تطوير تطبيقات بايثون", "شركة نواة", 8),
                    ("اختبار البرمجيات", "شركة مدار", 4),
                ],
            )
        db.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                student_email TEXT NOT NULL,
                internship_id INTEGER NOT NULL REFERENCES internships(id),
                status TEXT NOT NULL DEFAULT 'قيد المراجعة'
                    CHECK (status IN ('قيد المراجعة', 'مقبول', 'مرفوض')),
                PRIMARY KEY (student_email, internship_id)
            )
        """)


def available_internships(email):
    with closing(sqlite3.connect(DATABASE)) as db:
        return db.execute("""
            SELECT id, title, company, weeks FROM internships
            WHERE is_open = 1 AND id NOT IN (
                SELECT internship_id FROM applications WHERE student_email = ?
            )
            ORDER BY id
        """, (email,)).fetchall()


def submit_application(email, internship_id):
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        result = db.execute("""
            INSERT INTO applications (student_email, internship_id)
            SELECT ?, id FROM internships WHERE id = ? AND is_open = 1
            ON CONFLICT(student_email, internship_id) DO NOTHING
        """, (email, internship_id))
        return result.rowcount == 1


def student_applications(email):
    with closing(sqlite3.connect(DATABASE)) as db:
        return db.execute("""
            SELECT internships.title, internships.company, applications.status
            FROM applications JOIN internships ON internships.id = applications.internship_id
            WHERE applications.student_email = ?
            ORDER BY applications.rowid DESC
        """, (email,)).fetchall()


def add_internship(title, company, weeks):
    title = title.strip()
    company = company.strip()
    if not title or not company:
        raise ValueError("اكتب اسم التدريب واسم الشركة.")
    try:
        weeks = int(str(weeks).strip())
    except ValueError:
        raise ValueError("اكتب مدة التدريب كعدد صحيح من الأسابيع.")
    if not 1 <= weeks <= 2**63 - 1:
        raise ValueError("اكتب عدد أسابيع موجبًا يمكن حفظه.")

    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute(
            "INSERT INTO internships (title, company, weeks) VALUES (?, ?, ?)",
            (title, company, weeks),
        )


def all_applications():
    with closing(sqlite3.connect(DATABASE)) as db:
        return db.execute("""
            SELECT a.internship_id, a.status, i.company, i.title, a.student_email
            FROM applications AS a JOIN internships AS i ON i.id = a.internship_id
            ORDER BY a.rowid DESC
        """).fetchall()


def decide_application(email, internship_id, decision):
    if decision not in ("مقبول", "مرفوض"):
        raise ValueError("اختر القبول أو الرفض.")
    with closing(sqlite3.connect(DATABASE)) as db, db:
        result = db.execute("""
            UPDATE applications SET status = ?
            WHERE student_email = ? AND internship_id = ? AND status = 'قيد المراجعة'
        """, (decision, email, internship_id))
        return result.rowcount == 1
