import sqlite3
from tkinter import ttk

from data import placements
from pages.tables import make_table


class ReportsPage(ttk.Frame):
    def __init__(self, parent, message):
        super().__init__(parent, padding=8)
        self.message = message
        ttk.Button(self, text="تحديث التقارير", command=self.refresh).pack(anchor="e")
        self.statuses = make_table(self, "عدد الطلبات حسب الحالة", (
            ("count", "عدد الطلبات"), ("status", "حالة الطلب")
        ))
        self.statuses.configure(height=3)
        self.seats = make_table(self, "المقاعد لكل فرصة تدريب", (
            ("remaining", "المتبقي"), ("accepted", "المقبولون"), ("capacity", "إجمالي المقاعد"),
            ("company", "الشركة"), ("title", "التدريب"), ("id", "رقم الفرصة")
        ))
        self.seats.column("id", width=75, stretch=False)

    def refresh(self):
        try:
            counts, offers = placements.admin_reports()
        except sqlite3.Error:
            self.message.config(text="تعذّر تحميل التقارير. اضغط تحديث التقارير للمحاولة مرة أخرى.")
            return

        self.statuses.delete(*self.statuses.get_children())
        for status, count in counts.items():
            self.statuses.insert("", "end", values=(count, status))
        self.seats.delete(*self.seats.get_children())
        for offer_id, title, company, capacity, accepted, remaining in offers:
            if capacity is None:
                capacity = remaining = "غير محدد"
            self.seats.insert("", "end", iid=str(offer_id),
                              values=(remaining, accepted, capacity, company, title, offer_id))
        self.message.config(text="" if offers else "لا توجد فرص تدريب مسجلة.")
