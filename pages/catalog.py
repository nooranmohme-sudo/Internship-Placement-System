import sqlite3
import tkinter as tk
from tkinter import ttk

from business_logic import services
from data import catalog
from pages.tables import clear_table, make_table, selected_row


class CatalogTabs:
    def __init__(self, notebook, message):
        self.message = message
        self.fields = {}
        self.offer_rows = {}

        offers = ttk.Frame(notebook, padding=10)
        companies = ttk.Frame(notebook, padding=10)
        students = ttk.Frame(notebook, padding=10)
        notebook.add(offers, text="Internships")
        notebook.add(companies, text="Companies")
        notebook.add(students, text="Student Profiles")

        self.offers_tab = notebook.index(offers)
        self.companies_tab = notebook.index(companies)
        self.students_tab = notebook.index(students)
        self.build_offers_tab(offers)
        self.build_companies_tab(companies)
        self.build_students_tab(students)

    def build_offers_tab(self, offers):
        form = ttk.Frame(offers)
        form.pack(fill="x")
        for column in range(3):
            form.columnconfigure(column, weight=1)

        # Each input sits directly below its label.
        self.add_offer_field(form, "weeks", "Duration (weeks)", row=0, column=0)
        self.add_offer_field(form, "company", "Company Name", row=0, column=1)
        self.add_offer_field(form, "title", "Internship Title", row=0, column=2)
        self.add_offer_field(form, "capacity", "Total Seats", row=2, column=0)
        self.add_offer_field(form, "min_gpa", "Minimum GPA (0-4)", row=2, column=1)
        self.add_offer_field(form, "start_date", "Start Date (YYYY-MM-DD)", row=2, column=2)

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

    def add_offer_field(self, form, key, label, row, column):
        ttk.Label(form, text=label).grid(row=row, column=column, sticky="w", padx=4)
        if key == "company":
            entry = ttk.Combobox(form, justify="left")
        else:
            entry = ttk.Entry(form, justify="left")
        entry.grid(row=row + 1, column=column, sticky="ew", padx=4, pady=(0, 5))
        self.fields[key] = entry

    def build_companies_tab(self, companies):
        form = ttk.Frame(companies)
        form.pack(fill="x")
        ttk.Label(form, text="Company Name").pack(side="left")
        self.company_name = ttk.Entry(form, justify="left", width=32)
        self.company_name.pack(side="left", padx=6)
        ttk.Button(form, text="Add Company", command=self.save_company).pack(side="left")
        self.companies = make_table(companies, "Registered Companies", (("name", "Company Name"),))

    def build_students_tab(self, students):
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

    def refresh_tab(self, tab):
        try:
            if tab == self.offers_tab:
                self.refresh_offers()
            elif tab == self.companies_tab:
                self.refresh_companies()
            elif tab == self.students_tab:
                self.refresh_students()
        except sqlite3.Error:
            self.message.config(text="Could not load companies, profiles or internships.")

    def refresh_offers(self):
        self.fields["company"].configure(values=catalog.list_companies())
        rows = catalog.list_offers()
        self.offer_rows = {}
        for row in rows:
            # Keep all fields for editing, including those hidden from the table.
            key = str(row["id"])
            self.offer_rows[key] = row
            seats = row["available_seats"]
            if seats is None:
                seats = "—"
            values = (seats, row["weeks"], row["company"], row["title"])
            if self.offers.exists(key):
                self.offers.item(key, values=values)
            else:
                self.offers.insert("", "end", iid=key, values=values)

        # Updating existing rows keeps the selected internship and any unsaved edits.
        for key in self.offers.get_children():
            if key not in self.offer_rows:
                self.offers.delete(key)

    def refresh_companies(self):
        names = catalog.list_companies()
        clear_table(self.companies)
        for name in names:
            self.companies.insert("", "end", values=(name,))

    def refresh_students(self):
        rows = catalog.student_profiles()
        clear_table(self.students)
        for email, name, gpa in rows:
            if gpa is None:
                gpa = ""
            if name is None:
                name = ""
            self.students.insert("", "end", iid=email, values=(gpa, name, email))
        self.load_student()

    def clear_offer(self):
        selected = selected_row(self.offers)
        if selected is not None:
            self.offers.selection_remove(selected)
        for entry in self.fields.values():
            entry.delete(0, tk.END)
        self.save_button.config(text="Add Internship")

    def load_offer(self, event=None):
        selected = selected_row(self.offers)
        if selected is None:
            self.clear_offer()
            return
        row = self.offer_rows[selected]
        for key, entry in self.fields.items():
            entry.delete(0, tk.END)
            if row[key] is not None:
                entry.insert(0, row[key])
        self.save_button.config(text="Save Internship Changes")

    def save_offer(self):
        # No selection means a new internship. A selected ID means an update.
        offer_id = selected_row(self.offers)
        if offer_id is not None:
            offer_id = int(offer_id)

        try:
            services.save_offer(
                title=self.fields["title"].get(),
                company=self.fields["company"].get(),
                weeks=self.fields["weeks"].get(),
                min_gpa=self.fields["min_gpa"].get(),
                capacity=self.fields["capacity"].get(),
                start_date=self.fields["start_date"].get(),
                description=self.fields["description"].get(),
                offer_id=offer_id
            )
        except services.ValidationError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the internship.")
            return
        self.clear_offer()
        self.message.config(text="Internship saved.")
        self.refresh_tab(self.offers_tab)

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
        self.message.config(text="Company added.")
        self.refresh_tab(self.companies_tab)

    def load_student(self, event=None):
        self.student_name.delete(0, tk.END)
        self.gpa.delete(0, tk.END)
        row = selected_row(self.students)
        if row is not None:
            self.student_name.insert(0, self.students.set(row, "name"))
            self.gpa.insert(0, self.students.set(row, "gpa"))

    def save_student(self):
        email = selected_row(self.students)
        if email is None:
            self.message.config(text="Select a student first.")
            return
        try:
            services.save_student_profile(email, self.student_name.get(), self.gpa.get())
        except services.ValidationError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the student profile.")
            return
        self.message.config(text="Student profile saved.")
        self.refresh_tab(self.students_tab)
