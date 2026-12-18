import csv
from contextlib import closing
from tkinter import ttk
from unittest.mock import patch

from data import accounts, database, placements
from main import PlacementApp
from tests.fixtures import DatabaseTestCase, TEST_PASSWORDS, click, open_tab, status_counts, widgets


class SampleDataTests(DatabaseTestCase):
    def test_accounts_grades_and_repeat_start(self):
        for role, password in TEST_PASSWORDS.items():
            self.assertEqual(accounts.get_login_role(role + "@example.com", password), role)
        with closing(database.connect_db()) as db, db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("SELECT COUNT(*), COUNT(DISTINCT gpa), COUNT(full_name) FROM users WHERE role='student'").fetchone(), (10, 10, 10))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM companies").fetchone(), (15,))
            rows = db.execute("SELECT student_email, internship_id, status, grade FROM applications ORDER BY internship_id")
            self.assertEqual(rows.fetchall(), [
                ("student@example.com", 1, "Accepted", 92),
                ("salma@example.com", 2, "Pending", None),
                ("omar@example.com", 3, "Rejected", None),
            ])
            db.execute("UPDATE applications SET grade=94 WHERE student_email='student@example.com'")
        database.prepare_database()
        student_row, = placements.student_applications("student@example.com")
        self.assertEqual(student_row[2:], ("Accepted", "Completed", 94))
        self.assertEqual(len(placements.assigned_students("supervisor@example.com")), 1)
        self.assertEqual(len(placements.all_applications()), 3)

    def test_first_admin_login_search_and_reports(self):
        root = self.make_window()
        app = PlacementApp(root)
        app.email.insert(0, "admin@example.com")
        app.password.insert(0, TEST_PASSWORDS["admin"])
        click(app, "Sign In")
        root.update()
        requests = open_tab(app, "Student Applications")
        table, = widgets(requests, ttk.Treeview)
        search, = [entry for entry in widgets(requests, ttk.Entry) if not isinstance(entry, ttk.Combobox)]
        status, = [box for box in widgets(requests, ttk.Combobox) if "Accepted" in box.cget("values")]
        search.insert(0, "Ahmed")
        self.assertEqual(len(table.get_children()), 2)
        status.set("Pending")
        status.event_generate("<<ComboboxSelected>>")
        root.update()
        match, = table.get_children()
        self.assertEqual(table.set(match, "email"), "salma@example.com")
        search.delete(0, "end")
        search.insert(0, "OMAR@")
        self.assertEqual(len(table.get_children()), 0)
        status.set("Rejected")
        status.event_generate("<<ComboboxSelected>>")
        root.update()
        match, = table.get_children()
        self.assertEqual(table.set(match, "name"), "Omar Hassan")
        reports = open_tab(app, "Reports and Statistics")
        statuses, seats = widgets(reports, ttk.Treeview)
        self.assertEqual(status_counts(statuses), {"Accepted": 1, "Rejected": 1, "Pending": 1})
        totals = []
        for row in seats.get_children():
            capacity = int(seats.set(row, "capacity"))
            accepted = int(seats.set(row, "accepted"))
            remaining = int(seats.set(row, "remaining"))
            totals.append((capacity, accepted, remaining))
        self.assertEqual(totals, [(4, 1, 3), (3, 0, 3), (2, 0, 2), (6, 0, 6),
                                  (8, 0, 8), (7, 0, 7), (5, 0, 5), (6, 0, 6)])

        path = database.DATABASE.with_name("seat-report.csv")
        with patch("pages.reports.filedialog.asksaveasfilename", return_value=str(path)):
            click(app, "Export Seat Report to CSV")
        with path.open(encoding="utf-8-sig", newline="") as saved:
            rows = list(csv.reader(saved))
        self.assertEqual(rows[0], ["Remaining", "Accepted", "Total Seats", "Company", "Internship", "Internship ID"])
        expected = []
        for row in seats.get_children():
            expected.append([seats.set(row, column) for column in seats["columns"]])
        self.assertEqual(rows[1:], expected)
