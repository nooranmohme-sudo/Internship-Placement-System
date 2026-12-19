import sqlite3
from contextlib import closing

from data import accounts, catalog, database, placements
from business_logic import services
from tests.fixtures import DatabaseTestCase, TEST_PASSWORDS


class AccountTests(DatabaseTestCase):
    def test_new_database_starts_with_only_the_three_logins(self):
        for role, password in TEST_PASSWORDS.items():
            self.assertEqual(accounts.get_login_role(role + "@example.com", password), role)
        with closing(database.connect_db()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 3)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(catalog.student_profiles(), [("student@example.com", None, None)])
        self.assertEqual(catalog.list_companies(), [])
        self.assertEqual(catalog.list_offers(), [])
        self.assertEqual(placements.all_applications(), [])
        self.assertEqual(placements.assigned_students("supervisor@example.com"), [])

    def test_upgrade_and_restart_keep_only_existing_records(self):
        student = services.register_student("Alex", "alex@example.test", 3, "TestStudent1")
        offer = services.save_offer("Design", "Test Company", 5, capacity=2)
        self.assertTrue(services.submit_application(student, offer))
        self.assertTrue(services.decide_application(student, offer, "Accepted"))
        supervisor = "supervisor@example.com"
        self.assertTrue(placements.assign_supervisor(student, offer, supervisor))
        self.assertTrue(placements.save_evaluation(supervisor, student, offer, "Completed", 94))
        with closing(database.connect_db()) as db, db:
            db.execute("PRAGMA user_version = 3")
        database.prepare_database()
        database.prepare_database()
        self.assertEqual(accounts.get_login_role(student, "TestStudent1"), "student")
        self.assertEqual(catalog.list_companies(), ["Test Company"])
        self.assertEqual(len(catalog.list_offers()), 1)
        self.assertEqual(len(placements.all_applications()), 1)
        self.assertEqual(len(placements.assigned_students(supervisor)), 1)
        self.assertEqual(placements.student_applications(student), [
            ("Design", "Test Company", "Accepted", "Completed", 94)
        ])

    def test_registration_validation_credentials_and_existing_roles(self):
        for name, email, gpa, password in [
            (" ", "new@example.test", 3, "Password12"),
            ("New", "incomplete@", 3, "Password12"),
            ("New", "new@@example.test", 3, "Password12"),
            ("New", "new user@example.test", 3, "Password12"),
            ("New", "new@example", 3, "Password12"),
            ("New", "@example.test", 3, "Password12"),
            ("New", "new@example.test", "", "Password12"),
            ("New", "new@example.test", 3, "short"),
            ("New", " ADMIN@EXAMPLE.COM ", 3, "Password12"),
        ]:
            with self.subTest(email=email, gpa=gpa), self.assertRaises(services.ValidationError):
                services.register_student(name, email, gpa, password)
        email = services.register_student(" Alex ", " ALEX@example.test ", 0, "Password12")
        self.assertEqual(accounts.get_login_role(email, "Password12"), "student")
        self.assertIsNone(accounts.get_login_role(email, "wrong"))
        with self.assertRaises(services.ValidationError):
            services.register_student("Changed", email.upper(), 4, "NewPassword")
        with closing(database.connect_db()) as db:
            name, gpa, stored = db.execute("SELECT full_name, gpa, password_hash FROM users WHERE email=?",
                                           (email,)).fetchone()
            self.assertEqual((name, gpa), ("Alex", 0))
            self.assertTrue(stored.startswith("pbkdf2_sha256$600000$"))
        self.assertEqual(accounts.get_login_role("admin@example.com", "AdminDemo1"), "admin")

    def test_login_uses_stored_hash_and_role(self):
        self.assertEqual(accounts.get_login_role(" STUDENT@EXAMPLE.COM ", "StudentDemo1"), "student")
        self.assertIsNone(accounts.get_login_role("student@example.com", "studentdemo1"))
        self.assertIsNone(accounts.get_login_role("missing@example.com", "StudentDemo1"))
        with closing(database.connect_db()) as db, db:
            salts = set()
            for row in db.execute("SELECT password_hash FROM users WHERE password_hash IS NOT NULL"):
                stored = row[0]
                self.assertTrue(stored.startswith("pbkdf2_sha256$600000$"))
                salts.add(stored.split("$")[2])
            self.assertEqual(len(salts), 3)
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
                    ('old-student@example.test', 8, 'Accepted', 'old-supervisor@example.test', 'Completed', 91.5),
                    ('waiting@example.test', 8, 'Pending', NULL, 'Not started', NULL);
            """)
            before = db.execute("SELECT rowid, * FROM applications ORDER BY rowid").fetchall()
        database.prepare_database()
        database.prepare_database()
        with closing(database.connect_db()) as db, db:
            converted = list(before)
            rowid, email, offer, _, supervisor, _, grade = before[0]
            converted[0] = (rowid, email, offer, "Accepted", supervisor, "Completed", grade)
            self.assertEqual(db.execute("SELECT rowid, * FROM applications ORDER BY rowid").fetchall(), converted)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            links = set()
            for row in db.execute("PRAGMA foreign_key_list(applications)"):
                table = row[2]
                column = row[3]
                links.add((column, table))
            self.assertEqual(links, {("student_email", "users"), ("supervisor_email", "users"),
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
                INSERT INTO applications VALUES ('student@example.com', 1, 'Rejected');
            """)
        database.prepare_database()
        self.assertEqual(placements.student_applications("student@example.com"),
                         [("Python", "Example", "Rejected", "Not started", None)])
