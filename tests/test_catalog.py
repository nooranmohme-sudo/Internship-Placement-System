import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from business_logic import services
from data import catalog, database, placements
from tests.fixtures import prepare_without_samples


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "training.db")
        location.start()
        self.addCleanup(location.stop)

    def test_upgrade_published_users_database(self):
        with closing(database.connect_db()) as db, db:
            database.prepare_users_and_applications(db)
            db.execute("PRAGMA user_version = 1")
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
            self.assertTrue(set(users).issubset(current_users))
            current_offers = db.execute("SELECT id, title, company, weeks, is_open FROM internship_catalog").fetchall()
            self.assertTrue(set(offers).issubset(current_offers))
            self.assertEqual(db.execute("SELECT rowid, * FROM applications").fetchall(), applications)
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT company_id) FROM internships WHERE id IN (11, 12)").fetchone(), (1,))
        self.assertEqual(catalog.student_profiles("student@example.com"), [("student@example.com", "Nour Ahmed", 3.6)])

    def test_eligibility_capacity_and_validation(self):
        prepare_without_samples()
        email = "student@example.com"
        other = "second@example.test"
        with closing(database.connect_db()) as db, db:
            db.execute("""INSERT INTO users (email, role, password_hash, full_name, gpa)
                          SELECT ?, role, password_hash, 'Second', 3 FROM users WHERE email = ?""", (other, email))
        offer = catalog.save_offer("Test", "Demo", 4, "3", "1", "2027-06-01")
        with self.assertRaises(ValueError):
            catalog.add_company(" demo ")
        for fields in ({"weeks": "-1"}, {"capacity": "0.5"}, {"min_gpa": "5"}, {"start_date": "2027-02-30"}):
            values = dict(title="Invalid", company="Other", weeks=1)
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                catalog.save_offer(**{**values, **fields})
        with self.assertRaises(services.ValidationError):
            placements.submit_application(email, offer)
        catalog.save_student_profile(email, "Student", 0)
        self.assertEqual(catalog.student_profiles(email)[0][2], 0)
        with self.assertRaises(services.ValidationError):
            placements.submit_application(email, offer)
        with self.assertRaises(services.ValidationError):
            catalog.save_student_profile(email, "Student", 4.1)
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
        row = next(row for row in catalog.list_offers() if row["id"] == offer)
        self.assertEqual((row["capacity"], row["available_seats"]), (1, 0))

    def test_two_admins_accepting_the_last_seat(self):
        database.prepare_database()
        # The sample Python offer has two pending applicants and no accepted ones.
        services.save_offer("Python", "Demo", 4, capacity=1, offer_id=2)
        students = ["salma@example.com", "omar@example.com"]

        def accept(email):
            try:
                return services.decide_application(email, 2, "Accepted")
            except services.ValidationError:
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(accept, students))
        self.assertCountEqual(outcomes, [True, False])
        pending = students[outcomes.index(False)]
        self.assertTrue(services.decide_application(pending, 2, "Rejected"))
        with self.assertRaises(services.ValidationError):
            services.submit_application("student@example.com", 2)
        offer = next(row for row in catalog.list_offers() if row["id"] == 2)
        self.assertEqual(offer["available_seats"], 0)

    def test_only_one_acceptance_across_concurrent_offers(self):
        prepare_without_samples()
        email = "student@example.com"
        offers = [services.save_offer(title, "Demo", 4, capacity=2) for title in ("Python", "SQL")]
        for offer in offers:
            self.assertTrue(services.submit_application(email, offer))

        def accept(offer):
            try:
                return services.decide_application(email, offer, "Accepted")
            except services.ValidationError as error:
                self.assertIn("The student already has an accepted internship", str(error))
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(accept, offers))
        self.assertCountEqual(results, [True, False])
        counts, seats = placements.admin_reports()
        self.assertEqual(counts, {"Pending": 1, "Accepted": 1, "Rejected": 0})
        remaining = {row[0]: row[-1] for row in seats}
        self.assertEqual(remaining[offers[results.index(True)]], 1)
        pending = offers[results.index(False)]
        self.assertEqual(remaining[pending], 2)
        self.assertTrue(services.decide_application(email, pending, "Rejected"))
        self.assertTrue(services.submit_application(email, 1))
