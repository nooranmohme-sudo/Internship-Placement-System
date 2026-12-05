
import tkinter as tk
from tkinter import ttk, messagebox

from business_logic.services import (
    view_available_internships,
    view_student_applications,
    apply_internship
)


class StudentScreen:

    def __init__(self, root, user):
        self.root = root
        self.user = user
        self.student_id = user["user_id"]

        self.root.title("Student Dashboard")
        self.root.geometry("1100x750")
        self.root.configure(bg="#F1F5F9")

        self.build_screen()
        self.refresh_data()

    def build_screen(self):

        for widget in self.root.winfo_children():
            widget.destroy()

        # Header
        header = tk.Frame(
            self.root,
            bg="#1E3A8A",
            height=70
        )
        header.pack(fill="x")

        tk.Label(
            header,
            text="Student Dashboard",
            font=("Arial", 22, "bold"),
            bg="#1E3A8A",
            fg="white"
        ).pack(side="left", padx=25, pady=20)

        tk.Button(
            header,
            text="Logout",
            command=self.logout,
            bg="white",
            fg="#1E3A8A",
            width=12
        ).pack(side="right", padx=25)

        # Student Information
        info = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )
        info.pack(fill="x", padx=25, pady=15)

        tk.Label(
            info,
            text=f"Welcome, {self.user['full_name']}!",
            font=("Arial", 20, "bold"),
            bg="#F1F5F9",
            fg="#1E3A8A"
        ).pack(anchor="w")

        tk.Label(
            info,
            text=f"Your GPA: {self.user['gpa']}",
            font=("Arial", 14),
            bg="#F1F5F9"
        ).pack(anchor="w", pady=5)

        # Available Internships
        available_frame = tk.LabelFrame(
            self.root,
            text="Available Internships",
            font=("Arial", 14, "bold"),
            bg="white",
            padx=10,
            pady=10
        )

        available_frame.pack(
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
            available_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=7
        )

        widths = (50, 160, 230, 90, 80, 120)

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

        buttons = tk.Frame(
            available_frame,
            bg="white"
        )
        buttons.pack(pady=10)

        tk.Button(
            buttons,
            text="Apply for Internship",
            command=self.apply,
            bg="#1E3A8A",
            fg="white",
            width=22
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="View Details",
            command=self.view_details,
            width=15
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="Refresh",
            command=self.refresh_data,
            width=12
        ).pack(side="left", padx=5)

        # My Applications
        applications_frame = tk.LabelFrame(
            self.root,
            text="My Applications",
            font=("Arial", 14, "bold"),
            bg="white",
            padx=10,
            pady=10
        )

        applications_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        app_columns = (
            "ID",
            "Company",
            "Internship",
            "Status",
            "Training Status",
            "Grade"
        )

        self.applications_tree = ttk.Treeview(
            applications_frame,
            columns=app_columns,
            show="headings",
            height=6
        )

        app_widths = (50, 150, 200, 100, 130, 70)

        for column, width in zip(
            app_columns, app_widths
        ):
            self.applications_tree.heading(
                column,
                text=column
            )
            self.applications_tree.column(
                column,
                width=width,
                anchor="center"
            )

        self.applications_tree.pack(
            fill="both",
            expand=True
        )

        self.applications_tree.tag_configure(
            "Accepted",
            foreground="#15803D"
        )

        self.applications_tree.tag_configure(
            "Rejected",
            foreground="#B91C1C"
        )

        self.applications_tree.tag_configure(
            "Pending",
            foreground="#B45309"
        )

    def load_internships(self):

        self.internship_data = {}

        for item in self.internships_tree.get_children():
            self.internships_tree.delete(item)

        internships = view_available_internships()

        for internship in internships:

            internship_id = internship["internship_id"]

            self.internship_data[internship_id] = dict(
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

    def load_applications(self):

        for item in self.applications_tree.get_children():
            self.applications_tree.delete(item)

        applications = view_student_applications(
            self.student_id
        )

        for application in applications:

            grade = application["grade"]

            if grade is None:
                grade = "-"

            self.applications_tree.insert(
                "",
                "end",
                values=(
                    application["application_id"],
                    application["company_name"],
                    application["title"],
                    application["status"],
                    application["training_status"],
                    grade
                ),
                tags=(application["status"],)
            )

    def get_selected_internship(self):

        selected = self.internships_tree.selection()

        if not selected:
            messagebox.showwarning(
                "Warning",
                "Please select an internship first."
            )
            return None

        values = self.internships_tree.item(
            selected[0],
            "values"
        )

        return int(values[0])

    def view_details(self):

        internship_id = self.get_selected_internship()

        if internship_id is None:
            return

        internship = self.internship_data[internship_id]

        description = (
            internship["description"]
            or "No description available."
        )

        messagebox.showinfo(
            internship["title"],
            f"Company: {internship['company_name']}\n\n"
            f"Description: {description}\n\n"
            f"Minimum GPA: {internship['min_gpa']}\n"
            f"Available Seats: {internship['capacity']}\n"
            f"Start Date: {internship['start_date'] or '-'}"
        )

    def apply(self):

        internship_id = self.get_selected_internship()

        if internship_id is None:
            return

        confirm = messagebox.askyesno(
            "Confirm Application",
            "Do you want to apply for this internship?"
        )

        if not confirm:
            return

        success, message = apply_internship(
            self.student_id,
            internship_id
        )

        if success:
            messagebox.showinfo("Success", message)
        else:
            messagebox.showerror("Error", message)

        self.refresh_data()

    def refresh_data(self):
        self.load_internships()
        self.load_applications()

    def logout(self):

        from presentation.login_screen import LoginScreen

        LoginScreen(self.root)

