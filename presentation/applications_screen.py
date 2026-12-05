
import tkinter as tk
from tkinter import ttk, messagebox

from business_logic.services import (
    view_all_applications,
    view_supervisors,
    accept_application,
    reject_application,
    assign_supervisor_to_student
)


class ApplicationsScreen:

    def __init__(self, root, user):

        self.root = root
        self.user = user
        self.admin_id = user["user_id"]

        self.root.title("Applications Management")
        self.root.geometry("1200x750")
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
            text="Applications Management",
            font=("Arial", 22, "bold"),
            bg="#1E3A8A",
            fg="white"
        ).pack(side="left", padx=25, pady=20)

        tk.Button(
            header,
            text="Back to Dashboard",
            command=self.go_back,
            width=20
        ).pack(side="right", padx=25)

        # Statistics

        stats = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )
        stats.pack(fill="x", padx=25, pady=15)

        self.stats_labels = {}

        colors = {
            "Pending": "#B45309",
            "Accepted": "#15803D",
            "Rejected": "#B91C1C"
        }

        for status, color in colors.items():

            card = tk.Frame(
                stats,
                bg="white",
                padx=30,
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
                text=status,
                font=("Arial", 13),
                bg="white"
            ).pack()

            label = tk.Label(
                card,
                text="0",
                font=("Arial", 25, "bold"),
                bg="white",
                fg=color
            )

            label.pack()

            self.stats_labels[status] = label

        # Filter

        filter_frame = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )

        filter_frame.pack(
            fill="x",
            padx=25,
            pady=10
        )

        tk.Label(
            filter_frame,
            text="Filter by Status:",
            bg="#F1F5F9"
        ).pack(side="left", padx=5)

        self.status_filter = ttk.Combobox(
            filter_frame,
            values=[
                "All",
                "Pending",
                "Accepted",
                "Rejected"
            ],
            state="readonly",
            width=20
        )

        self.status_filter.pack(side="left")
        self.status_filter.set("All")

        self.status_filter.bind(
            "<<ComboboxSelected>>",
            lambda event: self.refresh_data()
        )

        # Applications Table

        table_frame = tk.Frame(
            self.root,
            bg="white"
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        columns = (
            "ID",
            "Student",
            "GPA",
            "Company",
            "Internship",
            "Status",
            "Supervisor"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        widths = (
            50, 160, 70, 150,
            220, 110, 160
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

        for status, color in colors.items():

            self.tree.tag_configure(
                status,
                foreground=color
            )

        # Action Buttons

        buttons = tk.Frame(
            self.root,
            bg="#F1F5F9"
        )

        buttons.pack(pady=20)

        actions = [
            (
                "Accept",
                self.accept,
                "#15803D"
            ),
            (
                "Reject",
                self.reject,
                "#B91C1C"
            ),
            (
                "Assign Supervisor",
                self.assign_supervisor,
                "#1E3A8A"
            ),
            (
                "Refresh",
                self.refresh_data,
                "#64748B"
            )
        ]

        for text, command, color in actions:

            tk.Button(
                buttons,
                text=text,
                command=command,
                bg=color,
                fg="white",
                width=20,
                pady=8
            ).pack(side="left", padx=5)

    def refresh_data(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        applications = view_all_applications(
            self.admin_id
        )

        supervisors = view_supervisors(
            self.admin_id
        )

        supervisor_names = {
            supervisor["user_id"]:
            supervisor["full_name"]
            for supervisor in supervisors
        }

        counts = {
            "Pending": 0,
            "Accepted": 0,
            "Rejected": 0
        }

        selected_status = self.status_filter.get()

        for application in applications:

            status = application["status"]

            counts[status] += 1

            if (
                selected_status != "All"
                and status != selected_status
            ):
                continue

            supervisor_name = supervisor_names.get(
                application["supervisor_id"],
                "Not Assigned"
            )

            self.tree.insert(
                "",
                "end",
                values=(
                    application["application_id"],
                    application["full_name"],
                    application["gpa"],
                    application["company_name"],
                    application["title"],
                    status,
                    supervisor_name
                ),
                tags=(status,)
            )

        for status, count in counts.items():

            self.stats_labels[status].configure(
                text=str(count)
            )

    def get_selected_application(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "Warning",
                "Please select an application."
            )

            return None

        values = self.tree.item(
            selected[0],
            "values"
        )

        return int(values[0])

    def accept(self):

        app_id = self.get_selected_application()

        if app_id is None:
            return

        confirm = messagebox.askyesno(
            "Confirm",
            "Do you want to accept this application?"
        )

        if not confirm:
            return

        success, message = accept_application(
            self.admin_id,
            app_id
        )

        if success:
            messagebox.showinfo("Success", message)
        else:
            messagebox.showerror("Error", message)

        self.refresh_data()

    def reject(self):

        app_id = self.get_selected_application()

        if app_id is None:
            return

        confirm = messagebox.askyesno(
            "Confirm",
            "Do you want to reject this application?"
        )

        if not confirm:
            return

        success, message = reject_application(
            self.admin_id,
            app_id
        )

        if success:
            messagebox.showinfo("Success", message)
        else:
            messagebox.showerror("Error", message)

        self.refresh_data()

    def assign_supervisor(self):

        app_id = self.get_selected_application()

        if app_id is None:
            return

        supervisors = view_supervisors(
            self.admin_id
        )

        if not supervisors:

            messagebox.showwarning(
                "Warning",
                "No supervisors available."
            )

            return

        window = tk.Toplevel(self.root)

        window.title("Assign Supervisor")
        window.geometry("400x250")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="Select Supervisor",
            font=("Arial", 16, "bold")
        ).pack(pady=20)

        supervisor_map = {
            f"{s['user_id']} - {s['full_name']}":
            s["user_id"]
            for s in supervisors
        }

        supervisor_box = ttk.Combobox(
            window,
            values=list(supervisor_map.keys()),
            state="readonly",
            width=35
        )

        supervisor_box.pack(pady=10)
        supervisor_box.current(0)

        def save():

            supervisor_id = supervisor_map[
                supervisor_box.get()
            ]

            success, message = (
                assign_supervisor_to_student(
                    self.admin_id,
                    app_id,
                    supervisor_id
                )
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
            text="Assign Supervisor",
            command=save,
            bg="#1E3A8A",
            fg="white",
            width=20
        ).pack(pady=20)

    def go_back(self):

        from presentation.admin_screen import (
            AdminScreen
        )

        AdminScreen(self.root, self.user)

