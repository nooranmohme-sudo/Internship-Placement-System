import sqlite3
import tkinter as tk
from tkinter import ttk

from data import placements
from data.accounts import supervisor_emails
from pages.tables import make_table


class AdminPage:
    def __init__(self, parent, email, logout):
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="تسجيل الخروج", command=logout).pack(side="left")
        tk.Label(
            header, text="صفحة المسؤول", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="right")
        tk.Label(parent, text=email, bg="white").pack(anchor="e")

        form = ttk.LabelFrame(parent, text="إضافة فرصة تدريب", padding=10)
        form.pack(fill="x", pady=(10, 0))
        self.fields = {}
        for column, (key, label) in enumerate((
            ("weeks", "المدة بالأسابيع"), ("company", "اسم الشركة"), ("title", "اسم التدريب")
        )):
            form.columnconfigure(column, weight=1)
            ttk.Label(form, text=label).grid(row=0, column=column, sticky="e", padx=4)
            entry = ttk.Entry(form, width=14, justify="right")
            entry.grid(row=1, column=column, sticky="ew", padx=4, pady=4)
            self.fields[key] = entry
        ttk.Button(form, text="إضافة الفرصة", command=self.add_offer).grid(
            row=2, column=2, sticky="e", padx=4
        )

        self.requests = make_table(parent, "طلبات الطلاب", (
            ("internship_id", "رقم الفرصة"), ("status", "الحالة"), ("company", "الشركة"),
            ("title", "التدريب"), ("email", "بريد الطالب"), ("supervisor", "المشرف المعيّن")
        ))
        self.requests.column("internship_id", width=70, stretch=False)
        self.requests.column("email", width=195)
        self.requests.column("supervisor", width=195)
        self.requests.column("status", width=85)
        actions = tk.Frame(parent, bg="white")
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="قبول الطلب", command=lambda: self.decide("مقبول")).pack(side="right")
        ttk.Button(actions, text="رفض الطلب", command=lambda: self.decide("مرفوض")).pack(side="right", padx=6)
        ttk.Button(actions, text="تحديث الطلبات", command=self.refresh).pack(side="left")
        assignment = tk.Frame(parent, bg="white")
        assignment.pack(fill="x", pady=(8, 0))
        ttk.Label(assignment, text="مشرف الطلب المقبول").pack(side="right")
        supervisors = supervisor_emails()
        self.supervisor = ttk.Combobox(assignment, values=supervisors, state="readonly", width=28)
        self.supervisor.pack(side="right", padx=6)
        if len(supervisors) == 1:
            self.supervisor.current(0)
        ttk.Button(assignment, text="تعيين المشرف", command=self.assign).pack(side="right")
        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="e", pady=4)
        self.refresh()

    def add_offer(self):
        try:
            placements.add_internship(
                self.fields["title"].get(), self.fields["company"].get(), self.fields["weeks"].get()
            )
        except ValueError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="تعذّر حفظ الفرصة. حاول مرة أخرى.")
            return
        for entry in self.fields.values():
            entry.delete(0, tk.END)
        self.message.config(text="تمت إضافة الفرصة وأصبحت متاحة للطلاب.")

    def refresh(self, notice=""):
        try:
            rows = placements.all_applications()
        except sqlite3.Error:
            self.message.config(text="تعذّر تحميل الطلبات. حاول التحديث مرة أخرى.")
            return
        selected = self.requests.selection()
        self.requests.delete(*self.requests.get_children())
        for row in rows:
            internship_id, _, _, _, email, _ = row
            request_id = f"{internship_id}:{email}"
            self.requests.insert("", "end", iid=request_id, values=row)
        if selected and self.requests.exists(selected[0]):
            self.requests.selection_set(selected[0])
            self.requests.see(selected[0])
        if not rows and not notice:
            notice = "لا توجد طلبات من الطلاب حتى الآن."
        self.message.config(text=notice)

    def decide(self, decision):
        selected = self.requests.selection()
        if not selected:
            self.message.config(text="اختَر طلبًا من الجدول أولًا.")
            return
        email = self.requests.set(selected[0], "email")
        internship_id = self.requests.set(selected[0], "internship_id")
        try:
            saved = placements.decide_application(email, internship_id, decision)
        except sqlite3.Error:
            self.message.config(text="تعذّر حفظ القرار. حاول مرة أخرى.")
            return
        if saved:
            self.refresh("تم حفظ القرار. حالة الطلب الآن " + decision + ".")
        else:
            self.refresh("هذا الطلب لم يعد قيد المراجعة.")

    def assign(self):
        selected = self.requests.selection()
        if not selected:
            self.message.config(text="اختَر طلبًا مقبولًا من الجدول.")
            return
        email = self.requests.set(selected[0], "email")
        internship_id = self.requests.set(selected[0], "internship_id")
        try:
            assigned = placements.assign_supervisor(email, internship_id, self.supervisor.get())
        except ValueError as error:
            self.message.config(text=str(error))
            return
        except sqlite3.Error:
            self.message.config(text="تعذّر حفظ تعيين المشرف. حاول مرة أخرى.")
            return
        if assigned:
            self.refresh("تم تعيين المشرف للطلب.")
        else:
            self.refresh("يمكن تعيين مشرف للطلب المقبول فقط.")
