import csv
from contextlib import closing
from tkinter import ttk
from unittest.mock import patch

from data import catalog, database, placements
from main import PlacementApp
from tests.fixtures import (
    DatabaseTestCase, TEST_PASSWORDS, click, find_row, open_tab, status_counts, widgets,
)


class AdminReportTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        database.prepare_database()

    def test_reports_before_any_applications(self):
        counts, offers = placements.admin_reports()
        self.assertEqual(counts, {"Pending": 0, "Accepted": 0, "Rejected": 0})
        self.assertEqual(offers, [])
        catalog.save_offer("Web", "Test Company", 4)
        counts, offers = placements.admin_reports()
        self.assertEqual(offers[0][3:], (None, 0, None))

    def test_empty_reports_and_csv_on_first_login(self):
        app = PlacementApp(self.make_window())
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "Sign In")
        requests, = widgets(open_tab(app, "Student Applications"), ttk.Treeview)
        self.assertFalse(requests.get_children())
        reports = open_tab(app, "Reports and Statistics")
        statuses, seats = widgets(reports, ttk.Treeview)
        self.assertEqual(status_counts(statuses), {"Pending": 0, "Accepted": 0, "Rejected": 0})
        self.assertFalse(seats.get_children())
        path = database.DATABASE.with_name("empty.csv")
        with patch("pages.reports.filedialog.asksaveasfilename", return_value=str(path)):
            click(app, "Export Seat Report to CSV")
        with path.open(encoding="utf-8-sig", newline="") as saved:
            self.assertEqual(list(csv.reader(saved)), [
                ["Remaining", "Accepted", "Total Seats", "Company", "Internship", "Internship ID"]
            ])

    def test_both_reports_in_the_admin_dashboard(self):
        student = "student@example.com"
        second = "second@example.com"
        third = "third@example.com"
        limited = catalog.save_offer("Web", "Test Company", 4, capacity=2)
        unlimited = catalog.save_offer("SQL", "Test Company", 4)
        closed = catalog.save_offer("Design", "Test Company", 4, capacity=0)
        with closing(database.connect_db()) as db, db:
            db.executemany("INSERT INTO users (email, role) VALUES (?, 'student')", [(second,), (third,)])
            db.execute("UPDATE internships SET is_open = 0 WHERE id = ?", (closed,))
            db.executemany("INSERT INTO applications (student_email, internship_id, status) VALUES (?, ?, ?)",
                           [(student, limited, "Pending"), (second, limited, "Accepted"),
                            (third, limited, "Rejected"), (third, unlimited, "Accepted")])
        # Offers can share a title and a company while having separate seats.
        unused = catalog.save_offer("Web", "Test Company", 4, capacity=5)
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
        self.assertEqual(seat_counts(limited), ("2", "1", "1"))
        self.assertEqual(seat_counts(unlimited), ("Not specified", "1", "Not specified"))
        self.assertEqual(seat_counts(closed), ("0", "0", "0"))
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))

        # Cancelling or failing to export must keep the previous report intact.
        title = 'Internship, "Web"'
        catalog.save_offer(title, "Test Company", 4, capacity=5, offer_id=unused)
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
            self.assertEqual(rows[str(unlimited)]["Remaining"], "Not specified")
            self.assertEqual(rows[str(closed)]["Total Seats"], "0")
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
        self.assertEqual(seat_counts(limited), ("2", "2", "0"))

        self.assertTrue(placements.submit_application(student, unused))
        click(app, "Refresh Reports")
        self.assertEqual(status_counts(statuses), {"Pending": 1, "Accepted": 3, "Rejected": 1})
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))
