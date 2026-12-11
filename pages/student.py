import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from business_logic import services
from data import catalog, placements
from pages.tables import make_table


class StudentPage:
    def __init__(self, parent, email, logout):
        self.email = email

        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="Sign Out", command=logout).pack(side="right")
        tk.Label(
            header, text="Student Dashboard", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="left")
        self.profile = tk.Label(parent, text=email, bg="white")
        self.profile.pack(anchor="w")

        self.offers = make_table(parent, "Available Internships", (
            ("seats", "Available Seats"), ("min_gpa", "Minimum GPA"), ("weeks", "Weeks"),
            ("company", "Company"), ("title", "Internship")
        ))
        self.offers.column("seats", width=95)
        self.offers.column("min_gpa", width=85)
        self.offers.column("weeks", width=75)
        self.offers.configure(displaycolumns=("title", "company", "weeks", "min_gpa", "seats"))
        actions = tk.Frame(parent, bg="white")
        actions.pack(fill="x", pady=4)
        ttk.Button(actions, text="Apply for Selected Internship", command=self.apply).pack(side="left")
        ttk.Button(actions, text="Internship Details", command=self.details).pack(side="left", padx=6)
        ttk.Button(actions, text="Refresh", command=self.refresh).pack(side="right")
        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="w")
        self.applications = make_table(parent, "My Applications", (
            ("grade", "Grade / 100"), ("training", "Training Status"),
            ("status", "Application Status"), ("company", "Company"), ("title", "Internship")
        ))
        self.applications.column("grade", width=90)
        self.applications.column("status", width=95)
        self.applications.column("training", width=105)
        self.applications.configure(displaycolumns=("title", "company", "status", "training", "grade"))
        self.last_applications = []
        self.refresh()
        self.timer = self.applications.after(3000, self.check_decisions)
        self.applications.bind("<Destroy>", self.stop_checking)

    def load_applications(self):
        rows = placements.student_applications(self.email)
        if rows != self.last_applications:
            self.applications.delete(*self.applications.get_children())
            for title, company, status, training, grade in rows:
                self.applications.insert("", "end", values=(
                    "—" if grade is None else grade, training if status == "Accepted" else "—",
                    status, company, title
                ))
            self.last_applications = rows

    def check_decisions(self):
        try:
            self.load_applications()
        except sqlite3.Error:
            # The next automatic check retries if the database is busy.
            pass
        self.timer = self.applications.after(3000, self.check_decisions)

    def stop_checking(self, event):
        self.applications.after_cancel(self.timer)

    def refresh(self, notice=""):
        try:
            offers = catalog.list_offers(self.email)
            profiles = catalog.student_profiles(self.email)
            self.load_applications()
        except sqlite3.Error:
            self.message.config(text="Could not load your data. Click Refresh to try again.")
            return

        if profiles:
            email, name, gpa = profiles[0]
            self.profile.config(text=f"{name or 'Name not provided'}  |  {email}  |  GPA: {gpa if gpa is not None else 'Not provided'}")
        self.offers.delete(*self.offers.get_children())
        self.offer_rows = {str(row["id"]): row for row in offers}
        for key, row in self.offer_rows.items():
            self.offers.insert("", "end", iid=key, values=(
                "—" if row["available_seats"] is None else row["available_seats"],
                "—" if row["min_gpa"] is None else row["min_gpa"], row["weeks"], row["company"], row["title"]
            ))

        if not notice and not offers:
            notice = "There are no other internships available to apply for."
        self.message.config(text=notice)

    def details(self):
        selected = self.offers.selection()
        if not selected:
            self.message.config(text="Select an available internship first.")
            return
        row = self.offer_rows[selected[0]]
        messagebox.showinfo(row["title"], "\n".join((
            row["company"], row["description"] or "No description provided.",
            "Start date: " + (row["start_date"] or "Not specified")
        )), parent=self.offers.winfo_toplevel())

    def apply(self):
        selected = self.offers.selection()
        if not selected:
            self.message.config(text="Select an available internship first.")
            return
        try:
            submitted = services.submit_application(self.email, int(selected[0]))
        except services.ValidationError as error:
            self.refresh(str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save your application. Please try again.")
            return
        if submitted:
            self.refresh("Application submitted. Check its status in My Applications.")
        else:
            self.refresh("This internship is no longer available to apply for.")
