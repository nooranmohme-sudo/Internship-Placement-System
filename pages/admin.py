import sqlite3
import tkinter as tk
from tkinter import ttk

from business_logic import services
from data import placements
from data.accounts import supervisor_emails
from pages.tables import make_table
from pages.catalog import CatalogTabs
from pages.reports import ReportsPage


class AdminPage:
    def __init__(self, parent, email, logout):
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="Sign Out", command=logout).pack(side="right")
        tk.Label(
            header, text="Admin Dashboard", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="left")
        tk.Label(parent, text=email, bg="white").pack(anchor="w")

        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(side="bottom", anchor="w", pady=4)
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        parent = ttk.Frame(notebook, padding=8)
        notebook.add(parent, text="Student Applications")
        self.catalog = CatalogTabs(notebook, self.message)
        self.reports = ReportsPage(notebook, self.message)
        notebook.add(self.reports, text="Reports and Statistics")

        filters = ttk.Frame(parent)
        filters.pack(fill="x")
        ttk.Label(filters, text="Student name or email").pack(side="left")
        self.search_text = tk.StringVar(master=filters)
        ttk.Entry(filters, textvariable=self.search_text, justify="left", width=26).pack(side="left", padx=6)
        ttk.Label(filters, text="Application Status").pack(side="left")
        self.status_filter = ttk.Combobox(filters, state="readonly", width=14,
                                         values=("All statuses",) + placements.APPLICATION_STATUSES)
        self.status_filter.current(0)
        self.status_filter.pack(side="left", padx=6)
        ttk.Button(filters, text="Clear filters", command=self.clear_filters).pack(side="right")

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
        self.search_text.trace_add("write", lambda *_: self.refresh())
        self.status_filter.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        self.refresh()
        notebook.bind("<<NotebookTabChanged>>", self.change_tab)

    def change_tab(self, event):
        tab = event.widget.index("current")
        if tab == 0:
            self.refresh()
        elif event.widget.select() == str(self.reports):
            self.reports.refresh()
        else:
            self.message.config(text="")
            self.catalog.refresh_tab(tab)

    def clear_filters(self):
        self.status_filter.current(0)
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
        selected = self.requests.selection()
        self.requests.delete(*self.requests.get_children())
        for row in rows:
            request_id = f"{row[0]}:{row[4]}"
            self.requests.insert("", "end", iid=request_id, values=row)
        if selected and self.requests.exists(selected[0]):
            self.requests.selection_set(selected[0])
            self.requests.see(selected[0])
        if not rows and not notice:
            if search or status:
                notice = "No applications match your search and filter."
            else:
                notice = "No student applications yet."
        self.message.config(text=notice)

    def decide(self, decision):
        selected = self.requests.selection()
        if not selected:
            self.message.config(text="Select an application first.")
            return
        email = self.requests.set(selected[0], "email")
        internship_id = self.requests.set(selected[0], "internship_id")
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
        selected = self.requests.selection()
        if not selected:
            self.message.config(text="Select an accepted application.")
            return
        email = self.requests.set(selected[0], "email")
        internship_id = self.requests.set(selected[0], "internship_id")
        try:
            assigned = placements.assign_supervisor(email, internship_id, self.supervisor.get())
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
