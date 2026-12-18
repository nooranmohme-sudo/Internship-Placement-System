import csv
from contextlib import closing
from tkinter import ttk
from unittest.mock import patch

from data import catalog, database, placements
from main import PlacementApp
from tests.fixtures import (
    DatabaseTestCase, TEST_PASSWORDS, click, find_row, open_tab, prepare_without_samples, status_counts, widgets,
)


class AdminReportTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        prepare_without_samples()

    def test_reports_before_any_applications(self):
        counts, offers = placements.admin_reports()
        self.assertEqual(counts, {"Pending": 0, "Accepted": 0, "Rejected": 0})
        self.assertEqual(len(offers), 3)
        for row in offers:
            self.assertEqual(row[3:], (None, 0, None))

    def test_both_reports_in_the_admin_dashboard(self):
        student = "student@example.com"
        second = "second@example.com"
        third = "third@example.com"
        with closing(database.connect_db()) as db, db:
            db.executemany("INSERT INTO users (email, role) VALUES (?, 'student')", [(second,), (third,)])
            db.execute("UPDATE internships SET capacity = 2 WHERE id = 1")
            db.execute("UPDATE internships SET capacity = 0, is_open = 0 WHERE id = 3")
            db.executemany("INSERT INTO applications (student_email, internship_id, status) VALUES (?, ?, ?)",
                           [(student, 1, "Pending"), (second, 1, "Accepted"),
                            (third, 1, "Rejected"), (second, 2, "Accepted")])
        # Offers can share a title and a company while having separate seats.
        unused = catalog.save_offer("Data Analytics", "Horizon Analytics", 4, capacity=5)
        window = self.make_window()
        app = PlacementApp(window)
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "Sign In")
        reports = open_tab(app, "Reports and Statistics")
        statuses, seats = widgets(reports, ttk.Treeview)

        def seat_counts(offer_id):
            row = str(offer_id)
            return seats.set(row, "capacity"), seats.set(row, "accepted"), seats.set(row, "remaining")

        self.assertEqual(status_counts(statuses), {"Pending": 1, "Accepted": 2, "Rejected": 1})
        self.assertEqual(len(seats.get_children()), 4)
        self.assertEqual(seat_counts(1), ("2", "1", "1"))
        self.assertEqual(seat_counts(2), ("Not specified", "1", "Not specified"))
        self.assertEqual(seat_counts(3), ("0", "0", "0"))
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))

        # Cancelling or failing to export must keep the previous report intact.
        title = 'Internship, "Sample"'
        catalog.save_offer(title, "Horizon Analytics", 4, capacity=5, offer_id=unused)
        click(app, "Refresh Reports")
        path = database.DATABASE.with_name("seats.csv")
        with patch("pages.reports.filedialog.asksaveasfilename", return_value=""):
            click(app, "Export Seat Report to CSV")
        self.assertFalse(path.exists())
        with patch("pages.reports.filedialog.asksaveasfilename", return_value=str(path)):
            click(app, "Export Seat Report to CSV")
            with path.open(encoding="utf-8-sig", newline="") as saved:
                rows = {}
                for row in csv.DictReader(saved):
                    rows[row["Internship ID"]] = row
            self.assertEqual(rows[str(unused)]["Internship"], title)
            self.assertEqual(rows["2"]["Remaining"], "Not specified")
            self.assertEqual(rows["3"]["Total Seats"], "0")
            original = path.read_bytes()
            with patch("pages.reports.Path.replace", side_effect=PermissionError):
                click(app, "Export Seat Report to CSV")
            self.assertEqual(path.read_bytes(), original)
            self.assertIn("Could not save the report", reports.message.cget("text"))

        # Accepting one request should reduce the available seats by one.
        applications = open_tab(app, "Student Applications")
        requests, = widgets(applications, ttk.Treeview)
        pending = find_row(requests, "status", "Pending")
        requests.selection_set(pending)
        click(app, "Accept Application")
        open_tab(app, "Reports and Statistics")
        self.assertEqual(status_counts(statuses), {"Pending": 0, "Accepted": 3, "Rejected": 1})
        self.assertEqual(seat_counts(1), ("2", "2", "0"))

        self.assertTrue(placements.submit_application(student, unused))
        click(app, "Refresh Reports")
        self.assertEqual(status_counts(statuses), {"Pending": 1, "Accepted": 3, "Rejected": 1})
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))
