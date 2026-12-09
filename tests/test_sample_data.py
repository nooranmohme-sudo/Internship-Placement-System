import csv
import tempfile
import tkinter as tk
import unittest
from contextlib import closing
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import accounts, database, placements
from main import PlacementApp
from tests.test_course_workflow import TEST_PASSWORDS, click, widgets


class SampleDataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "demo.db")
        location.start()
        self.addCleanup(location.stop)

    def test_accounts_grades_and_repeat_start(self):
        for role, password in TEST_PASSWORDS.items():
            self.assertEqual(accounts.get_login_role(role + "@example.com", password), role)
        with closing(database.connect_db()) as db, db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT gpa) FROM users WHERE role='student'").fetchone(), (5,))
            self.assertEqual(db.execute("SELECT COUNT(grade) FROM applications").fetchone(), (2,))
            db.execute("UPDATE applications SET grade=94 WHERE student_email='student@example.com'")
        database.prepare_database()
        student_row, = placements.student_applications("student@example.com")
        self.assertEqual(student_row[2:], ("مقبول", "مكتمل", 94))
        self.assertEqual(len(placements.assigned_students("supervisor@example.com")), 3)
        self.assertEqual(len(placements.all_applications()), 7)

    def test_first_admin_login_search_and_reports(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(root.destroy)
        root.attributes("-alpha", 0)
        app = PlacementApp(root)
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "دخول")
        root.update()
        notebook, = widgets(app.page, ttk.Notebook)
        tabs = {notebook.tab(key, "text"): notebook.nametowidget(key) for key in notebook.tabs()}
        requests = tabs["طلبات الطلاب"]
        table, = widgets(requests, ttk.Treeview)
        search, = [entry for entry in widgets(requests, ttk.Entry) if not isinstance(entry, ttk.Combobox)]
        status = next(box for box in widgets(requests, ttk.Combobox) if "مقبول" in box.cget("values"))
        search.insert(0, "أحمد")
        self.assertEqual(len(table.get_children()), 3)
        status.set("قيد المراجعة")
        status.event_generate("<<ComboboxSelected>>")
        root.update()
        match, = table.get_children()
        self.assertEqual(table.set(match, "email"), "salma@example.com")
        search.delete(0, "end")
        search.insert(0, "OMAR@")
        match, = table.get_children()
        self.assertEqual(table.set(match, "name"), "عمر حسن")
        reports = tabs["التقارير والإحصائيات"]
        notebook.select(reports)
        root.update()
        statuses, seats = widgets(reports, ttk.Treeview)
        self.assertEqual({statuses.set(i, "status"): int(statuses.set(i, "count")) for i in statuses.get_children()},
                         {"مقبول": 3, "مرفوض": 2, "قيد المراجعة": 2})
        self.assertEqual([tuple(int(seats.set(i, c)) for c in ("capacity", "accepted", "remaining"))
                          for i in seats.get_children()], [(4, 1, 3), (3, 0, 3), (2, 2, 0)])

        path = database.DATABASE.with_name("تقرير المقاعد.csv")
        with patch("pages.reports.filedialog.asksaveasfilename", return_value=str(path)):
            click(app, "حفظ تقرير المقاعد CSV")
        with path.open(encoding="utf-8-sig", newline="") as saved:
            rows = list(csv.reader(saved))
        self.assertEqual(rows[0], ["المتبقي", "المقبولون", "إجمالي المقاعد", "الشركة", "التدريب", "رقم الفرصة"])
        self.assertEqual(rows[1:], [[seats.set(i, c) for c in seats["columns"]] for i in seats.get_children()])
