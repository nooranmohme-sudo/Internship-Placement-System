import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from business_logic import services
from data import catalog, placements
from pages.tables import make_table


class StudentPage:
    def __init__(self, parent, email, logout):
        self.email = email

        header = tk.Frame(parent, bg="white")
        header.pack(fill="x")
        ttk.Button(header, text="تسجيل الخروج", command=logout).pack(side="left")
        tk.Label(
            header, text="صفحة الطالب", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="right")
        self.profile = tk.Label(parent, text=email, bg="white")
        self.profile.pack(anchor="e")

        self.offers = make_table(parent, "فرص التدريب المتاحة", (
            ("seats", "المقاعد المتاحة"), ("min_gpa", "أقل معدل"), ("weeks", "الأسابيع"),
            ("company", "الشركة"), ("title", "التدريب")
        ))
        self.offers.column("seats", width=95)
        self.offers.column("min_gpa", width=85)
        self.offers.column("weeks", width=75)
        actions = tk.Frame(parent, bg="white")
        actions.pack(fill="x", pady=4)
        ttk.Button(actions, text="قدّم على الفرصة المحددة", command=self.apply).pack(side="right")
        ttk.Button(actions, text="تفاصيل الفرصة", command=self.details).pack(side="right", padx=6)
        ttk.Button(actions, text="تحديث", command=self.refresh).pack(side="left")
        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(anchor="e")
        self.applications = make_table(parent, "طلباتي", (
            ("grade", "الدرجة من 100"), ("training", "حالة التدريب"),
            ("status", "حالة الطلب"), ("company", "الشركة"), ("title", "التدريب")
        ))
        self.applications.column("grade", width=90)
        self.applications.column("status", width=95)
        self.applications.column("training", width=105)
        self.last_applications = []
        self.refresh()
        self.timer = self.applications.after(3000, self.check_decisions)
        self.applications.bind("<Destroy>", self.stop_checking)

    def load_applications(self):
        rows = placements.student_applications(self.email)
        if rows != self.last_applications:
            self.applications.delete(*self.applications.get_children())
            for title, company, status, training, grade in rows:
                self.applications.insert("", "end", values=(
                    "—" if grade is None else grade, training if status == "مقبول" else "—",
                    status, company, title
                ))
            self.last_applications = rows

    def check_decisions(self):
        try:
            self.load_applications()
        except sqlite3.Error:
            # The next automatic check retries if the database is busy.
            pass
        self.timer = self.applications.after(3000, self.check_decisions)

    def stop_checking(self, event):
        self.applications.after_cancel(self.timer)

    def refresh(self, notice=""):
        try:
            offers = catalog.list_offers(self.email)
            profiles = catalog.student_profiles(self.email)
            self.load_applications()
        except sqlite3.Error:
            self.message.config(text="تعذّر تحميل البيانات. اضغط تحديث للمحاولة مرة أخرى.")
            return

        if profiles:
            email, name, gpa = profiles[0]
            self.profile.config(text=f"{name or 'الاسم غير مسجّل'}  |  {email}  |  المعدل: {gpa if gpa is not None else 'غير مسجّل'}")
        self.offers.delete(*self.offers.get_children())
        self.offer_rows = {str(row["id"]): row for row in offers}
        for key, row in self.offer_rows.items():
            self.offers.insert("", "end", iid=key, values=(
                "—" if row["available_seats"] is None else row["available_seats"],
                "—" if row["min_gpa"] is None else row["min_gpa"], row["weeks"], row["company"], row["title"]
            ))

        if not notice and not offers:
            notice = "لا توجد فرص أخرى متاحة للتقديم حاليًا."
        self.message.config(text=notice)

    def details(self):
        selected = self.offers.selection()
        if not selected:
            self.message.config(text="اختَر فرصة من الجدول الأول.")
            return
        row = self.offer_rows[selected[0]]
        messagebox.showinfo(row["title"], "\n".join((
            row["company"], row["description"] or "لم يُسجّل وصف للتدريب.",
            "تاريخ البداية: " + (row["start_date"] or "غير محدد")
        )), parent=self.offers.winfo_toplevel())

    def apply(self):
        selected = self.offers.selection()
        if not selected:
            self.message.config(text="اختَر فرصة من الجدول الأول.")
            return
        try:
            submitted = services.submit_application(self.email, int(selected[0]))
        except services.ValidationError as error:
            self.refresh(str(error))
            return
        except sqlite3.Error:
            self.message.config(text="تعذّر حفظ الطلب. حاول مرة أخرى.")
            return
        if submitted:
            self.refresh("تم تقديم طلبك. تقدر تتابع حالته في جدول طلباتي.")
        else:
            self.refresh("الفرصة لم تعد متاحة للتقديم.")
