import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import database, placements
from main import PlacementApp


TEST_PASSWORDS = {"student": "StudentDemo1", "supervisor": "SupervisorDemo1", "admin": "AdminDemo1"}


def widgets(parent, kind):
    found = []
    for child in parent.winfo_children():
        if isinstance(child, kind):
            found.append(child)
        found.extend(widgets(child, kind))
    return found


def click(app, text):
    for button in widgets(app.page, (tk.Button, ttk.Button)):
        if button.cget("text") == text:
            button.invoke()
            return
    raise AssertionError(f"Button not found: {text}")


class CourseWorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "training.db")
        location.start()
        self.addCleanup(location.stop)
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.callback_errors = []
        self.root.report_callback_exception = self.record_error

    def record_error(self, kind, value, traceback):
        self.callback_errors.append(value)

    def login(self, role):
        window = tk.Toplevel(self.root)
        window.withdraw()
        app = PlacementApp(window)
        email = role + "@example.com"
        app.email.insert(0, email)
        app.password.insert(0, TEST_PASSWORDS[role])
        click(app, "دخول")
        titles = {"student": "صفحة الطالب", "supervisor": "صفحة المشرف", "admin": "صفحة المسؤول"}
        self.assertEqual(window.title(), titles[role] + " | نظام التدريب")
        return app

    def select(self, table, row):
        table.selection_set(row)
        self.root.update()

    def test_application_to_visible_evaluation(self):
        admin = self.login("admin")
        values = {"اسم التدريب": "Python", "اسم الشركة": "Demo", "المدة بالأسابيع": "6"}
        for label in widgets(admin.page, ttk.Label):
            if label.cget("text") in values:
                column = label.grid_info()["column"]
                entry, = label.master.grid_slaves(row=1, column=column)
                entry.insert(0, values[label.cget("text")])
        click(admin, "إضافة الفرصة")

        student = self.login("student")
        offers, applications = widgets(student.page, ttk.Treeview)
        offer = next(i for i in offers.get_children() if offers.set(i, "title") == "Python")
        self.select(offers, offer)
        click(student, "قدّم على الفرصة المحددة")
        application, = applications.get_children()
        self.assertEqual(applications.set(application, "status"), "قيد المراجعة")
        self.assertNotIn(offer, offers.get_children())

        click(admin, "تحديث الطلبات")
        requests, = widgets(admin.page, ttk.Treeview)
        request, = requests.get_children()
        self.select(requests, request)
        click(admin, "قبول الطلب")
        click(admin, "تعيين المشرف")
        supervisor = self.login("supervisor")
        roster, = widgets(supervisor.page, ttk.Treeview)
        self.assertEqual(len(roster.get_children()), 1, "Assignment should follow acceptance")
        self.select(roster, roster.get_children()[0])
        state, = widgets(supervisor.page, ttk.Combobox)
        state.set("مكتمل")
        grade, = [entry for entry in widgets(supervisor.page, ttk.Entry) if entry is not state]
        grade.insert(0, "92.5")
        click(supervisor, "حفظ التقييم")

        # Leave the student window open and wait for its regular refresh.
        elapsed = tk.BooleanVar(master=self.root)
        self.root.after(3200, lambda: elapsed.set(True))
        self.root.wait_variable(elapsed)
        row, = applications.get_children()
        self.assertEqual(applications.set(row, "status"), "مقبول")
        self.assertEqual(applications.set(row, "training"), "مكتمل")
        self.assertEqual(applications.set(row, "grade"), "92.5")
        click(student, "تسجيل الخروج")
        self.assertEqual(student.email.get(), "")
        self.assertEqual(self.callback_errors, [])

    def test_stale_status_edit_keeps_new_grade(self):
        placements.prepare_database()
        student = "student@example.com"
        supervisor = "supervisor@example.com"
        offer = placements.available_internships(student)[0][0]
        placements.submit_application(student, offer)
        placements.decide_application(student, offer, "مقبول")
        placements.assign_supervisor(student, offer, supervisor)
        first = self.login("supervisor")
        second = self.login("supervisor")
        for app in (first, second):
            table, = widgets(app.page, ttk.Treeview)
            self.select(table, table.get_children()[0])

        grade, = [e for e in widgets(first.page, ttk.Entry) if not isinstance(e, ttk.Combobox)]
        grade.insert(0, "0")
        click(first, "حفظ التقييم")
        state, = widgets(second.page, ttk.Combobox)
        state.set("قيد التدريب")
        click(second, "حفظ التقييم")
        row, = placements.student_applications(student)
        self.assertEqual(row[4], 0.0, "A stale form must not erase a saved grade")
        self.assertEqual(row[3], "لم يبدأ")
        # After reloading, the same supervisor can change the status and keep the zero.
        table, = widgets(second.page, ttk.Treeview)
        self.select(table, table.get_children()[0])
        state.set("قيد التدريب")
        click(second, "حفظ التقييم")
        row, = placements.student_applications(student)
        self.assertEqual(row[3:], ("قيد التدريب", 0.0))
        self.assertEqual(self.callback_errors, [])
