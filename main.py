
import tkinter as tk

from database.database import init_db
from data_access.repositories import (
    get_user_by_email,
    add_user
)
from business_logic.services import BusinessService
from presentation.login_screen import LoginScreen


def create_demo_accounts():

    accounts = [
        (
            "System Admin",
            "admin@example.com",
            "Admin123",
            "Admin",
            None
        ),
        (
            "Training Supervisor",
            "supervisor@example.com",
            "Supervisor123",
            "Supervisor",
            None
        ),
        (
            "Test Student",
            "student@example.com",
            "Student123",
            "Student",
            3.5
        )
    ]

    for full_name, email, password, role, gpa in accounts:

        if get_user_by_email(email) is None:

            hashed_password = BusinessService.hash_password(
                password
            )

            add_user(
                full_name,
                email,
                hashed_password,
                role,
                gpa
            )


def main():

    # Initialize Database
    init_db()

    # Create Demo Accounts
    create_demo_accounts()

    # Create Main Window
    root = tk.Tk()

    # Open Login Screen
    LoginScreen(root)

    # Run Application
    root.mainloop()


if __name__ == "__main__":
    main()
