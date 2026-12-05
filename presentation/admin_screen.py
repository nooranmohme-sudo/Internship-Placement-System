
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from business_logic.services import (
    create_company,
    create_internship,
    view_companies,
    view_internships,
    edit_internship
)


class AdminScreen:

    def __init__(self, root, user):
        self.root = root
        self.user = user
        self.admin_id = user["user_id"]

        self.root.title("Admin Dashboard")
        self.root.geometry("1100x750")
        self.root.configure(bg="#F1F5F9")

        self.build_screen()
        self.refresh_data()

    def build_screen(self):

        for widget in self.root.winfo_children():
            widget.destroy()

        header = tk.Frame(
            self.root,
            bg="#1E3A8A"
        )
        header.pack(fill="x")

        tk.Label(
            header,
            text="Admin Dashboard",
            font=("Arial", 22, "bold"),
            bg="#1E3A8A",
            fg="white"
        ).pack(side="left", padx=25, pady=20)

        tk.Button(
            header,
            text="Logout",
            command=self.logout,
            width=12
        ).pack(side="right", padx=25)

        tk.Label(
            self.root,
            text=f"Welcome, {self.user['full_name']}!",
            font=("Arial", 20, "bold"),
            bg="#F1F5F9",
            fg="#1E3A8A"
        ).pack(anchor="w", padx=25, pady=15)

        buttons = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )
        buttons.pack(fill="x", padx=25, pady=10)

        actions = [
            ("Add Company", self.add_company),
            ("Add Internship", self.add_internship),
            ("Edit Internship", self.edit_selected),
            ("Manage Applications", self.open_applications),
            ("Refresh", self.refresh_data)
        ]

        for text, command in actions:

            tk.Button(
                buttons,
                text=text,
                command=command,
                bg="#1E3A8A",
                fg="white",
                padx=12,
                pady=8
            ).pack(side="left", padx=5)

        # Companies Table

        companies_frame = tk.LabelFrame(
            self.root,
            text="Registered Companies",
            font=("Arial", 14, "bold"),
            bg="white",
            padx=10,
            pady=10
        )

        companies_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        self.companies_tree = ttk.Treeview(
            companies_frame,
            columns=("ID", "Company", "Email"),
            show="headings",
            height=6
        )

        for column in ("ID", "Company", "Email"):

            self.companies_tree.heading(
                column,
                text=column
            )

            self.companies_tree.column(
                column,
                anchor="center",
                width=200
            )

        self.companies_tree.pack(
            fill="both",
            expand=True
        )

        # Internships Table

        internships_frame = tk.LabelFrame(
            self.root,
            text="Internships Management",
            font=("Arial", 14, "bold"),
            bg="white",
            padx=10,
            pady=10
        )

        internships_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        columns = (
            "ID",
            "Company",
            "Title",
            "Min GPA",
            "Seats",
            "Start Date"
        )

        self.internships_tree = ttk.Treeview(
            internships_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=7
        )

        widths = (50, 160, 220, 90, 80, 120)

        for column, width in zip(columns, widths):

            self.internships_tree.heading(
                column,
                text=column
            )

            self.internships_tree.column(
                column,
                width=width,
                anchor="center"
            )

        self.internships_tree.pack(
            fill="both",
            expand=True
        )

    def refresh_data(self):

        self.companies = view_companies(
            self.admin_id
        )

        self.internships = {}

        for item in self.companies_tree.get_children():
            self.companies_tree.delete(item)

        for company in self.companies:

            self.companies_tree.insert(
                "",
                "end",
                values=(
                    company["company_id"],
                    company["company_name"],
                    company["email"] or "-"
                )
            )

        for item in self.internships_tree.get_children():
            self.internships_tree.delete(item)

        for internship in view_internships(self.admin_id):

            internship_id = internship["internship_id"]

            self.internships[internship_id] = dict(
                internship
            )

            self.internships_tree.insert(
                "",
                "end",
                values=(
                    internship_id,
                    internship["company_name"],
                    internship["title"],
                    internship["min_gpa"],
                    internship["capacity"],
                    internship["start_date"] or "-"
                )
            )

    def add_company(self):

        window = tk.Toplevel(self.root)
        window.title("Add Company")
        window.geometry("400x300")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="Company Name"
        ).pack(pady=10)

        name_entry = tk.Entry(window, width=35)
        name_entry.pack()

        tk.Label(
            window,
            text="Company Email"
        ).pack(pady=10)

        email_entry = tk.Entry(window, width=35)
        email_entry.pack()

        def save():

            success, message = create_company(
                self.admin_id,
                name_entry.get(),
                email_entry.get()
            )

            if success:
                messagebox.showinfo(
                    "Success", message, parent=window
                )
                window.destroy()
                self.refresh_data()

            else:
                messagebox.showerror(
                    "Error", message, parent=window
                )

        tk.Button(
            window,
            text="Save Company",
            command=save,
            bg="#1E3A8A",
            fg="white",
            width=20
        ).pack(pady=25)

    def add_internship(self):
        self.internship_form()

    def edit_selected(self):

        selected = self.internships_tree.selection()

        if not selected:
            messagebox.showwarning(
                "Warning",
                "Please select an internship."
            )
            return

        values = self.internships_tree.item(
            selected[0],
            "values"
        )

        internship_id = int(values[0])

        self.internship_form(
            self.internships[internship_id]
        )

    def internship_form(self, internship=None):

        if not self.companies:
            messagebox.showwarning(
                "Warning",
                "Please add a company first."
            )
            return

        window = tk.Toplevel(self.root)

        window.title(
            "Edit Internship" if internship
            else "Add Internship"
        )

        window.geometry("450x650")
        window.transient(self.root)
        window.grab_set()

        company_map = {
            f"{c['company_id']} - {c['company_name']}":
            c["company_id"]
            for c in self.companies
        }

        tk.Label(
            window,
            text="Company"
        ).pack(pady=5)

        company_box = ttk.Combobox(
            window,
            values=list(company_map.keys()),
            state="readonly",
            width=35
        )
        company_box.pack(pady=5)
        company_box.current(0)

        fields = [
            ("Internship Title", "title"),
            ("Minimum GPA", "min_gpa"),
            ("Available Seats", "capacity"),
            ("Start Date (YYYY-MM-DD)", "start_date"),
            ("Description", "description")
        ]

        entries = {}

        for label, key in fields:

            tk.Label(
                window,
                text=label
            ).pack(pady=5)

            entry = tk.Entry(
                window,
                width=38
            )

            entry.pack(pady=5)
            entries[key] = entry

            if internship:
                value = internship.get(key)

                if value is not None:
                    entry.insert(0, str(value))

        if internship:

            for name, company_id in company_map.items():

                if company_id == internship["company_id"]:
                    company_box.set(name)
                    break

        def save():

            company_id = company_map[company_box.get()]

            title = entries["title"].get()
            min_gpa = entries["min_gpa"].get()
            capacity = entries["capacity"].get()
            start_date = entries["start_date"].get()
            description = entries["description"].get()

            try:
                date.fromisoformat(start_date)

            except ValueError:
                messagebox.showerror(
                    "Error",
                    "Use date format YYYY-MM-DD.",
                    parent=window
                )
                return

            if internship:

                success, message = edit_internship(
                    self.admin_id,
                    internship["internship_id"],
                    company_id,
                    title,
                    min_gpa,
                    capacity,
                    start_date,
                    description
                )

            else:

                success, message = create_internship(
                    self.admin_id,
                    company_id,
                    title,
                    min_gpa,
                    capacity,
                    start_date,
                    description
                )

            if success:

                messagebox.showinfo(
                    "Success", message, parent=window
                )

                window.destroy()
                self.refresh_data()

            else:

                messagebox.showerror(
                    "Error", message, parent=window
                )

        tk.Button(
            window,
            text="Save Internship",
            command=save,
            bg="#1E3A8A",
            fg="white",
            width=20
        ).pack(pady=20)

    def open_applications(self):

        from presentation.applications_screen import (
            ApplicationsScreen
        )

        ApplicationsScreen(self.root, self.user)

    def logout(self):

        from presentation.login_screen import LoginScreen

        LoginScreen(self.root)
