
import tkinter as tk
from tkinter import messagebox

from business_logic.services import (
    login_user,
    register_student
)


class LoginScreen:

    def __init__(self, root):
        self.root = root
        self.root.title("Internship Placement System")
        self.root.geometry("650x550")
        self.root.configure(bg="#F1F5F9")

        self.build_screen()

    def build_screen(self):

        for widget in self.root.winfo_children():
            widget.destroy()

        frame = tk.Frame(
            self.root,
            bg="white",
            padx=40,
            pady=30
        )

        frame.pack(expand=True)

        tk.Label(
            frame,
            text="Internship Placement System",
            font=("Arial", 20, "bold"),
            bg="white",
            fg="#1E3A8A"
        ).pack(pady=15)

        tk.Label(
            frame,
            text="Welcome back! Please sign in.",
            font=("Arial", 11),
            bg="white",
            fg="#64748B"
        ).pack(pady=10)

        tk.Label(
            frame,
            text="Email",
            bg="white"
        ).pack(anchor="w")

        self.email_entry = tk.Entry(
            frame,
            width=35,
            font=("Arial", 12)
        )

        self.email_entry.pack(pady=8)

        tk.Label(
            frame,
            text="Password",
            bg="white"
        ).pack(anchor="w")

        self.password_entry = tk.Entry(
            frame,
            width=35,
            font=("Arial", 12),
            show="*"
        )

        self.password_entry.pack(pady=8)

        tk.Button(
            frame,
            text="Login",
            bg="#1E3A8A",
            fg="white",
            font=("Arial", 12, "bold"),
            width=25,
            command=self.login
        ).pack(pady=20)

        tk.Button(
            frame,
            text="Create Student Account",
            bg="white",
            fg="#2563EB",
            relief="flat",
            command=self.open_registration
        ).pack()

    def login(self):

        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            messagebox.showwarning(
                "Warning",
                "Please enter email and password."
            )
            return

        user = login_user(email, password)

        if user is None:
            messagebox.showerror(
                "Login Failed",
                "Invalid email or password."
            )
            return

        role = user["role"]

        if role == "Student":

            from presentation.student_screen import StudentScreen

            StudentScreen(self.root, user)

        elif role == "Admin":

            from presentation.admin_screen import AdminScreen

            AdminScreen(self.root, user)

        elif role == "Supervisor":

            from presentation.supervisor_screen import SupervisorScreen

            SupervisorScreen(self.root, user)

        else:
            messagebox.showerror(
                "Error",
                "Invalid user role."
            )

    def open_registration(self):

        window = tk.Toplevel(self.root)
        window.title("Student Registration")
        window.geometry("400x450")
        window.configure(bg="white")
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="Create Student Account",
            font=("Arial", 18, "bold"),
            bg="white",
            fg="#1E3A8A"
        ).pack(pady=20)

        entries = {}

        for field in [
            "Full Name",
            "Email",
            "Password",
            "GPA"
        ]:

            tk.Label(
                window,
                text=field,
                bg="white"
            ).pack()

            entry = tk.Entry(
                window,
                width=30,
                show="*" if field == "Password" else ""
            )

            entry.pack(pady=8)

            entries[field] = entry

        def register():

            success, message = register_student(
                entries["Full Name"].get(),
                entries["Email"].get(),
                entries["Password"].get(),
                entries["GPA"].get()
            )

            if success:
                messagebox.showinfo(
                    "Success",
                    message,
                    parent=window
                )

                window.destroy()

            else:
                messagebox.showerror(
                    "Error",
                    message,
                    parent=window
                )

        tk.Button(
            window,
            text="Register",
            bg="#1E3A8A",
            fg="white",
            width=20,
            command=register
        ).pack(pady=20)


def show_login(root):
    LoginScreen(root)

