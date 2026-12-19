from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from business_logic import services
from data import catalog, database, placements
from tests.fixtures import DatabaseTestCase


class CatalogTests(DatabaseTestCase):
    def get_offer(self, offer_id):
        for offer in catalog.list_offers():
            if offer["id"] == offer_id:
                return offer
        self.fail(f"Internship {offer_id} was not found")

    def accept_together(self, requests, expected_error):
        # Each request contains a student email and an internship ID.
        def accept(request):
            email, offer_id = request
            try:
                saved = services.decide_application(email, offer_id, "Accepted")
                self.assertTrue(saved)
                return True
            except services.ValidationError as error:
                self.assertIn(expected_error, str(error))
                return False

        # Simulate two admins clicking Accept at the same time.
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(accept, requests))
        self.assertCountEqual(results, [True, False])
        accepted = requests[results.index(True)]
        pending = requests[results.index(False)]
        return accepted, pending

    def test_upgrade_published_users_database(self):
        with closing(database.connect_db()) as db, db:
            # Version 1 had no GPA or full name, and stored each company as text.
            db.execute("PRAGMA user_version = 1")
            db.execute("""CREATE TABLE users (
                email TEXT PRIMARY KEY COLLATE NOCASE, role TEXT NOT NULL, password_hash TEXT
            )""")
            db.executemany("INSERT INTO users VALUES (?, ?, ?)", database.DEMO_ACCOUNTS)
            db.execute("""CREATE TABLE internships (
                id INTEGER PRIMARY KEY, title TEXT, company TEXT, weeks INTEGER, is_open INTEGER
            )""")
            db.execute("""CREATE TABLE applications (
                student_email TEXT REFERENCES users(email), internship_id INTEGER REFERENCES internships(id),
                status TEXT, supervisor_email TEXT REFERENCES users(email), training_status TEXT, grade REAL,
                PRIMARY KEY (student_email, internship_id)
            )""")
            db.executemany("INSERT INTO internships VALUES (?, ?, ?, ?, ?)",
                           [(11, "First", "Demo", 7, 0), (12, "Second", "Demo", 2, 1)])
            db.execute("""INSERT INTO applications VALUES
                ('student@example.com', 11, 'Accepted', 'supervisor@example.com', 'Completed', 0)""")
            users = db.execute("SELECT email, role, password_hash FROM users ORDER BY email").fetchall()
            offers = db.execute("SELECT * FROM internships ORDER BY id").fetchall()
            applications = db.execute("SELECT rowid, * FROM applications").fetchall()
        database.prepare_database()
        database.prepare_database()
        with closing(database.connect_db()) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (4,))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            current_users = db.execute("SELECT email, role, password_hash FROM users").fetchall()
            self.assertCountEqual(current_users, users)
            current_offers = db.execute("SELECT id, title, company, weeks, is_open FROM internship_catalog").fetchall()
            self.assertCountEqual(current_offers, offers)
            self.assertEqual(db.execute("SELECT rowid, * FROM applications").fetchall(), applications)
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT company_id) FROM internships WHERE id IN (11, 12)").fetchone(), (1,))
        self.assertEqual(catalog.student_profiles("student@example.com"), [("student@example.com", None, None)])

    def test_eligibility_capacity_and_validation(self):
        database.prepare_database()
        email = "student@example.com"
        other = "second@example.test"
        with closing(database.connect_db()) as db, db:
            db.execute("""INSERT INTO users (email, role, password_hash, full_name, gpa)
                          SELECT ?, role, password_hash, 'Second', 3 FROM users WHERE email = ?""", (other, email))
        offer = catalog.save_offer("Test", "Demo", 4, "3", "1", "2027-06-01")
        with self.assertRaises(ValueError):
            catalog.add_company(" demo ")
        with self.assertRaises(services.ValidationError):
            catalog.save_offer("Invalid", "Other", -1)
        with self.assertRaises(services.ValidationError):
            catalog.save_offer("Invalid", "Other", 1, capacity="0.5")
        with self.assertRaises(services.ValidationError):
            catalog.save_offer("Invalid", "Other", 1, min_gpa="5")
        with self.assertRaises(services.ValidationError):
            catalog.save_offer("Invalid", "Other", 1, start_date="2027-02-30")

        # A missing GPA or one below 3 prevents the application.
        with self.assertRaises(services.ValidationError):
            placements.submit_application(email, offer)
        catalog.save_student_profile(email, "Student", 0)
        self.assertEqual(catalog.student_profiles(email)[0][2], 0)
        with self.assertRaises(services.ValidationError):
            placements.submit_application(email, offer)
        with self.assertRaises(services.ValidationError):
            catalog.save_student_profile(email, "Student", 4.1)

        # Two students can apply, but only one can take the last seat.
        catalog.save_student_profile(email, "Student", 3)
        self.assertTrue(placements.submit_application(email, offer))
        self.assertFalse(placements.submit_application(email, offer))
        self.assertTrue(placements.submit_application(other, offer))
        self.assertTrue(placements.decide_application(email, offer, "Accepted"))
        with self.assertRaises(services.ValidationError):
            placements.decide_application(other, offer, "Accepted")
        self.assertEqual(placements.student_applications(other)[0][2], "Pending")
        with self.assertRaises(services.ValidationError):
            catalog.save_offer("Test", "Demo", 4, capacity=0, offer_id=offer)
        row = self.get_offer(offer)
        self.assertEqual((row["capacity"], row["available_seats"]), (1, 0))

    def test_two_admins_accepting_the_last_seat(self):
        database.prepare_database()
        first = services.register_student("First", "first@example.test", 3, "TestStudent1")
        second = services.register_student("Second", "second@example.test", 3, "TestStudent2")
        offer = services.save_offer("Python", "Demo", 4, capacity=1)
        requests = [(first, offer), (second, offer)]
        for email, offer_id in requests:
            self.assertTrue(services.submit_application(email, offer_id))
        accepted, pending = self.accept_together(requests, "no remaining seats")
        accepted_email, offer_id = accepted
        matches = placements.all_applications(accepted_email, "Accepted")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], offer_id)
        pending_email, offer_id = pending
        self.assertTrue(services.decide_application(pending_email, offer_id, "Rejected"))
        with self.assertRaises(services.ValidationError):
            services.submit_application("student@example.com", offer)
        self.assertEqual(self.get_offer(offer)["available_seats"], 0)

    def test_only_one_acceptance_across_concurrent_offers(self):
        database.prepare_database()
        email = "student@example.com"
        python = services.save_offer("Python", "Demo", 4, capacity=2)
        sql = services.save_offer("SQL", "Demo", 4, capacity=2)
        self.assertTrue(services.submit_application(email, python))
        self.assertTrue(services.submit_application(email, sql))

        requests = [(email, python), (email, sql)]
        accepted, pending = self.accept_together(requests, "The student already has an accepted internship")
        accepted_id = accepted[1]
        pending_id = pending[1]
        counts, seats = placements.admin_reports()
        self.assertEqual(counts, {"Pending": 1, "Accepted": 1, "Rejected": 0})
        remaining = {}
        for offer_id, title, company, capacity, count, available in seats:
            remaining[offer_id] = available
        self.assertEqual(remaining[accepted_id], 1)
        self.assertEqual(remaining[pending_id], 2)
        self.assertTrue(services.decide_application(email, pending_id, "Rejected"))
        other = services.save_offer("Web", "Demo", 4, capacity=1)
        self.assertTrue(services.submit_application(email, other))
