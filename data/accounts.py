import hashlib
import hmac
from contextlib import closing

from data.database import connect_db, prepare_database


def get_login_role(email, password):
    prepare_database()
    with closing(connect_db()) as db:
        user = db.execute(
            "SELECT role, password_hash FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
    if user is None or not user[1]:
        return None

    role, stored = user
    try:
        algorithm, iterations, salt, digest = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return None
        computed = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations)
        )
        expected = bytes.fromhex(digest)
    except (ValueError, OverflowError):
        return None
    if hmac.compare_digest(computed, expected):
        return role
    return None


def supervisor_emails():
    with closing(connect_db()) as db:
        rows = db.execute("""
            SELECT email FROM users
            WHERE role = 'supervisor' AND password_hash IS NOT NULL ORDER BY email
        """)
        return [email for (email,) in rows]
