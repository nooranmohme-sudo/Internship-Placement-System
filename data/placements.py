import sqlite3
from contextlib import closing
from pathlib import Path

from data.accounts import supervisor_emails

DATABASE = Path(__file__).resolve().parent.parent / "student_training.db"
TRAINING_STATES = ("لم يبدأ", "قيد التدريب", "مكتمل")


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
        # Add the evaluation fields to new databases and to existing course databases.
        columns = [row[1] for row in db.execute("PRAGMA table_info(applications)")]
        if "supervisor_email" not in columns:
            db.execute("ALTER TABLE applications ADD COLUMN supervisor_email TEXT")
            db.execute("""
                ALTER TABLE applications ADD COLUMN training_status TEXT NOT NULL DEFAULT 'لم يبدأ'
                CHECK (training_status IN ('لم يبدأ', 'قيد التدريب', 'مكتمل'))
            """)
            db.execute("ALTER TABLE applications ADD COLUMN grade REAL CHECK (grade BETWEEN 0 AND 100)")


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
            SELECT internships.title, internships.company, applications.status,
                   applications.training_status, applications.grade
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
            SELECT a.internship_id, a.status, i.company, i.title, a.student_email,
                   COALESCE(a.supervisor_email, '—')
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


def assign_supervisor(student_email, internship_id, supervisor_email):
    if supervisor_email not in supervisor_emails():
        raise ValueError("اختَر مشرفًا من القائمة.")
    with closing(sqlite3.connect(DATABASE)) as db, db:
        result = db.execute("""
            UPDATE applications SET supervisor_email = ?
            WHERE student_email = ? AND internship_id = ? AND status = 'مقبول'
        """, (supervisor_email, student_email, internship_id))
        return result.rowcount == 1


def assigned_students(supervisor_email):
    with closing(sqlite3.connect(DATABASE)) as db:
        return db.execute("""
            SELECT a.internship_id, a.grade, a.training_status, i.company, i.title, a.student_email
            FROM applications AS a JOIN internships AS i ON i.id = a.internship_id
            WHERE a.supervisor_email = ? AND a.status = 'مقبول'
            ORDER BY a.student_email, a.internship_id
        """, (supervisor_email,)).fetchall()


def save_evaluation(supervisor_email, student_email, internship_id, training_status, grade,
                    previous_evaluation=None):
    if training_status not in TRAINING_STATES:
        raise ValueError("اختَر حالة التدريب.")
    if grade is None or str(grade).strip() == "":
        grade = None
    else:
        try:
            grade = float(grade)
        except (TypeError, ValueError):
            raise ValueError("اكتب درجة رقمية من 0 إلى 100.")
        if not 0 <= grade <= 100:
            raise ValueError("الدرجة لازم تكون بين 0 و100.")

    query = """
        UPDATE applications SET training_status = ?, grade = ?
        WHERE student_email = ? AND internship_id = ?
          AND supervisor_email = ? AND status = 'مقبول'
    """
    params = (training_status, grade, student_email, internship_id, supervisor_email)
    if previous_evaluation is not None:
        # IS also matches a grade that was still NULL when the form was opened.
        query += " AND training_status = ? AND grade IS ?"
        params += previous_evaluation
    with closing(sqlite3.connect(DATABASE)) as db, db:
        result = db.execute(query, params)
        return result.rowcount == 1
