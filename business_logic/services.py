import re
from datetime import date

from data import accounts, repositories


class ValidationError(ValueError):
    """A business rule prevented the requested operation."""


def parse_gpa(value):
    if value is None or not str(value).strip():
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError("Enter a GPA between 0 and 4.")
    if not 0 <= number <= 4:
        raise ValidationError("Enter a GPA between 0 and 4.")
    return number


def require_seat(remaining):
    if remaining is not None and remaining <= 0:
        raise ValidationError("This internship has no remaining seats.")


def register_student(name, email, gpa, password):
    name = name.strip()
    email = email.strip().lower()
    if not name:
        raise ValidationError("Enter your full name.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValidationError("Enter a valid email address.")
    gpa = parse_gpa(gpa)
    if gpa is None:
        raise ValidationError("Enter your GPA between 0 and 4.")
    if len(password) < 8 or not password.strip():
        raise ValidationError("Use a password of at least 8 characters.")
    if not accounts.create_student(email, name, gpa, password):
        raise ValidationError("This email is already registered.")
    return email


def submit_application(email, internship_id):
    with repositories.write_transaction() as db:
        details = repositories.application_details(db, email, internship_id)
        if details is None:
            return False
        student, gpa, minimum, remaining = details
        require_seat(remaining)
        if minimum is not None:
            if gpa is None:
                raise ValidationError("Ask an administrator to record your GPA before applying.")
            if gpa < minimum:
                raise ValidationError("Your GPA is below the minimum for this internship.")
        return repositories.insert_application(db, student, internship_id)


def decide_application(email, internship_id, decision):
    if decision not in ("Accepted", "Rejected"):
        raise ValidationError("Choose Accept or Reject.")
    with repositories.write_transaction() as db:
        if decision == "Accepted":
            offer = repositories.pending_offer(db, email, internship_id)
            if offer is None:
                return False
            existing = repositories.accepted_training(db, email)
            if existing is not None:
                raise ValidationError(f"The student already has an accepted internship ({existing[0]}).")
            require_seat(offer[0])
        return repositories.update_decision(db, email, internship_id, decision)


def save_student_profile(email, full_name, gpa):
    name = full_name.strip()
    if not name:
        raise ValidationError("Enter the student's name.")
    if not repositories.update_student_profile(email, name, parse_gpa(gpa)):
        raise ValidationError("Select a registered student.")


def save_offer(title, company, weeks, min_gpa="", capacity="", start_date="", description="", *, offer_id=None):
    title, company = title.strip(), company.strip()
    if not title or not company:
        raise ValidationError("Enter the internship title and company name.")
    try:
        weeks = int(str(weeks).strip())
        seats = int(str(capacity).strip()) if capacity is not None and str(capacity).strip() else None
    except ValueError:
        raise ValidationError("Enter whole numbers for duration and seats.")
    if not 1 <= weeks <= 2**63 - 1 or (seats is not None and not 0 <= seats <= 2**63 - 1):
        raise ValidationError("Duration must be at least one week and seat capacity must be nonnegative.")
    minimum = parse_gpa(min_gpa)
    start = (start_date or "").strip() or None
    if start:
        try:
            parsed = date.fromisoformat(start)
        except ValueError:
            raise ValidationError("Enter the start date as YYYY-MM-DD.")
        if parsed.isoformat() != start:
            raise ValidationError("Enter the start date as YYYY-MM-DD.")
    with repositories.write_transaction() as db:
        if offer_id is not None and seats is not None and seats < repositories.accepted_count(db, offer_id):
            raise ValidationError("Capacity cannot be lower than the current number of accepted students.")
        saved = repositories.store_offer(db, title, company, weeks, minimum, seats, start, description.strip(), offer_id)
        if saved is None:
            raise ValidationError("This internship no longer exists.")
        return saved
