
import tkinter as tk
from tkinter import ttk, messagebox

from business_logic.services import (
    view_supervisor_students,
    save_evaluation
)


class SupervisorScreen:

    def __init__(self, root, user):

        self.root = root
        self.user = user
        self.supervisor_id = user["user_id"]

        self.root.title("Supervisor Dashboard")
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
            bg="#1E3A8A"
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="Supervisor Dashboard",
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

        # Statistics

        stats = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )

        stats.pack(fill="x", padx=25, pady=10)

        self.stats_labels = {}

        for title in [
            "Assigned Students",
            "In Progress",
            "Completed"
        ]:

            card = tk.Frame(
                stats,
                bg="white",
                padx=25,
                pady=15
            )

            card.pack(
                side="left",
                expand=True,
                fill="both",
                padx=5
            )

            tk.Label(
                card,
                text=title,
                font=("Arial", 13),
                bg="white"
            ).pack()

            label = tk.Label(
                card,
                text="0",
                font=("Arial", 25, "bold"),
                bg="white",
                fg="#1E3A8A"
            )

            label.pack()

            self.stats_labels[title] = label

        # Students Table

        table_frame = tk.LabelFrame(
            self.root,
            text="Assigned Students",
            font=("Arial", 14, "bold"),
            bg="white",
            padx=10,
            pady=10
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=15
        )

        columns = (
            "ID",
            "Student",
            "GPA",
            "Company",
            "Internship",
            "Training Status",
            "Grade"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        widths = (
            50, 160, 70, 150,
            200, 140, 70
        )

        for column, width in zip(columns, widths):

            self.tree.heading(
                column,
                text=column
            )

            self.tree.column(
                column,
                width=width,
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.tree.tag_configure(
            "Completed",
            foreground="#15803D"
        )

        self.tree.tag_configure(
            "In Progress",
            foreground="#B45309"
        )

        self.tree.tag_configure(
            "Not Started",
            foreground="#64748B"
        )

        # Action Buttons

        buttons = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )

        buttons.pack(pady=20)

        tk.Button(
            buttons,
            text="Update Evaluation",
            command=self.update_evaluation,
            bg="#1E3A8A",
            fg="white",
            width=22,
            pady=8
        ).pack(side="left", padx=10)

        tk.Button(
            buttons,
            text="Refresh",
            command=self.refresh_data,
            width=15,
            pady=8
        ).pack(side="left", padx=10)

    def refresh_data(self):

        self.students = {}

        for item in self.tree.get_children():
            self.tree.delete(item)

        students = view_supervisor_students(
            self.supervisor_id
        )

        in_progress = 0
        completed = 0

        for student in students:

            app_id = student["application_id"]

            self.students[app_id] = dict(student)

            status = student["training_status"]

            if status == "In Progress":
                in_progress += 1

            elif status == "Completed":
                completed += 1

            grade = student["grade"]

            if grade is None:
                grade = "-"

            self.tree.insert(
                "",
                "end",
                values=(
                    app_id,
                    student["full_name"],
                    student["gpa"],
                    student["company_name"],
                    student["title"],
                    status,
                    grade
                ),
                tags=(status,)
            )

        self.stats_labels[
            "Assigned Students"
        ].configure(text=str(len(students)))

        self.stats_labels[
            "In Progress"
        ].configure(text=str(in_progress))

        self.stats_labels[
            "Completed"
        ].configure(text=str(completed))

    def get_selected_student(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "Warning",
                "Please select a student."
            )

            return None

        values = self.tree.item(
            selected[0],
            "values"
        )

        return int(values[0])

    def update_evaluation(self):

        app_id = self.get_selected_student()

        if app_id is None:
            return

        student = self.students[app_id]

        window = tk.Toplevel(self.root)

        window.title("Update Evaluation")
        window.geometry("450x400")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="Student Evaluation",
            font=("Arial", 18, "bold"),
            fg="#1E3A8A"
        ).pack(pady=15)

        tk.Label(
            window,
            text=f"Student: {student['full_name']}",
            font=("Arial", 12)
        ).pack(pady=5)

        tk.Label(
            window,
            text=f"Internship: {student['title']}"
        ).pack(pady=5)

        tk.Label(
            window,
            text="Training Status"
        ).pack(pady=10)

        status_box = ttk.Combobox(
            window,
            values=[
                "Not Started",
                "In Progress",
                "Completed"
            ],
            state="readonly",
            width=30
        )

        status_box.pack()

        status_box.set(
            student["training_status"]
        )

        tk.Label(
            window,
            text="Grade (0 - 100)"
        ).pack(pady=10)

        grade_entry = tk.Entry(
            window,
            width=30
        )

        grade_entry.pack()

        if student["grade"] is not None:

            grade_entry.insert(
                0,
                str(student["grade"])
            )

        def save():

            success, message = save_evaluation(
                self.supervisor_id,
                app_id,
                grade_entry.get(),
                status_box.get()
            )

            if success:

                messagebox.showinfo(
                    "Success",
                    message,
                    parent=window
                )

                window.destroy()
                self.refresh_data()

            else:

                messagebox.showerror(
                    "Error",
                    message,
                    parent=window
                )

        tk.Button(
            window,
            text="Save Evaluation",
            command=save,
            bg="#1E3A8A",
            fg="white",
            width=20
        ).pack(pady=25)

    def logout(self):

        from presentation.login_screen import LoginScreen

        LoginScreen(self.root)

