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
        ttk.Button(header, text="تسجيل الخروج", command=logout).pack(side="left")
        tk.Label(
            header, text="صفحة المسؤول", bg="white", fg="#18344b",
            font=("Arial", 20, "bold")
        ).pack(side="right")
        tk.Label(parent, text=email, bg="white").pack(anchor="e")

        self.message = tk.Label(parent, text="", bg="white", fg="#20577a")
        self.message.pack(side="bottom", anchor="e", pady=4)
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        parent = ttk.Frame(notebook, padding=8)
        notebook.add(parent, text="طلبات الطلاب")
        self.catalog = CatalogTabs(notebook, self.message)
        self.reports = ReportsPage(notebook, self.message)
        notebook.add(self.reports, text="التقارير والإحصائيات")

        filters = ttk.Frame(parent)
        filters.pack(fill="x")
        ttk.Label(filters, text="اسم الطالب أو الإيميل").pack(side="right")
        self.search_text = tk.StringVar(master=filters)
        ttk.Entry(filters, textvariable=self.search_text, justify="right", width=26).pack(side="right", padx=6)
        ttk.Label(filters, text="حالة الطلب").pack(side="right")
        self.status_filter = ttk.Combobox(filters, state="readonly", width=14,
                                         values=("كل الحالات",) + placements.APPLICATION_STATUSES)
        self.status_filter.current(0)
        self.status_filter.pack(side="right", padx=6)
        ttk.Button(filters, text="مسح البحث والفلتر", command=self.clear_filters).pack(side="left")

        self.requests = make_table(parent, "طلبات الطلاب", (
            ("internship_id", "رقم الفرصة"), ("status", "الحالة"), ("company", "الشركة"),
            ("title", "التدريب"), ("email", "بريد الطالب"), ("supervisor", "المشرف المعيّن"),
            ("name", "اسم الطالب"), ("gpa", "المعدل")
        ))
        self.requests.column("internship_id", width=70, stretch=False)
        self.requests.column("email", width=195)
        self.requests.column("supervisor", width=195)
        self.requests.column("status", width=85)
        self.requests.column("gpa", width=60)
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
        if status == "كل الحالات":
            status = ""
        try:
            rows = placements.all_applications(search, status)
        except sqlite3.Error:
            self.message.config(text="تعذّر تحميل الطلبات. حاول التحديث مرة أخرى.")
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
                notice = "لا توجد طلبات مطابقة للبحث والفلتر."
            else:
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
            saved = services.decide_application(email, internship_id, decision)
        except services.ValidationError as error:
            self.refresh(str(error))
            return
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
