import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from data import database


TEST_PASSWORDS = {"student": "StudentDemo1", "supervisor": "SupervisorDemo1", "admin": "AdminDemo1"}


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        # Give each test its own empty database and restore the original path afterwards.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "training.db"
        location = patch.object(database, "DATABASE", path)
        location.start()
        self.addCleanup(location.stop)

    def make_window(self):
        try:
            window = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display unavailable: {error}")
        self.addCleanup(window.destroy)
        window.attributes("-alpha", 0)
        return window


def prepare_without_samples():
    """Start isolated workflow tests with their own students and applications."""
    with patch.object(database, "seed_demo_data"), patch.object(database, "add_new_placements"):
        database.prepare_database()


def widgets(parent, kind):
    found = []
    for child in parent.winfo_children():
        if isinstance(child, kind):
            found.append(child)
        found.extend(widgets(child, kind))
    return found


def find_button(parent, text):
    for button in widgets(parent, (tk.Button, ttk.Button)):
        if button.cget("text") == text:
            return button
    raise AssertionError(f"Button not found: {text}")


def click(app, text):
    button = find_button(app.page, text)
    button.invoke()


def open_tab(app, title):
    notebook, = widgets(app.page, ttk.Notebook)
    for tab in notebook.tabs():
        if notebook.tab(tab, "text") == title:
            notebook.select(tab)
            notebook.update()
            return notebook.nametowidget(tab)
    raise AssertionError(f"Tab not found: {title}")


def find_row(table, column, value):
    for row in table.get_children():
        if table.set(row, column) == value:
            return row
    raise AssertionError(f"No row with {column} = {value}")


def status_counts(table):
    counts = {}
    for row in table.get_children():
        status = table.set(row, "status")
        counts[status] = int(table.set(row, "count"))
    return counts
