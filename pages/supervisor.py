import sqlite3
import tkinter as tk
from tkinter import ttk

from data import placements
from pages.tables import make_table


class SupervisorPage:
    def __init__(self, parent, email, logout):
        self.email = email
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="Sign Out", command=logout).pack(side="right")
        tk.Label(
            header, text="Supervisor Dashboard", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="left")
        tk.Label(parent, text=email, bg="white").pack(anchor="w")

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

        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="w", pady=4)
        self.refresh()

    def refresh(self, notice=""):
        try:
            rows = placements.assigned_students(self.email)
        except sqlite3.Error:
            self.message.config(text="Could not load students. Click Refresh to try again.")
            return
        self.students.delete(*self.students.get_children())
        for internship_id, grade, training, company, title, email, name in rows:
            self.students.insert("", "end", values=(
                internship_id, "" if grade is None else grade, training, company, title, email, name
            ))
        self.load_selection()
        if not rows and not notice:
            notice = "You have no assigned students yet."
        self.message.config(text=notice)

    def load_selection(self, event=None):
        self.grade.delete(0, tk.END)
        selected = self.students.selection()
        if selected:
            self.training.set(self.students.set(selected[0], "training"))
            self.grade.insert(0, self.students.set(selected[0], "grade"))
        else:
            self.training.set("")

    def save(self):
        selected = self.students.selection()
        if not selected:
            self.message.config(text="Select a student placement first.")
            return
        student = self.students.set(selected[0], "email")
        internship_id = self.students.set(selected[0], "internship_id")
        previous_evaluation = (
            self.students.set(selected[0], "training"),
            self.students.set(selected[0], "grade") or None,
        )
        try:
            saved = placements.save_evaluation(
                self.email, student, internship_id, self.training.get(), self.grade.get(),
                previous_evaluation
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
