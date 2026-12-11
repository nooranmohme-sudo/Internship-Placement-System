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
        ttk.Button(actions, text="Refresh Reports", command=self.refresh).pack(side="left")
        self.export_button = ttk.Button(actions, text="Export Seat Report to CSV", command=self.export_seats,
                                        state="disabled")
        self.export_button.pack(side="left", padx=6)
        self.statuses = make_table(self, "Applications by Status", (
            ("count", "Applications"), ("status", "Application Status")
        ))
        self.statuses.configure(height=3)
        self.seats = make_table(self, "Seats by Internship", (
            ("remaining", "Remaining"), ("accepted", "Accepted"), ("capacity", "Total Seats"),
            ("company", "Company"), ("title", "Internship"), ("id", "Internship ID")
        ))
        self.seats.column("id", width=75, stretch=False)

    def refresh(self):
        try:
            counts, offers = placements.admin_reports()
        except sqlite3.Error:
            self.export_button.configure(state="disabled")
            self.message.config(text="Could not load reports. Click Refresh Reports to try again.")
            return

        self.statuses.delete(*self.statuses.get_children())
        for status, count in counts.items():
            self.statuses.insert("", "end", values=(count, status))
        self.seats.delete(*self.seats.get_children())
        for offer_id, title, company, capacity, accepted, remaining in offers:
            if capacity is None:
                capacity = remaining = "Not specified"
            self.seats.insert("", "end", iid=str(offer_id),
                              values=(remaining, accepted, capacity, company, title, offer_id))
        self.message.config(text="" if offers else "No internships registered.")
        self.export_button.configure(state="normal")

    def export_seats(self):
        filename = filedialog.asksaveasfilename(
            parent=self, title="Save Seat Report", initialfile="seat-report.csv",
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
            self.message.config(text="Could not save the report. Choose a writable folder and close the file.")
            return
        self.message.config(text="Seat report saved to " + target.name)
