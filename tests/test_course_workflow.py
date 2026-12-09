import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import database, placements
from main import PlacementApp
from tests.fixtures import prepare_without_samples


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
        prepare_without_samples()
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

    def select_tab(self, app, title):
        notebook, = widgets(app.page, ttk.Notebook)
        tab = next(key for key in notebook.tabs() if notebook.tab(key, "text") == title)
        notebook.select(tab)
        self.root.update()
        return notebook.nametowidget(tab)

    def test_application_to_visible_evaluation(self):
        admin = self.login("admin")
        companies = self.select_tab(admin, "الشركات")
        company_name, = widgets(companies, ttk.Entry)
        company_name.insert(0, "Demo")
        click(admin, "إضافة شركة")
        company_table, = widgets(companies, ttk.Treeview)
        self.assertIn("Demo", [company_table.set(i, "name") for i in company_table.get_children()])

        profiles = self.select_tab(admin, "بيانات الطلاب")
        directory, = widgets(profiles, ttk.Treeview)
        self.select(directory, "student@example.com")
        name, gpa = widgets(profiles, ttk.Entry)
        name.insert(0, "نور")
        gpa.insert(0, "3.25")
        click(admin, "حفظ بيانات الطالب")

        offer_tab = self.select_tab(admin, "فرص التدريب")
        companies_input, = widgets(offer_tab, ttk.Combobox)
        self.assertIn("Demo", companies_input.cget("values"))
        values = {"اسم التدريب": "Python", "اسم الشركة": "Demo", "المدة بالأسابيع": "6",
                  "إجمالي المقاعد": "1", "أقل معدل من 4": "3.25", "تاريخ البداية YYYY-MM-DD": "2027-02-01",
                  "وصف التدريب": "Python basics"}
        for label in widgets(offer_tab, ttk.Label):
            if label.cget("text") in values:
                position = label.grid_info()
                entry, = label.master.grid_slaves(row=position["row"] + 1, column=position["column"])
                entry.insert(0, values[label.cget("text")])
        click(admin, "إضافة الفرصة")
        offer_table, = widgets(offer_tab, ttk.Treeview)
        saved_offer = next(i for i in offer_table.get_children() if offer_table.set(i, "title") == "Python")
        self.select(offer_table, saved_offer)
        title_label = next(label for label in widgets(offer_tab, ttk.Label) if label.cget("text") == "اسم التدريب")
        title, = title_label.master.grid_slaves(row=1, column=title_label.grid_info()["column"])
        title.insert(tk.END, " 101")
        click(admin, "حفظ تعديل الفرصة")

        student = self.login("student")
        self.assertTrue(any("نور" in label.cget("text") and "3.25" in label.cget("text")
                            for label in widgets(student.page, tk.Label)))
        offers, applications = widgets(student.page, ttk.Treeview)
        offer = next(i for i in offers.get_children() if offers.set(i, "title") == "Python 101")
        self.assertEqual(offers.set(offer, "min_gpa"), "3.25")
        self.assertEqual(offers.set(offer, "seats"), "1")
        self.select(offers, offer)
        with patch("pages.student.messagebox.showinfo") as details:
            click(student, "تفاصيل الفرصة")
            self.assertIn("2027-02-01", details.call_args.args[1])
            self.assertIn("Python basics", details.call_args.args[1])
        click(student, "قدّم على الفرصة المحددة")
        application, = applications.get_children()
        self.assertEqual(applications.set(application, "status"), "قيد المراجعة")
        self.assertNotIn(offer, offers.get_children())

        request_tab = self.select_tab(admin, "طلبات الطلاب")
        requests, = widgets(request_tab, ttk.Treeview)
        request, = requests.get_children()
        self.assertEqual(requests.set(request, "name"), "نور")
        self.assertEqual(requests.set(request, "gpa"), "3.25")
        self.select(requests, request)
        click(admin, "قبول الطلب")
        click(admin, "تعيين المشرف")
        self.select_tab(admin, "فرص التدريب")
        self.assertEqual(offer_table.set(saved_offer, "seats"), "0")
        supervisor = self.login("supervisor")
        roster, = widgets(supervisor.page, ttk.Treeview)
        self.assertEqual(len(roster.get_children()), 1, "Assignment should follow acceptance")
        self.assertEqual(roster.set(roster.get_children()[0], "name"), "نور")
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
