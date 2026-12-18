import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from business_logic import services
from data import catalog, placements
from pages.tables import clear_table, make_table, selected_row


CHECK_INTERVAL_MS = 3000


def display_number(value):
    # Zero is a valid GPA or grade. Only a missing value needs a dash.
    if value is None:
        return "—"
    return value


class StudentPage:
    def __init__(self, parent, email, logout):
        self.email = email
        self.last_applications = []
        self.offer_rows = {}

        self.build_header(parent, logout)
        self.build_offers_table(parent)
        self.build_actions(parent)
        self.build_applications_table(parent)
        self.refresh()

        self.timer = self.applications.after(CHECK_INTERVAL_MS, self.check_decisions)
        self.applications.bind("<Destroy>", self.stop_checking)

    def build_header(self, parent, logout):
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="Sign Out", command=logout).pack(side="right")
        tk.Label(
            header, text="Student Dashboard", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="left")
        self.profile = tk.Label(parent, text=self.email, bg="white")
        self.profile.pack(anchor="w")

    def build_offers_table(self, parent):
        self.offers = make_table(parent, "Available Internships", (
            ("title", "Internship"), ("company", "Company"), ("weeks", "Weeks"),
            ("min_gpa", "Minimum GPA"), ("seats", "Available Seats")
        ))
        self.offers.column("weeks", width=75)
        self.offers.column("min_gpa", width=85)
        self.offers.column("seats", width=95)

    def build_actions(self, parent):
        actions = tk.Frame(parent, bg="white")
        actions.pack(fill="x", pady=4)
        ttk.Button(actions, text="Apply for Selected Internship", command=self.apply).pack(side="left")
        ttk.Button(actions, text="Internship Details", command=self.details).pack(side="left", padx=6)
        ttk.Button(actions, text="Refresh", command=self.refresh).pack(side="right")
        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="w")

    def build_applications_table(self, parent):
        self.applications = make_table(parent, "My Applications", (
            ("title", "Internship"), ("company", "Company"), ("status", "Application Status"),
            ("training", "Training Status"), ("grade", "Grade / 100")
        ))
        self.applications.column("status", width=95)
        self.applications.column("training", width=105)
        self.applications.column("grade", width=90)

    def show_profile(self, email, name, gpa):
        if not name:
            name = "Name not provided"
        if gpa is None:
            gpa = "Not provided"
        self.profile.config(text=f"{name}  |  {email}  |  GPA: {gpa}")

    def show_offers(self, offers):
        clear_table(self.offers)
        self.offer_rows = {}
        for offer in offers:
            # Use the internship ID to find the full details when a row is selected.
            key = str(offer["id"])
            self.offer_rows[key] = offer
            minimum = display_number(offer["min_gpa"])
            seats = display_number(offer["available_seats"])
            values = (offer["title"], offer["company"], offer["weeks"], minimum, seats)
            self.offers.insert("", "end", iid=key, values=values)

    def load_applications(self):
        rows = placements.student_applications(self.email)
        if rows == self.last_applications:
            return

        clear_table(self.applications)
        for title, company, status, training, grade in rows:
            if status != "Accepted":
                training = "—"
            values = (title, company, status, training, display_number(grade))
            self.applications.insert("", "end", values=values)
        self.last_applications = rows

    def check_decisions(self):
        try:
            self.load_applications()
        except sqlite3.Error:
            # The next automatic check retries if the database is busy.
            pass
        self.timer = self.applications.after(CHECK_INTERVAL_MS, self.check_decisions)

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
            self.show_profile(email, name, gpa)
        self.show_offers(offers)

        if not notice and not offers:
            notice = "There are no other internships available to apply for."
        self.message.config(text=notice)

    def selected_offer(self):
        key = selected_row(self.offers)
        if key is None:
            self.message.config(text="Select an available internship first.")
            return None
        return self.offer_rows[key]

    def details(self):
        offer = self.selected_offer()
        if offer is None:
            return
        description = offer["description"] or "No description provided."
        start_date = offer["start_date"] or "Not specified"
        message = f"{offer['company']}\n{description}\nStart date: {start_date}"
        messagebox.showinfo(offer["title"], message, parent=self.offers.winfo_toplevel())

    def apply(self):
        offer = self.selected_offer()
        if offer is None:
            return
        try:
            submitted = services.submit_application(self.email, offer["id"])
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
