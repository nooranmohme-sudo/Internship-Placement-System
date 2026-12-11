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
        click(app, "Sign In")
        titles = {"student": "Student Dashboard", "supervisor": "Supervisor Dashboard", "admin": "Admin Dashboard"}
        self.assertEqual(window.title(), titles[role] + " | Internship Placement System")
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

    def test_paste_login_credentials(self):
        window = tk.Toplevel(self.root)
        window.attributes("-alpha", 0)
        app = PlacementApp(window)
        self.root.update()
        self.assertNotIn("Paste", [button.cget("text") for button in widgets(app.page, tk.Button)])
        app.email.insert(0, "old")
        app.email.selection_range(0, tk.END)
        with patch.object(app.email, "clipboard_get", return_value="admin@example.com\r\n"):
            app.email.event_generate("<<Paste>>")
        self.assertEqual(app.email.get(), "admin@example.com")
        app.email.selection_range(0, tk.END)
        with patch.object(app.email, "clipboard_get", side_effect=tk.TclError()):
            app.email.event_generate("<<Paste>>")
        self.assertEqual(app.email.get(), "admin@example.com")
        self.assertTrue(app.error.cget("text"))

        app.password.insert(0, "old")
        app.password.selection_range(0, tk.END)
        with patch.object(app.password, "clipboard_get", return_value=TEST_PASSWORDS["admin"]):
            if window.tk.call("tk", "windowingsystem") == "win32":
                app.password.focus_force()
                self.root.update()
                app.password.event_generate("<KeyPress>", keycode=0x56, state=0x0004)
            else:
                app.password.event_generate("<<Paste>>")
        self.assertEqual(app.password.get(), TEST_PASSWORDS["admin"])
        self.assertEqual(app.password.cget("show"), "*")
        click(app, "Sign In")
        self.assertEqual(window.title(), "Admin Dashboard | Internship Placement System")
        self.assertEqual(self.callback_errors, [])

    def test_student_sign_up_and_sign_in(self):
        window = tk.Toplevel(self.root)
        window.withdraw()
        app = PlacementApp(window)
        click(app, "Student Sign Up")
        self.assertNotIn("Paste", [button.cget("text") for button in widgets(app.page, tk.Button)])
        app.full_name.insert(0, "Alex Taylor")
        app.email.insert(0, " ALEX@example.test ")
        app.gpa.insert(0, "4.1")
        app.password.insert(0, "TestPassword42")
        click(app, "Create Account")
        self.assertIn("GPA", app.error.cget("text"))
        app.gpa.delete(0, tk.END)
        app.gpa.insert(0, "3.75")
        click(app, "Create Account")
        self.assertIn("Student Dashboard", window.title())
        self.assertTrue(any("Alex Taylor" in label.cget("text") and "3.75" in label.cget("text")
                            for label in widgets(app.page, tk.Label)))
        click(app, "Sign Out")
        app.email.insert(0, "alex@example.test")
        app.password.insert(0, "TestPassword42")
        click(app, "Sign In")
        self.root.update_idletasks()
        self.assertIn("Student Dashboard", window.title())

    def test_application_to_visible_evaluation(self):
        admin = self.login("admin")
        companies = self.select_tab(admin, "Companies")
        company_name, = widgets(companies, ttk.Entry)
        company_name.insert(0, "Demo")
        click(admin, "Add Company")
        company_table, = widgets(companies, ttk.Treeview)
        self.assertIn("Demo", [company_table.set(i, "name") for i in company_table.get_children()])

        profiles = self.select_tab(admin, "Student Profiles")
        directory, = widgets(profiles, ttk.Treeview)
        self.select(directory, "student@example.com")
        name, gpa = widgets(profiles, ttk.Entry)
        name.insert(0, "Nour")
        gpa.insert(0, "3.25")
        click(admin, "Save Student Profile")

        offer_tab = self.select_tab(admin, "Internships")
        companies_input, = widgets(offer_tab, ttk.Combobox)
        self.assertIn("Demo", companies_input.cget("values"))
        values = {"Internship Title": "Python", "Company Name": "Demo", "Duration (weeks)": "6",
                  "Total Seats": "1", "Minimum GPA (0-4)": "3.25", "Start Date (YYYY-MM-DD)": "2027-02-01",
                  "Description": "Python basics"}
        for label in widgets(offer_tab, ttk.Label):
            if label.cget("text") in values:
                position = label.grid_info()
                entry, = label.master.grid_slaves(row=position["row"] + 1, column=position["column"])
                entry.insert(0, values[label.cget("text")])
        click(admin, "Add Internship")
        offer_table, = widgets(offer_tab, ttk.Treeview)
        saved_offer = next(i for i in offer_table.get_children() if offer_table.set(i, "title") == "Python")
        self.select(offer_table, saved_offer)
        title_label = next(label for label in widgets(offer_tab, ttk.Label) if label.cget("text") == "Internship Title")
        title, = title_label.master.grid_slaves(row=1, column=title_label.grid_info()["column"])
        title.insert(tk.END, " 101")
        click(admin, "Save Internship Changes")

        student = self.login("student")
        self.assertTrue(any("Nour" in label.cget("text") and "3.25" in label.cget("text")
                            for label in widgets(student.page, tk.Label)))
        offers, applications = widgets(student.page, ttk.Treeview)
        offer = next(i for i in offers.get_children() if offers.set(i, "title") == "Python 101")
        self.assertEqual(offers.set(offer, "min_gpa"), "3.25")
        self.assertEqual(offers.set(offer, "seats"), "1")
        self.select(offers, offer)
        with patch("pages.student.messagebox.showinfo") as details:
            click(student, "Internship Details")
            self.assertIn("2027-02-01", details.call_args.args[1])
            self.assertIn("Python basics", details.call_args.args[1])
        click(student, "Apply for Selected Internship")
        application, = applications.get_children()
        self.assertEqual(applications.set(application, "status"), "Pending")
        self.assertNotIn(offer, offers.get_children())

        request_tab = self.select_tab(admin, "Student Applications")
        requests, = widgets(request_tab, ttk.Treeview)
        request, = requests.get_children()
        self.assertEqual(requests.set(request, "name"), "Nour")
        self.assertEqual(requests.set(request, "gpa"), "3.25")
        self.select(requests, request)
        click(admin, "Accept Application")
        click(admin, "Assign Supervisor")
        self.select_tab(admin, "Internships")
        self.assertEqual(offer_table.set(saved_offer, "seats"), "0")
        supervisor = self.login("supervisor")
        roster, = widgets(supervisor.page, ttk.Treeview)
        self.assertEqual(len(roster.get_children()), 1, "Assignment should follow acceptance")
        self.assertEqual(roster.set(roster.get_children()[0], "name"), "Nour")
        self.select(roster, roster.get_children()[0])
        state, = widgets(supervisor.page, ttk.Combobox)
        state.set("Completed")
        grade, = [entry for entry in widgets(supervisor.page, ttk.Entry) if entry is not state]
        grade.insert(0, "92.5")
        click(supervisor, "Save Evaluation")

        # Leave the student window open and wait for its regular refresh.
        elapsed = tk.BooleanVar(master=self.root)
        self.root.after(3200, lambda: elapsed.set(True))
        self.root.wait_variable(elapsed)
        row, = applications.get_children()
        self.assertEqual(applications.set(row, "status"), "Accepted")
        self.assertEqual(applications.set(row, "training"), "Completed")
        self.assertEqual(applications.set(row, "grade"), "92.5")
        click(student, "Sign Out")
        self.assertEqual(student.email.get(), "")
        self.assertEqual(self.callback_errors, [])

    def test_stale_status_edit_keeps_new_grade(self):
        placements.prepare_database()
        student = "student@example.com"
        supervisor = "supervisor@example.com"
        offer = placements.available_internships(student)[0][0]
        placements.submit_application(student, offer)
        placements.decide_application(student, offer, "Accepted")
        placements.assign_supervisor(student, offer, supervisor)
        first = self.login("supervisor")
        second = self.login("supervisor")
        for app in (first, second):
            table, = widgets(app.page, ttk.Treeview)
            self.select(table, table.get_children()[0])

        grade, = [e for e in widgets(first.page, ttk.Entry) if not isinstance(e, ttk.Combobox)]
        grade.insert(0, "0")
        click(first, "Save Evaluation")
        state, = widgets(second.page, ttk.Combobox)
        state.set("In progress")
        click(second, "Save Evaluation")
        row, = placements.student_applications(student)
        self.assertEqual(row[4], 0.0, "A stale form must not erase a saved grade")
        self.assertEqual(row[3], "Not started")
        # After reloading, the same supervisor can change the status and keep the zero.
        table, = widgets(second.page, ttk.Treeview)
        self.select(table, table.get_children()[0])
        state.set("In progress")
        click(second, "Save Evaluation")
        row, = placements.student_applications(student)
        self.assertEqual(row[3:], ("In progress", 0.0))
        self.assertEqual(self.callback_errors, [])
