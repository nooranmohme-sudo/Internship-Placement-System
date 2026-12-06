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
        ttk.Button(header, text="تسجيل الخروج", command=logout).pack(side="left")
        tk.Label(
            header, text="صفحة المشرف", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="right")
        tk.Label(parent, text=email, bg="white").pack(anchor="e")

        self.students = make_table(parent, "الطلاب المعيّنون لي", (
            ("internship_id", "رقم الفرصة"), ("grade", "الدرجة من 100"),
            ("training", "حالة التدريب"), ("company", "الشركة"),
            ("title", "التدريب"), ("email", "بريد الطالب"), ("name", "اسم الطالب")
        ))
        self.students.column("internship_id", width=70, stretch=False)
        self.students.column("grade", width=95)
        self.students.column("training", width=100)
        self.students.column("email", width=185)
        self.students.bind("<<TreeviewSelect>>", self.load_selection)

        form = ttk.LabelFrame(parent, text="تقييم التدريب المحدد", padding=10)
        form.pack(fill="x", pady=(10, 0))
        ttk.Label(form, text="حالة التدريب").pack(side="right")
        self.training = ttk.Combobox(form, state="readonly", values=placements.TRAINING_STATES, width=12)
        self.training.pack(side="right", padx=6)
        ttk.Label(form, text="الدرجة من 100").pack(side="right")
        self.grade = ttk.Entry(form, width=8, justify="right")
        self.grade.pack(side="right", padx=6)
        ttk.Button(form, text="حفظ التقييم", command=self.save).pack(side="right")
        ttk.Button(form, text="تحديث القائمة", command=self.refresh).pack(side="left")

        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="e", pady=4)
        self.refresh()

    def refresh(self, notice=""):
        try:
            rows = placements.assigned_students(self.email)
        except sqlite3.Error:
            self.message.config(text="تعذّر تحميل الطلاب. حاول التحديث مرة أخرى.")
            return
        self.students.delete(*self.students.get_children())
        for internship_id, grade, training, company, title, email, name in rows:
            self.students.insert("", "end", values=(
                internship_id, "" if grade is None else grade, training, company, title, email, name
            ))
        self.load_selection()
        if not rows and not notice:
            notice = "لا يوجد طلاب معيّنون لك حاليًا."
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
            self.message.config(text="اختَر تدريب الطالب من الجدول أولًا.")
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
            self.message.config(text="تعذّر حفظ التقييم. حاول مرة أخرى.")
            return
        if saved:
            self.refresh("تم حفظ التقييم.")
        else:
            self.refresh("تغيّر التقييم أو تعيين المشرف. راجع أحدث بيانات التدريب ثم أعد الحفظ.")
