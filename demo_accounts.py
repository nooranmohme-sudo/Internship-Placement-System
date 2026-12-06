"""Sample users for the first login screen."""

DEMO_USERS = {
    "student@example.com": {"password": "StudentDemo1", "role": "student"},
    "supervisor@example.com": {"password": "SupervisorDemo1", "role": "supervisor"},
    "admin@example.com": {"password": "AdminDemo1", "role": "admin"},
}


def get_login_role(email, password):
    user = DEMO_USERS.get(email.strip().lower())
    if user and user["password"] == password:
        return user["role"]
    return None


def supervisor_emails():
    return [email for email, user in DEMO_USERS.items() if user["role"] == "supervisor"]
