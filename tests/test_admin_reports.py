import csv
import tempfile
import tkinter as tk
import unittest
from contextlib import closing
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import catalog, database, placements
from main import PlacementApp
from tests.fixtures import prepare_without_samples
from tests.test_course_workflow import TEST_PASSWORDS, click, widgets


class AdminReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "training.db")
        location.start()
        self.addCleanup(location.stop)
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
        try:
            window = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.addCleanup(window.destroy)
        window.attributes("-alpha", 0)
        app = PlacementApp(window)
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "Sign In")
        notebook, = widgets(app.page, ttk.Notebook)
        tabs = {notebook.tab(key, "text"): key for key in notebook.tabs()}
        reports_tab = tabs["Reports and Statistics"]
        notebook.select(reports_tab)
        window.update()
        statuses, seats = widgets(notebook.nametowidget(reports_tab), ttk.Treeview)

        def counts():
            return {statuses.set(i, "status"): int(statuses.set(i, "count")) for i in statuses.get_children()}

        def seat_counts(offer_id):
            return tuple(seats.set(str(offer_id), column) for column in ("capacity", "accepted", "remaining"))

        self.assertEqual(counts(), {"Pending": 1, "Accepted": 2, "Rejected": 1})
        self.assertEqual(len(seats.get_children()), 4)
        self.assertEqual(seat_counts(1), ("2", "1", "1"))
        self.assertEqual(seat_counts(2), ("Not specified", "1", "Not specified"))
        self.assertEqual(seat_counts(3), ("0", "0", "0"))
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))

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
                rows = {row["Internship ID"]: row for row in csv.DictReader(saved)}
            self.assertEqual(rows[str(unused)]["Internship"], title)
            self.assertEqual(rows["2"]["Remaining"], "Not specified")
            self.assertEqual(rows["3"]["Total Seats"], "0")
            original = path.read_bytes()
            with patch("pages.reports.Path.replace", side_effect=PermissionError):
                click(app, "Export Seat Report to CSV")
            self.assertEqual(path.read_bytes(), original)
            self.assertIn("Could not save the report", notebook.nametowidget(reports_tab).message.cget("text"))

        notebook.select(tabs["Student Applications"])
        window.update()
        requests, = widgets(notebook.nametowidget(tabs["Student Applications"]), ttk.Treeview)
        pending = next(i for i in requests.get_children() if requests.set(i, "status") == "Pending")
        requests.selection_set(pending)
        click(app, "Accept Application")
        notebook.select(reports_tab)
        window.update()
        self.assertEqual(counts(), {"Pending": 0, "Accepted": 3, "Rejected": 1})
        self.assertEqual(seat_counts(1), ("2", "2", "0"))

        self.assertTrue(placements.submit_application(student, unused))
        click(app, "Refresh Reports")
        self.assertEqual(counts(), {"Pending": 1, "Accepted": 3, "Rejected": 1})
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))
