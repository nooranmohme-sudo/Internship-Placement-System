
import tkinter as tk
from tkinter import messagebox

from business_logic.services import login_user


def show_login(root):
    for widget in root.winfo_children():
        widget.destroy()

    root.title("Internship Placement System")
    root.geometry("500x400")

    tk.Label(
        root,
        text="Internship Placement System",
        font=("Arial", 18, "bold")
    ).pack(pady=30)

    tk.Label(root, text="Email").pack()
    email_entry = tk.Entry(root, width=35)
    email_entry.pack(pady=5)

    tk.Label(root, text="Password").pack()
    password_entry = tk.Entry(root, width=35, show="*")
    password_entry.pack(pady=5)

    def login():
        email = email_entry.get().strip()
        password = password_entry.get()

        user = login_user(email, password)

        if user is None:
            messagebox.showerror("Login Failed", "Invalid email or password")
            return

        messagebox.showinfo("Success", f"Welcome {user['name']}!")

    tk.Button(
        root,
        text="Login",
        command=login,
        width=20
    ).pack(pady=25)

