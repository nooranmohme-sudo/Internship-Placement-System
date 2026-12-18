from datetime import date

from data import accounts, repositories


# SQLite stores whole numbers as signed 64-bit integers.
MAX_SQLITE_INTEGER = 2**63 - 1


class ValidationError(ValueError):
    """A business rule prevented the requested operation."""


# GPA and seats
def parse_gpa(value):
    if value is None or not str(value).strip():
        return None
    try:
        gpa = float(value)
    except (TypeError, ValueError):
        raise ValidationError("Enter a GPA between 0 and 4.")
    if 0 <= gpa <= 4:
        return gpa
    raise ValidationError("Enter a GPA between 0 and 4.")


def require_seat(remaining):
    # A blank capacity means no limit. Zero means the internship is full.
    if remaining is None:
        return
    if remaining <= 0:
        raise ValidationError("This internship has no remaining seats.")


def check_eligibility(gpa, minimum, remaining):
    require_seat(remaining)
    if minimum is None:
        return
    if gpa is None:
        raise ValidationError("Ask an administrator to record your GPA before applying.")
    if gpa < minimum:
        raise ValidationError("Your GPA is below the minimum for this internship.")


# Student accounts
def valid_email(email):
    if email.count("@") != 1:
        return False
    for character in email:
        if character.isspace():
            return False
    username, domain = email.split("@")
    # A dot must have at least one character on each side.
    return username != "" and "." in domain[1:-1]


def register_student(name, email, gpa, password):
    name = name.strip()
    email = email.strip().lower()
    if not name:
        raise ValidationError("Enter your full name.")
    if not valid_email(email):
        raise ValidationError("Enter a valid email address.")

    gpa = parse_gpa(gpa)
    if gpa is None:
        raise ValidationError("Enter your GPA between 0 and 4.")
    if len(password) < 8 or not password.strip():
        raise ValidationError("Use a password of at least 8 characters.")
    created = accounts.create_student(email, name, gpa, password)
    if not created:
        raise ValidationError("This email is already registered.")
    return email


def save_student_profile(email, full_name, gpa):
    name = full_name.strip()
    if not name:
        raise ValidationError("Enter the student's name.")
    gpa = parse_gpa(gpa)
    if not repositories.update_student_profile(email, name, gpa):
        raise ValidationError("Select a registered student.")


# Applications
def submit_application(email, internship_id):
    with repositories.write_transaction() as db:
        details = repositories.application_details(db, email, internship_id)
        if details is None:
            return False
        student, gpa, minimum, remaining = details
        check_eligibility(gpa, minimum, remaining)
        return repositories.insert_application(db, student, internship_id)


def decide_application(email, internship_id, decision):
    if decision not in ("Accepted", "Rejected"):
        raise ValidationError("Choose Accept or Reject.")

    # Check and save together so two admins cannot give away the last seat twice.
    with repositories.write_transaction() as db:
        if decision == "Accepted":
            offer = repositories.pending_offer(db, email, internship_id)
            if offer is None:
                return False
            remaining = offer[0]
            previous = repositories.accepted_training(db, email)
            if previous is not None:
                title = previous[0]
                raise ValidationError(f"The student already has an accepted internship ({title}).")
            require_seat(remaining)

        # Rejecting a pending application does not need a free seat.
        return repositories.update_decision(db, email, internship_id, decision)


# Internship details
def parse_duration_and_seats(weeks, capacity):
    seats = None
    try:
        weeks = int(str(weeks).strip())
        if capacity is not None and str(capacity).strip():
            seats = int(str(capacity).strip())
    except ValueError:
        raise ValidationError("Enter whole numbers for duration and seats.")

    if weeks < 1 or weeks > MAX_SQLITE_INTEGER:
        raise ValidationError("Enter a valid duration of at least one week.")
    if seats is not None and (seats < 0 or seats > MAX_SQLITE_INTEGER):
        raise ValidationError("Enter a valid seat capacity of zero or more.")
    return weeks, seats


def parse_start_date(value):
    start = (value or "").strip()
    if not start:
        return None
    try:
        parsed = date.fromisoformat(start)
    except ValueError:
        raise ValidationError("Enter the start date as YYYY-MM-DD.")
    if parsed.isoformat() != start:
        raise ValidationError("Enter the start date as YYYY-MM-DD.")
    return start


def save_offer(title, company, weeks, min_gpa="", capacity="", start_date="", description="", *, offer_id=None):
    title = title.strip()
    company = company.strip()
    if not title or not company:
        raise ValidationError("Enter the internship title and company name.")

    weeks, seats = parse_duration_and_seats(weeks, capacity)
    minimum = parse_gpa(min_gpa)
    start = parse_start_date(start_date)

    with repositories.write_transaction() as db:
        if offer_id is not None and seats is not None:
            accepted = repositories.accepted_count(db, offer_id)
            if seats < accepted:
                raise ValidationError("Capacity cannot be lower than the current number of accepted students.")

        saved = repositories.store_offer(
            db, title, company, weeks, minimum, seats, start, description.strip(), offer_id
        )
        if saved is None:
            raise ValidationError("This internship no longer exists.")
        return saved
