import sqlite3
import tkinter as tk

from admin_page import AdminPage
from demo_accounts import get_login_role
from student_data import prepare_database
from student_page import StudentPage


ROLE_TITLES = {
    "student": "صفحة الطالب",
    "supervisor": "صفحة المشرف",
    "admin": "صفحة المسؤول",
}


class PlacementApp:
    def __init__(self, root):
        self.root = root
        root.title("نظام التدريب")
        root.configure(bg="#eef2f6")
        self.page = tk.Frame(root, bg="white", padx=32, pady=24)
        self.page.pack(expand=True, padx=16, pady=16)
        self.show_login()

    def clear_page(self):
        for widget in self.page.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear_page()
        self.root.geometry("420x340")
        self.page.pack_configure(fill="none")
        self.root.title("تسجيل الدخول | نظام التدريب")
        tk.Label(
            self.page, text="تسجيل الدخول", bg="white", fg="#18344b",
            font=("Arial", 22, "bold")
        ).pack(anchor="e", pady=(0, 16))

        tk.Label(self.page, text="البريد الإلكتروني", bg="white").pack(anchor="e")
        self.email = tk.Entry(self.page, width=30, font=("Arial", 12))
        self.email.pack(fill="x", pady=(4, 12))

        tk.Label(self.page, text="كلمة المرور", bg="white").pack(anchor="e")
        self.password = tk.Entry(self.page, show="*", font=("Arial", 12))
        self.password.pack(fill="x", pady=(4, 0))

        self.error = tk.Label(self.page, text="", bg="white", fg="#a32424")
        self.error.pack(anchor="e", pady=4)
        tk.Button(
            self.page, text="دخول", command=self.login, bg="#20577a",
            fg="white", font=("Arial", 12, "bold"), pady=4
        ).pack(fill="x")

        self.email.bind("<Return>", lambda event: self.password.focus_set())
        self.password.bind("<Return>", lambda event: self.login())
        self.email.focus_set()

    def login(self):
        email = self.email.get().strip().lower()
        password = self.password.get()
        if not email or not password:
            self.error.config(text="اكتب البريد الإلكتروني وكلمة المرور.")
            return

        role = get_login_role(email, password)
        if role is None:
            self.error.config(text="البريد الإلكتروني أو كلمة المرور غير صحيحة.")
            self.password.focus_set()
            return

        self.show_role_page(role, email)

    def show_role_page(self, role, email):
        if role in ("student", "admin"):
            try:
                prepare_database()
            except sqlite3.Error:
                self.error.config(text="تعذّر فتح قاعدة بيانات التدريب. حاول مرة أخرى.")
                return

        self.clear_page()
        title = ROLE_TITLES[role]
        self.root.title(title + " | نظام التدريب")
        if role in ("student", "admin"):
            self.page.pack_configure(fill="both")
            if role == "admin":
                self.root.geometry("820x510")
                AdminPage(self.page, email, self.show_login)
            else:
                self.root.geometry("660x510")
                StudentPage(self.page, email, self.show_login)
            return

        tk.Label(
            self.page, text=title, bg="white", fg="#18344b",
            font=("Arial", 22, "bold")
        ).pack(pady=(0, 12))
        tk.Label(self.page, text=email, bg="white").pack()
        tk.Button(
            self.page, text="تسجيل الخروج", command=self.show_login
        ).pack(pady=(18, 0))


if __name__ == "__main__":
    root = tk.Tk()
    PlacementApp(root)
    root.mainloop()
