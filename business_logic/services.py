from datetime import date

from data import repositories


class ValidationError(ValueError):
    """A business rule prevented the requested operation."""


def parse_gpa(value):
    if value is None or not str(value).strip():
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError("اكتب المعدل من 0 إلى 4.")
    if not 0 <= number <= 4:
        raise ValidationError("اكتب المعدل من 0 إلى 4.")
    return number


def require_seat(remaining):
    if remaining is not None and remaining <= 0:
        raise ValidationError("اكتملت مقاعد هذه الفرصة.")


def submit_application(email, internship_id):
    with repositories.write_transaction() as db:
        details = repositories.application_details(db, email, internship_id)
        if details is None:
            return False
        student, gpa, minimum, remaining = details
        require_seat(remaining)
        if minimum is not None:
            if gpa is None:
                raise ValidationError("اطلب من الأدمن تسجيل معدلك قبل التقديم على هذه الفرصة.")
            if gpa < minimum:
                raise ValidationError("معدلك أقل من الحد المطلوب لهذه الفرصة.")
        return repositories.insert_application(db, student, internship_id)


def decide_application(email, internship_id, decision):
    if decision not in ("مقبول", "مرفوض"):
        raise ValidationError("اختر القبول أو الرفض.")
    with repositories.write_transaction() as db:
        if decision == "مقبول":
            offer = repositories.pending_offer(db, email, internship_id)
            if offer is None:
                return False
            existing = repositories.accepted_training(db, email)
            if existing is not None:
                raise ValidationError(f"الطالب مقبول بالفعل في تدريب «{existing[0]}». لا يمكن قبوله في تدريب آخر.")
            require_seat(offer[0])
        return repositories.update_decision(db, email, internship_id, decision)


def save_student_profile(email, full_name, gpa):
    name = full_name.strip()
    if not name:
        raise ValidationError("اكتب اسم الطالب.")
    if not repositories.update_student_profile(email, name, parse_gpa(gpa)):
        raise ValidationError("اختَر طالبًا مسجّلًا.")


def save_offer(title, company, weeks, min_gpa="", capacity="", start_date="", description="", *, offer_id=None):
    title, company = title.strip(), company.strip()
    if not title or not company:
        raise ValidationError("اكتب اسم التدريب واسم الشركة.")
    try:
        weeks = int(str(weeks).strip())
        seats = int(str(capacity).strip()) if capacity is not None and str(capacity).strip() else None
    except ValueError:
        raise ValidationError("اكتب المدة وعدد المقاعد بأعداد صحيحة.")
    if not 1 <= weeks <= 2**63 - 1 or (seats is not None and not 0 <= seats <= 2**63 - 1):
        raise ValidationError("المدة تبدأ من أسبوع وعدد المقاعد من صفر.")
    minimum = parse_gpa(min_gpa)
    start = (start_date or "").strip() or None
    if start:
        try:
            parsed = date.fromisoformat(start)
        except ValueError:
            raise ValidationError("اكتب تاريخ البداية بالصيغة YYYY-MM-DD.")
        if parsed.isoformat() != start:
            raise ValidationError("اكتب تاريخ البداية بالصيغة YYYY-MM-DD.")
    with repositories.write_transaction() as db:
        if offer_id is not None and seats is not None and seats < repositories.accepted_count(db, offer_id):
            raise ValidationError("إجمالي المقاعد أقل من عدد الطلاب المقبولين بالفعل.")
        saved = repositories.store_offer(db, title, company, weeks, minimum, seats, start, description.strip(), offer_id)
        if saved is None:
            raise ValidationError("فرصة التدريب لم تعد موجودة.")
        return saved
