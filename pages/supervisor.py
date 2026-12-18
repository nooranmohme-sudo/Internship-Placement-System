import sqlite3
import tkinter as tk
from tkinter import ttk

from data import placements
from pages.tables import clear_table, make_dashboard_header, make_table, selected_row


class SupervisorPage:
    def __init__(self, parent, email, logout):
        self.email = email
        make_dashboard_header(parent, "Supervisor Dashboard", email, logout)
        self.build_student_table(parent)
        self.build_evaluation_form(parent)

        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="w", pady=4)
        self.refresh()

    def build_student_table(self, parent):
        self.students = make_table(parent, "My Assigned Students", (
            ("internship_id", "Internship ID"), ("grade", "Grade / 100"),
            ("training", "Training Status"), ("company", "Company"),
            ("title", "Internship"), ("email", "Student Email"), ("name", "Student Name")
        ))
        self.students.column("internship_id", width=70, stretch=False)
        self.students.column("grade", width=95)
        self.students.column("training", width=100)
        self.students.column("email", width=185)
        self.students.bind("<<TreeviewSelect>>", self.load_selection)

    def build_evaluation_form(self, parent):
        form = ttk.LabelFrame(parent, text="Selected Internship Evaluation", padding=10)
        form.pack(fill="x", pady=(10, 0))

        ttk.Label(form, text="Training Status").pack(side="left")
        self.training = ttk.Combobox(form, state="readonly", values=placements.TRAINING_STATES, width=12)
        self.training.pack(side="left", padx=6)

        ttk.Label(form, text="Grade / 100").pack(side="left")
        self.grade = ttk.Entry(form, width=8, justify="left")
        self.grade.pack(side="left", padx=6)

        ttk.Button(form, text="Save Evaluation", command=self.save).pack(side="left")
        ttk.Button(form, text="Refresh List", command=self.refresh).pack(side="right")

    def refresh(self, notice=""):
        try:
            rows = placements.assigned_students(self.email)
        except sqlite3.Error:
            self.message.config(text="Could not load students. Click Refresh to try again.")
            return
        clear_table(self.students)
        for internship_id, grade, training, company, title, email, name in rows:
            # Zero is a real grade. Only a missing grade should appear blank.
            if grade is None:
                grade = ""
            values = (internship_id, grade, training, company, title, email, name)
            self.students.insert("", "end", values=values)

        self.load_selection()
        if not rows and not notice:
            notice = "You have no assigned students yet."
        self.message.config(text=notice)

    def load_selection(self, event=None):
        self.grade.delete(0, tk.END)
        row = selected_row(self.students)
        if row is None:
            self.training.set("")
            return

        status = self.students.set(row, "training")
        grade = self.students.set(row, "grade")
        self.training.set(status)
        self.grade.insert(0, grade)

    def save(self):
        row = selected_row(self.students)
        if row is None:
            self.message.config(text="Select a student placement first.")
            return

        student = self.students.set(row, "email")
        internship_id = self.students.set(row, "internship_id")

        # The table holds the previous values. The form holds the supervisor's edits.
        old_status = self.students.set(row, "training")
        old_grade = self.students.set(row, "grade")
        if old_grade == "":
            old_grade = None
        previous_evaluation = (old_status, old_grade)
        new_status = self.training.get()
        new_grade = self.grade.get()

        try:
            saved = placements.save_evaluation(
                self.email, student, internship_id, new_status, new_grade, previous_evaluation
            )
        except ValueError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="Could not save the evaluation. Please try again.")
            return
        if saved:
            self.refresh("Evaluation saved.")
        else:
            self.refresh("This placement has changed. Review the latest evaluation and save again.")
