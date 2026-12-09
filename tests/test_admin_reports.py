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
        self.assertEqual(counts, {"قيد المراجعة": 0, "مقبول": 0, "مرفوض": 0})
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
                           [(student, 1, "قيد المراجعة"), (second, 1, "مقبول"),
                            (third, 1, "مرفوض"), (second, 2, "مقبول")])
        # Offers can share a title and a company while having separate seats.
        unused = catalog.save_offer("تحليل البيانات", "شركة أفق", 4, capacity=5)
        try:
            window = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.addCleanup(window.destroy)
        window.attributes("-alpha", 0)
        app = PlacementApp(window)
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "دخول")
        notebook, = widgets(app.page, ttk.Notebook)
        tabs = {notebook.tab(key, "text"): key for key in notebook.tabs()}
        reports_tab = tabs["التقارير والإحصائيات"]
        notebook.select(reports_tab)
        window.update()
        statuses, seats = widgets(notebook.nametowidget(reports_tab), ttk.Treeview)

        def counts():
            return {statuses.set(i, "status"): int(statuses.set(i, "count")) for i in statuses.get_children()}

        def seat_counts(offer_id):
            return tuple(seats.set(str(offer_id), column) for column in ("capacity", "accepted", "remaining"))

        self.assertEqual(counts(), {"قيد المراجعة": 1, "مقبول": 2, "مرفوض": 1})
        self.assertEqual(len(seats.get_children()), 4)
        self.assertEqual(seat_counts(1), ("2", "1", "1"))
        self.assertEqual(seat_counts(2), ("غير محدد", "1", "غير محدد"))
        self.assertEqual(seat_counts(3), ("0", "0", "0"))
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))

        notebook.select(tabs["طلبات الطلاب"])
        window.update()
        requests, = widgets(notebook.nametowidget(tabs["طلبات الطلاب"]), ttk.Treeview)
        pending = next(i for i in requests.get_children() if requests.set(i, "status") == "قيد المراجعة")
        requests.selection_set(pending)
        click(app, "قبول الطلب")
        notebook.select(reports_tab)
        window.update()
        self.assertEqual(counts(), {"قيد المراجعة": 0, "مقبول": 3, "مرفوض": 1})
        self.assertEqual(seat_counts(1), ("2", "2", "0"))

        self.assertTrue(placements.submit_application(student, unused))
        click(app, "تحديث التقارير")
        self.assertEqual(counts(), {"قيد المراجعة": 1, "مقبول": 3, "مرفوض": 1})
        self.assertEqual(seat_counts(unused), ("5", "0", "5"))
