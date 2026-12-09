import csv
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import filedialog, ttk

from data import placements
from pages.tables import make_table


class ReportsPage(ttk.Frame):
    def __init__(self, parent, message):
        super().__init__(parent, padding=8)
        self.message = message
        actions = ttk.Frame(self)
        actions.pack(fill="x")
        ttk.Button(actions, text="تحديث التقارير", command=self.refresh).pack(side="right")
        self.export_button = ttk.Button(actions, text="حفظ تقرير المقاعد CSV", command=self.export_seats,
                                        state="disabled")
        self.export_button.pack(side="right", padx=6)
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
            self.export_button.configure(state="disabled")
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
        self.export_button.configure(state="normal")

    def export_seats(self):
        filename = filedialog.asksaveasfilename(
            parent=self, title="حفظ تقرير المقاعد", initialfile="تقرير المقاعد.csv",
            defaultextension=".csv", filetypes=[("CSV", "*.csv")]
        )
        if not filename:
            return

        target = Path(filename)
        columns = self.seats["columns"]
        try:
            # Finish writing before replacing a previously saved report.
            with TemporaryDirectory(dir=target.parent) as folder:
                temporary = Path(folder) / "seats.csv"
                with temporary.open("w", encoding="utf-8-sig", newline="") as output:
                    writer = csv.writer(output)
                    writer.writerow([self.seats.heading(col, "text") for col in columns])
                    for row in self.seats.get_children():
                        writer.writerow([self.seats.set(row, col) for col in columns])
                temporary.replace(target)
        except OSError:
            self.message.config(text="تعذّر حفظ التقرير. اختَر مكانًا متاحًا وتأكد إن الملف مغلق.")
            return
        self.message.config(text="تم حفظ تقرير المقاعد في " + target.name)
