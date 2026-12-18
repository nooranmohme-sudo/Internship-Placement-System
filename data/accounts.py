import hashlib
import hmac
import secrets
from contextlib import closing

from data.database import connect_db, prepare_database


PASSWORD_ROUNDS = 600000


def password_digest(password, salt, rounds):
    password_bytes = password.encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", password_bytes, salt, rounds)


def hash_password(password):
    # Each new account gets its own random salt.
    salt = secrets.token_bytes(16)
    digest = password_digest(password, salt, PASSWORD_ROUNDS)
    return f"pbkdf2_sha256${PASSWORD_ROUNDS}${salt.hex()}${digest.hex()}"


def password_matches(password, stored):
    if not stored:
        return False

    # Read the settings saved with this account, including older accounts.
    try:
        method, rounds, salt, digest = stored.split("$")
        if method != "pbkdf2_sha256":
            return False
        expected = bytes.fromhex(digest)
        actual = password_digest(password, bytes.fromhex(salt), int(rounds))
    except (ValueError, OverflowError):
        return False
    return hmac.compare_digest(actual, expected)


def create_student(email, name, gpa, password):
    prepare_database()
    stored = hash_password(password)
    sql = """
        INSERT INTO users (email, role, full_name, gpa, password_hash)
        VALUES (?, 'student', ?, ?, ?)
        ON CONFLICT(email) DO NOTHING
    """
    with closing(connect_db()) as db, db:
        cursor = db.execute(sql, (email, name, gpa, stored))
        return cursor.rowcount == 1


def get_login_role(email, password):
    prepare_database()
    email = email.strip().lower()
    sql = "SELECT role, password_hash FROM users WHERE email = ?"
    with closing(connect_db()) as db:
        cursor = db.execute(sql, (email,))
        user = cursor.fetchone()
    if user is None:
        return None

    role, stored = user
    if password_matches(password, stored):
        return role
    return None


def supervisor_emails():
    sql = """
        SELECT email FROM users
        WHERE role = 'supervisor' AND password_hash IS NOT NULL
        ORDER BY email
    """
    emails = []
    with closing(connect_db()) as db:
        for row in db.execute(sql):
            emails.append(row[0])
    return emails
