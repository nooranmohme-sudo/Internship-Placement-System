import sqlite3
import tkinter as tk
from tkinter import ttk

from business_logic import services
from data import catalog
from pages.tables import make_table


class CatalogTabs:
    def __init__(self, notebook, message):
        self.message = message
        offers = ttk.Frame(notebook, padding=10)
        companies = ttk.Frame(notebook, padding=10)
        students = ttk.Frame(notebook, padding=10)
        notebook.add(offers, text="Internships")
        notebook.add(companies, text="Companies")
        notebook.add(students, text="Student Profiles")

        form = ttk.Frame(offers)
        form.pack(fill="x")
        self.fields = {}
        labels = (("weeks", "Duration (weeks)"), ("company", "Company Name"), ("title", "Internship Title"),
                  ("capacity", "Total Seats"), ("min_gpa", "Minimum GPA (0-4)"), ("start_date", "Start Date (YYYY-MM-DD)"))
        for index, (key, label) in enumerate(labels):
            row, column = divmod(index, 3)
            form.columnconfigure(column, weight=1)
            ttk.Label(form, text=label).grid(row=row * 2, column=column, sticky="w", padx=4)
            if key == "company":
                entry = ttk.Combobox(form, justify="left")
            else:
                entry = ttk.Entry(form, justify="left")
            entry.grid(row=row * 2 + 1, column=column, sticky="ew", padx=4, pady=(0, 5))
            self.fields[key] = entry
        ttk.Label(form, text="Description").grid(row=4, column=0, sticky="w", padx=4)
        self.fields["description"] = ttk.Entry(form, justify="left")
        self.fields["description"].grid(row=5, column=0, columnspan=3, sticky="ew", padx=4)
        actions = ttk.Frame(offers)
        actions.pack(fill="x", pady=5)
        self.save_button = ttk.Button(actions, text="Add Internship", command=self.save_offer)
        self.save_button.pack(side="left")
        ttk.Button(actions, text="New Internship", command=self.clear_offer).pack(side="left", padx=6)
        self.offers = make_table(offers, "Select an Internship to Edit", (
            ("seats", "Available Seats"), ("weeks", "Weeks"), ("company", "Company"), ("title", "Internship")
        ))
        self.offers.bind("<<TreeviewSelect>>", self.load_offer)

        form = ttk.Frame(companies)
        form.pack(fill="x")
        ttk.Label(form, text="Company Name").pack(side="left")
        self.company_name = ttk.Entry(form, justify="left", width=32)
        self.company_name.pack(side="left", padx=6)
        ttk.Button(form, text="Add Company", command=self.save_company).pack(side="left")
        self.companies = make_table(companies, "Registered Companies", (("name", "Company Name"),))

        self.students = make_table(students, "Select a Student to Edit", (
            ("gpa", "GPA (0-4)"), ("name", "Student Name"), ("email", "Email")
        ))
        self.students.bind("<<TreeviewSelect>>", self.load_student)
        form = ttk.Frame(students)
        form.pack(fill="x", pady=8)
        ttk.Label(form, text="Student Name").pack(side="left")
        self.student_name = ttk.Entry(form, justify="left", width=28)
        self.student_name.pack(side="left", padx=6)
        ttk.Label(form, text="GPA (0-4)").pack(side="left")
        self.gpa = ttk.Entry(form, width=8)
        self.gpa.pack(side="left", padx=6)
        ttk.Button(form, text="Save Student Profile", command=self.save_student).pack(side="left")
        self.offer_rows = {}

    def refresh_tab(self, tab):
        try:
            if tab == 1:
                self.fields["company"].configure(values=catalog.list_companies())
                self.refresh_offers()
            elif tab == 2:
                self.companies.delete(*self.companies.get_children())
                for name in catalog.list_companies():
                    self.companies.insert("", "end", values=(name,))
            elif tab == 3:
                self.refresh_students()
        except sqlite3.Error:
            self.message.config(text="Could not load companies, profiles or internships.")

    def refresh_offers(self):
        self.offer_rows = {str(row["id"]): row for row in catalog.list_offers()}
        for key, row in self.offer_rows.items():
            seats = row["available_seats"]
            values = ("—" if seats is None else seats, row["weeks"], row["company"], row["title"])
            if self.offers.exists(key):
                self.offers.item(key, values=values)
            else:
                self.offers.insert("", "end", iid=key, values=values)
        for key in self.offers.get_children():
            if key not in self.offer_rows:
                self.offers.delete(key)

    def refresh_students(self):
        rows = catalog.student_profiles()
        self.students.delete(*self.students.get_children())
        for email, name, gpa in rows:
            self.students.insert("", "end", iid=email, values=("" if gpa is None else gpa, name or "", email))
        self.load_student()

    def clear_offer(self):
        selected = self.offers.selection()
        if selected:
            self.offers.selection_remove(*selected)
        for entry in self.fields.values():
            entry.delete(0, tk.END)
        self.save_button.config(text="Add Internship")

    def load_offer(self, event=None):
        selected = self.offers.selection()
        if not selected:
            self.clear_offer()
            return
        row = self.offer_rows[selected[0]]
        for key, entry in self.fields.items():
            entry.delete(0, tk.END)
            if row[key] is not None:
                entry.insert(0, row[key])
        self.save_button.config(text="Save Internship Changes")

    def save_offer(self):
        selected = self.offers.selection()
        try:
            services.save_offer(**{key: entry.get() for key, entry in self.fields.items()},
                               offer_id=int(selected[0]) if selected else None)
        except services.ValidationError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the internship.")
            return
        self.clear_offer()
        self.refresh_tab(1)
        self.message.config(text="Internship saved.")

    def save_company(self):
        try:
            catalog.add_company(self.company_name.get())
        except ValueError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the company.")
            return
        self.company_name.delete(0, tk.END)
        self.refresh_tab(2)
        self.message.config(text="Company added.")

    def load_student(self, event=None):
        selected = self.students.selection()
        for entry, key in ((self.student_name, "name"), (self.gpa, "gpa")):
            entry.delete(0, tk.END)
            if selected:
                entry.insert(0, self.students.set(selected[0], key))

    def save_student(self):
        selected = self.students.selection()
        if not selected:
            self.message.config(text="Select a student first.")
            return
        try:
            services.save_student_profile(selected[0], self.student_name.get(), self.gpa.get())
        except services.ValidationError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the student profile.")
            return
        self.refresh_tab(3)
        self.message.config(text="Student profile saved.")
