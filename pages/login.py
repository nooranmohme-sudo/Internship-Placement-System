import sqlite3
import tkinter as tk

from business_logic import services
from data.accounts import get_login_role
from pages.admin import AdminPage
from pages.student import StudentPage
from pages.supervisor import SupervisorPage


ROLE_TITLES = {
    "student": "Student Dashboard",
    "supervisor": "Supervisor Dashboard",
    "admin": "Admin Dashboard",
}

WINDOWS_V_KEY = 0x56
ALT_KEY_MASK = 0x0008


class PlacementApp:
    def __init__(self, root):
        self.root = root
        root.configure(bg="#eef2f6")
        self.page = tk.Frame(root, bg="white", padx=32, pady=24)
        self.page.pack(expand=True, padx=16, pady=16)
        self.show_login()

    def clear_page(self):
        for widget in self.page.winfo_children():
            widget.destroy()

    def start_form(self, title, size, spacing):
        self.clear_page()
        self.root.title(title + " | Internship Placement System")
        self.root.geometry(size)
        self.page.pack_configure(fill="none")
        heading = tk.Label(self.page, text=title, bg="white", fg="#18344b",
                           font=("Arial", 22, "bold"))
        heading.pack(anchor="w", pady=(0, spacing))

    def login_field(self, label, show="", bottom_padding=0):
        tk.Label(self.page, text=label, bg="white").pack(anchor="w")
        entry = tk.Entry(self.page, width=24, font=("Arial", 12), show=show)
        entry.pack(fill="x", pady=(4, bottom_padding))

        menu = tk.Menu(entry, tearoff=False)
        menu.add_command(label="Paste", command=lambda: self.paste_into(entry))
        entry.bind("<<ContextMenu>>", lambda event: menu.tk_popup(event.x_root, event.y_root))
        entry.bind("<<Paste>>", lambda event: self.paste_into(entry))
        if entry.tk.call("tk", "windowingsystem") == "win32":
            entry.bind("<Control-KeyPress>", self.paste_shortcut)
        return entry

    def paste_shortcut(self, event):
        # On Windows the V key keeps its code even on an Arabic keyboard.
        if event.keycode == WINDOWS_V_KEY and not (event.state & ALT_KEY_MASK):
            return self.paste_into(event.widget)

    def paste_into(self, entry):
        entry.focus_set()
        try:
            value = entry.clipboard_get().rstrip("\r\n")
        except tk.TclError:
            value = ""

        if not value:
            self.error.config(text="Copy some text before pasting.")
        elif "\r" in value or "\n" in value or "\t" in value:
            self.error.config(text="Paste one field at a time.")
        else:
            if entry.selection_present():
                entry.icursor(tk.SEL_FIRST)
                entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
            entry.insert(tk.INSERT, value)
            self.error.config(text="")
        # Stop Tk from pasting the same text a second time.
        return "break"

    def show_login(self):
        self.start_form("Sign In", "460x410", spacing=16)
        self.email = self.login_field("Email", bottom_padding=12)
        self.password = self.login_field("Password", show="*")

        self.error = tk.Label(self.page, text="", bg="white", fg="#a32424")
        self.error.pack(anchor="w", pady=4)
        tk.Button(
            self.page, text="Sign In", command=self.login, bg="#20577a",
            fg="white", font=("Arial", 12, "bold"), pady=4
        ).pack(fill="x")
        tk.Button(self.page, text="Student Sign Up", command=self.show_signup).pack(fill="x", pady=6)

        self.email.bind("<Return>", lambda event: self.password.focus_set())
        self.password.bind("<Return>", lambda event: self.login())
        self.email.focus_set()

    def show_signup(self):
        self.start_form("Student Sign Up", "480x540", spacing=12)
        self.full_name = self.login_field("Full Name")
        self.email = self.login_field("Email")
        self.gpa = self.login_field("GPA (0-4)")
        self.password = self.login_field("Password (at least 8 characters)", show="*")

        self.error = tk.Label(self.page, text="", bg="white", fg="#a32424", wraplength=330)
        self.error.pack(anchor="w", pady=4)
        tk.Button(self.page, text="Create Account", command=self.signup, bg="#20577a",
                  fg="white", font=("Arial", 12, "bold")).pack(fill="x")
        tk.Button(self.page, text="Back to Sign In", command=self.show_login).pack(fill="x", pady=6)
        self.password.bind("<Return>", lambda event: self.signup())
        self.full_name.focus_set()

    def signup(self):
        name = self.full_name.get()
        email = self.email.get()
        gpa = self.gpa.get()
        password = self.password.get()
        try:
            student_email = services.register_student(name, email, gpa, password)
        except services.ValidationError as error:
            self.error.config(text=str(error))
            return
        except sqlite3.Error:
            self.error.config(text="Could not create the account. Please try again.")
            return
        self.show_role_page("student", student_email)

    def login(self):
        email = self.email.get().strip().lower()
        password = self.password.get()
        if not email or not password:
            self.error.config(text="Enter your email and password.")
            return

        try:
            role = get_login_role(email, password)
        except sqlite3.Error:
            self.error.config(text="Could not open the database. Please try again.")
            return
        if role is None:
            self.error.config(text="Incorrect email or password.")
            self.password.focus_set()
            return

        self.show_role_page(role, email)

    def show_role_page(self, role, email):
        self.clear_page()
        title = ROLE_TITLES[role]
        self.root.title(title + " | Internship Placement System")
        self.page.pack_configure(fill="both")
        if role == "admin":
            self.root.geometry("960x550")
            AdminPage(self.page, email, self.show_login)
        elif role == "student":
            self.root.geometry("900x540")
            StudentPage(self.page, email, self.show_login)
        elif role == "supervisor":
            self.root.geometry("880x435")
            SupervisorPage(self.page, email, self.show_login)
