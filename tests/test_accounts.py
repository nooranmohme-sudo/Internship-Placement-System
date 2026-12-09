import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from data import accounts, database, placements


class AccountTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "training.db")
        location.start()
        self.addCleanup(location.stop)

    def test_login_uses_stored_hash_and_role(self):
        self.assertEqual(accounts.get_login_role(" STUDENT@EXAMPLE.COM ", "StudentDemo1"), "student")
        self.assertIsNone(accounts.get_login_role("student@example.com", "studentdemo1"))
        self.assertIsNone(accounts.get_login_role("missing@example.com", "StudentDemo1"))
        with closing(database.connect_db()) as db, db:
            hashes = [row[0] for row in db.execute("SELECT password_hash FROM users WHERE password_hash IS NOT NULL")]
            self.assertEqual(len({value.split("$")[2] for value in hashes}), 3)
            self.assertTrue(all(value.startswith("pbkdf2_sha256$600000$") for value in hashes))
            db.execute("UPDATE users SET password_hash = NULL WHERE role = 'supervisor'")
        self.assertIsNone(accounts.get_login_role("supervisor@example.com", "SupervisorDemo1"))
        self.assertEqual(accounts.supervisor_emails(), [])

    def test_migration_preserves_old_requests_and_assignments(self):
        with closing(sqlite3.connect(database.DATABASE)) as db, db:
            db.executescript("""
                CREATE TABLE internships (id INTEGER PRIMARY KEY, title TEXT, company TEXT,
                                          weeks INTEGER, is_open INTEGER);
                INSERT INTO internships VALUES (8, 'Python', 'Example', 5, 0);
                CREATE TABLE applications (
                    student_email TEXT NOT NULL, internship_id INTEGER REFERENCES internships(id),
                    status TEXT, supervisor_email TEXT, training_status TEXT, grade REAL,
                    PRIMARY KEY (student_email, internship_id)
                );
                INSERT INTO applications VALUES
                    ('student@example.com', 8, 'مقبول', 'supervisor@example.com', 'مكتمل', 0),
                    ('old-student@example.test', 8, 'مقبول', 'old-supervisor@example.test', 'مكتمل', 91.5),
                    ('waiting@example.test', 8, 'قيد المراجعة', NULL, 'لم يبدأ', NULL);
            """)
            before = db.execute("SELECT rowid, * FROM applications ORDER BY rowid").fetchall()
        database.prepare_database()
        database.prepare_database()
        with closing(database.connect_db()) as db, db:
            self.assertEqual(db.execute("SELECT rowid, * FROM applications ORDER BY rowid").fetchall(), before)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual({(r[3], r[2]) for r in db.execute("PRAGMA foreign_key_list(applications)")},
                             {("student_email", "users"), ("supervisor_email", "users"),
                              ("internship_id", "internships")})
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE applications SET supervisor_email = 'unknown@example.test'")
        self.assertIsNone(accounts.get_login_role("old-supervisor@example.test", "SupervisorDemo1"))
        self.assertEqual(accounts.supervisor_emails(), ["supervisor@example.com"])
        self.assertEqual(placements.student_applications("student@example.com")[0][4], 0)

    def test_upgrade_from_before_supervisor_evaluations(self):
        with closing(sqlite3.connect(database.DATABASE)) as db, db:
            db.executescript("""
                CREATE TABLE internships (id INTEGER PRIMARY KEY, title TEXT, company TEXT,
                                          weeks INTEGER, is_open INTEGER);
                INSERT INTO internships VALUES (1, 'Python', 'Example', 4, 1);
                CREATE TABLE applications (student_email TEXT, internship_id INTEGER, status TEXT,
                                           PRIMARY KEY(student_email, internship_id));
                INSERT INTO applications VALUES ('student@example.com', 1, 'مرفوض');
            """)
        database.prepare_database()
        self.assertEqual(placements.student_applications("student@example.com"),
                         [("Python", "Example", "مرفوض", "لم يبدأ", None)])
