
from data_access.repositories import get_user_by_email


def login_user(email, password):
    user = get_user_by_email(email)

    if user is None:
        return None

    if user["password"] != password:
        return None

    return dict(user)

