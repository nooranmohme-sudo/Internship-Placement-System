import tempfile
import tkinter as tk
import unittest
from contextlib import closing
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import database
from pages.admin import AdminPage
from tests.fixtures import prepare_without_samples
from tests.test_course_workflow import widgets


class AdminFilterTests(unittest.TestCase):
    def test_search_and_status_in_requests_tab(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        location = patch.object(database, "DATABASE", Path(temp.name) / "training.db")
        location.start()
        self.addCleanup(location.stop)
        prepare_without_samples()
        first = "student@example.com"
        second = "sara_2@example.com"
        legacy = "legacy@example.com"
        with closing(database.connect_db()) as db, db:
            db.execute("UPDATE users SET full_name = ? WHERE email = ?", ("Nour Ahmed", first))
            db.executemany("INSERT INTO users (email, role, full_name) VALUES (?, 'student', ?)",
                           [(second, "Sara Ahmed"), (legacy, None)])
            db.executemany("INSERT INTO applications (student_email, internship_id, status) VALUES (?, ?, ?)",
                           [(first, 1, "Pending"), (first, 2, "Accepted"), (second, 1, "Pending"),
                            (second, 3, "Rejected"), (legacy, 2, "Accepted")])
        try:
            window = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.addCleanup(window.destroy)
        window.attributes("-alpha", 0)
        page = AdminPage(window, "admin@example.com", window.destroy)
        window.update()
        search, = [field for field in widgets(page.status_filter.master, ttk.Entry)
                   if not isinstance(field, ttk.Combobox)]
        clear, = widgets(page.status_filter.master, ttk.Button)

        def results():
            return [(page.requests.set(row, "email"), page.requests.set(row, "status"))
                    for row in page.requests.get_children()]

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
        accept = next(b for b in widgets(window, ttk.Button) if b.cget("text") == "Accept Application")
        first_request = next(row for row in page.requests.get_children() if page.requests.set(row, "email") == first)
        page.requests.selection_set(first_request)
        accept.invoke()
        self.assertIn("The student already has an accepted internship (Python Application Development)", page.message.cget("text"))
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
