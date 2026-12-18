from business_logic.services import parse_gpa, save_offer, save_student_profile
from data import repositories


def list_companies():
    rows = repositories.fetch_all("SELECT name FROM companies ORDER BY name")
    names = []
    for row in rows:
        names.append(row[0])
    return names


def add_company(name):
    name = name.strip()
    if not name:
        raise ValueError("Enter a company name.")
    with repositories.write_transaction() as db:
        added = repositories.insert_company(db, name)
        if not added:
            raise ValueError("This company is already registered.")


def list_offers(student_email=None):
    # The admin can see and edit every internship.
    if student_email is None:
        sql = "SELECT * FROM internship_catalog ORDER BY id"
        return repositories.fetch_all(sql, named_rows=True)

    # Students only see open offers with space that they have not applied for.
    sql = """
        SELECT * FROM internship_catalog
        WHERE is_open = 1
          AND (available_seats IS NULL OR available_seats > 0)
          AND id NOT IN (
              SELECT internship_id FROM applications WHERE student_email = ?
          )
        ORDER BY id
    """
    return repositories.fetch_all(sql, (student_email,), named_rows=True)


def student_profiles(email=None):
    sql = "SELECT email, full_name, gpa FROM users WHERE role = 'student'"
    if email is None:
        return repositories.fetch_all(sql + " ORDER BY email")
    return repositories.fetch_all(sql + " AND email = ?", (email,))
