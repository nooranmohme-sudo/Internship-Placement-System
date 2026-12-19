import tkinter as tk
from contextlib import closing
from tkinter import ttk

from data import catalog, database
from pages.admin import AdminPage
from tests.fixtures import DatabaseTestCase, find_button, find_row, widgets


class AdminFilterTests(DatabaseTestCase):
    def test_search_and_status_in_requests_tab(self):
        database.prepare_database()
        pending = catalog.save_offer("Web", "Test Company", 4)
        accepted = catalog.save_offer("Python", "Test Company", 4)
        rejected = catalog.save_offer("SQL", "Test Company", 4)
        first = "student@example.com"
        second = "sara_2@example.com"
        legacy = "legacy@example.com"
        with closing(database.connect_db()) as db, db:
            db.execute("UPDATE users SET full_name = ? WHERE email = ?", ("Nour Ahmed", first))
            db.executemany("INSERT INTO users (email, role, full_name) VALUES (?, 'student', ?)",
                           [(second, "Sara Ahmed"), (legacy, None)])
            db.executemany("INSERT INTO applications (student_email, internship_id, status) VALUES (?, ?, ?)",
                           [(first, pending, "Pending"), (first, accepted, "Accepted"),
                            (second, pending, "Pending"), (second, rejected, "Rejected"),
                            (legacy, accepted, "Accepted")])
        window = self.make_window()
        page = AdminPage(window, "admin@example.com", window.destroy)
        window.update()
        search, = [field for field in widgets(page.status_filter.master, ttk.Entry)
                   if not isinstance(field, ttk.Combobox)]
        clear, = widgets(page.status_filter.master, ttk.Button)

        def results():
            rows = []
            for row in page.requests.get_children():
                email = page.requests.set(row, "email")
                status = page.requests.set(row, "status")
                rows.append((email, status))
            return rows

        def choose_status(status):
            page.status_filter.set(status)
            page.status_filter.event_generate("<<ComboboxSelected>>")
            window.update()

        self.assertEqual(len(results()), 5)
        choose_status("Accepted")
        self.assertCountEqual(results(), [(first, "Accepted"), (legacy, "Accepted")])
        search.insert(0, "  LEGACY@EXAMPLE  ")
        self.assertEqual(results(), [(legacy, "Accepted")])
        clear.invoke()
        search.insert(0, "Ahmed")
        self.assertEqual(len(results()), 4)
        choose_status("Pending")
        self.assertCountEqual(results(), [(first, "Pending"), (second, "Pending")])
        accept = find_button(window, "Accept Application")
        first_request = find_row(page.requests, "email", first)
        page.requests.selection_set(first_request)
        accept.invoke()
        self.assertIn("The student already has an accepted internship (Python)", page.message.cget("text"))
        self.assertEqual(page.requests.set(first_request, "status"), "Pending")
        search.delete(0, tk.END)
        search.insert(0, "_2@")
        self.assertEqual(results(), [(second, "Pending")])
        page.requests.selection_set(page.requests.get_children()[0])
        accept.invoke()
        self.assertEqual(results(), [])
        choose_status("Accepted")
        self.assertEqual(results(), [(second, "Accepted")])
        choose_status("Rejected")
        self.assertEqual(results(), [(second, "Rejected")])
        search.insert(tk.END, "missing")
        self.assertEqual(results(), [])
        self.assertIn("No applications match", page.message.cget("text"))
        clear.invoke()
        self.assertEqual(len(results()), 5)
