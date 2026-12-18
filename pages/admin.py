import sqlite3
import tkinter as tk
from tkinter import ttk

from business_logic import services
from data import placements
from data.accounts import supervisor_emails
from pages.catalog import CatalogTabs
from pages.reports import ReportsPage
from pages.tables import clear_table, make_dashboard_header, make_table, selected_row


class AdminPage:
    def __init__(self, parent, email, logout):
        make_dashboard_header(parent, "Admin Dashboard", email, logout)
        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(side="bottom", anchor="w", pady=4)

        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        applications = ttk.Frame(notebook, padding=8)
        notebook.add(applications, text="Student Applications")
        self.build_filters(applications)
        self.build_application_table(applications)
        self.build_actions(applications)

        self.catalog = CatalogTabs(notebook, self.message)
        self.reports = ReportsPage(notebook, self.message)
        notebook.add(self.reports, text="Reports and Statistics")
        notebook.bind("<<NotebookTabChanged>>", self.change_tab)
        self.refresh()

    def build_filters(self, parent):
        filters = ttk.Frame(parent)
        filters.pack(fill="x")
        ttk.Label(filters, text="Student name or email").pack(side="left")
        self.search_text = tk.StringVar(master=filters)
        ttk.Entry(filters, textvariable=self.search_text, justify="left", width=26).pack(side="left", padx=6)

        ttk.Label(filters, text="Application Status").pack(side="left")
        statuses = ("All statuses",) + placements.APPLICATION_STATUSES
        self.status_filter = ttk.Combobox(filters, state="readonly", width=14, values=statuses)
        self.status_filter.current(0)
        self.status_filter.pack(side="left", padx=6)
        ttk.Button(filters, text="Clear filters", command=self.clear_filters).pack(side="right")

        self.search_text.trace_add("write", self.filters_changed)
        self.status_filter.bind("<<ComboboxSelected>>", self.filters_changed)

    def build_application_table(self, parent):
        self.requests = make_table(parent, "Student Applications", (
            ("internship_id", "Internship ID"), ("status", "Status"), ("company", "Company"),
            ("title", "Internship"), ("email", "Student Email"), ("supervisor", "Assigned Supervisor"),
            ("name", "Student Name"), ("gpa", "GPA")
        ))
        self.requests.column("internship_id", width=70, stretch=False)
        self.requests.column("email", width=195)
        self.requests.column("supervisor", width=195)
        self.requests.column("status", width=85)
        self.requests.column("gpa", width=60)

    def build_actions(self, parent):
        actions = tk.Frame(parent, bg="white")
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Accept Application", command=lambda: self.decide("Accepted")).pack(side="left")
        ttk.Button(actions, text="Reject Application", command=lambda: self.decide("Rejected")).pack(side="left", padx=6)
        ttk.Button(actions, text="Refresh Applications", command=self.refresh).pack(side="right")

        assignment = tk.Frame(parent, bg="white")
        assignment.pack(fill="x", pady=(8, 0))
        ttk.Label(assignment, text="Supervisor for accepted application").pack(side="left")
        supervisors = supervisor_emails()
        self.supervisor = ttk.Combobox(assignment, values=supervisors, state="readonly", width=28)
        self.supervisor.pack(side="left", padx=6)
        if len(supervisors) == 1:
            self.supervisor.current(0)
        ttk.Button(assignment, text="Assign Supervisor", command=self.assign).pack(side="left")

    def change_tab(self, event):
        notebook = event.widget
        tab = notebook.index("current")
        if tab == 0:
            self.refresh()
        elif tab == notebook.index(self.reports):
            self.reports.refresh()
        else:
            self.message.config(text="")
            self.catalog.refresh_tab(tab)

    def filters_changed(self, *args):
        # Typing and choosing a status both apply the two filters together.
        self.refresh()

    def clear_filters(self):
        self.status_filter.current(0)
        # Changing the search text also refreshes the list.
        self.search_text.set("")

    def refresh(self, notice=""):
        search = self.search_text.get().strip()
        status = self.status_filter.get()
        if status == "All statuses":
            status = ""
        try:
            rows = placements.all_applications(search, status)
        except sqlite3.Error:
            self.message.config(text="Could not load applications. Click Refresh to try again.")
            return

        self.show_applications(rows)
        if not rows and not notice:
            if search or status:
                notice = "No applications match your search and filter."
            else:
                notice = "No student applications yet."
        self.message.config(text=notice)

    def show_applications(self, rows):
        selected = selected_row(self.requests)
        clear_table(self.requests)
        for row in rows:
            # One student can apply to several internships.
            internship_id = row[0]
            email = row[4]
            request_id = f"{internship_id}:{email}"
            self.requests.insert("", "end", iid=request_id, values=row)

        if selected is not None and self.requests.exists(selected):
            self.requests.selection_set(selected)
            self.requests.see(selected)

    def selected_application(self):
        row = selected_row(self.requests)
        if row is None:
            return None
        email = self.requests.set(row, "email")
        internship_id = self.requests.set(row, "internship_id")
        return email, internship_id

    def decide(self, decision):
        application = self.selected_application()
        if application is None:
            self.message.config(text="Select an application first.")
            return
        email, internship_id = application
        try:
            saved = services.decide_application(email, internship_id, decision)
        except services.ValidationError as error:
            self.refresh(str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the decision. Please try again.")
            return
        if saved:
            self.refresh("Decision saved. Application status: " + decision + ".")
        else:
            self.refresh("This application is no longer pending.")

    def assign(self):
        application = self.selected_application()
        if application is None:
            self.message.config(text="Select an accepted application.")
            return
        email, internship_id = application
        supervisor = self.supervisor.get()
        try:
            assigned = placements.assign_supervisor(email, internship_id, supervisor)
        except ValueError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the supervisor assignment. Please try again.")
            return
        if assigned:
            self.refresh("Supervisor assigned.")
        else:
            self.refresh("Only accepted applications can be assigned a supervisor.")
