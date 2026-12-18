# Email, name, GPA and the old demo name (if any).
STUDENTS = (
    ("student@example.com", "Nour Ahmed", 3.6, "نور أحمد"),
    ("salma@example.com", "Salma Ahmed", 3.8, "سلمى أحمد"),
    ("omar@example.com", "Omar Hassan", 3.2, "عمر حسن"),
    ("mariam@example.com", "Mariam Ali", 2.9, "مريم علي"),
    ("youssef@example.com", "Youssef Mahmoud", 2.6, "يوسف محمود"),
    ("lina@example.com", "Lina Brooks", 3.45, None),
    ("adam@example.com", "Adam Reed", 3.1, None),
    ("maya@example.com", "Maya Chen", 3.95, None),
    ("leo@example.com", "Leo Carter", 2.85, None),
    ("sara@example.com", "Sara James", 3.35, None),
)

# The three sample applications use these offers in order.
INITIAL_OFFERS = (
    ("Data Analytics", "Horizon Analytics", 6),
    ("Python Application Development", "Core Software", 8),
    ("Software Testing", "Orbit Quality", 4),
)

# Seats, minimum GPA, start date and description for the three offers above.
OFFER_DETAILS = {
    "Data Analytics": (4, 3.0, "2026-06-01", "Analyze sales data and prepare weekly reports."),
    "Python Application Development": (3, 2.8, "2027-02-01", "Build desktop applications in Python."),
    "Software Testing": (2, 2.5, "2026-07-01", "Write test cases and document results."),
}

# Original company, title and description from the Arabic version.
OLD_OFFERS = {
    "Data Analytics": ("شركة أفق", "تحليل البيانات", "تحليل بيانات المبيعات وإعداد تقارير أسبوعية."),
    "Python Application Development": ("شركة نواة", "تطوير تطبيقات بايثون", "بناء تطبيقات مكتبية صغيرة باستخدام بايثون."),
    "Software Testing": ("شركة مدار", "اختبار البرمجيات", "كتابة حالات اختبار وتوثيق نتائجها."),
}

OTHER_COMPANIES = (
    "Cedar Networks", "Juniper Design", "Brightfield Energy", "Maple Robotics",
    "Harbor Logistics", "Willow Finance", "Silverline Media",
)

# Company, title, weeks, seats, minimum GPA and description.
EXTRA_OFFERS = (
    ("Northstar Systems", "Cloud Operations", 8, 6, 2.8, "Monitor services and document deployments."),
    ("Riverstone Labs", "Data Engineering", 8, 8, 3.0, "Build data pipelines and check data quality."),
    ("Copperline Studio", "Product Design", 6, 7, 2.5, "Design and test interface prototypes."),
    ("Parkside Technologies", "Mobile Development", 8, 5, 2.7, "Build and test mobile application features."),
    ("Fieldstone Research", "Business Analysis", 6, 6, 2.5, "Analyze requirements and present findings."),
)


def get_or_create_company(db, name):
    db.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (name,))
    return db.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()[0]


def add_initial_offers(db):
    sql = "INSERT INTO internships (title, company_id, weeks) VALUES (?, ?, ?)"
    for title, company, weeks in INITIAL_OFFERS:
        company_id = get_or_create_company(db, company)
        db.execute(sql, (title, company_id, weeks))


def prepare_students(db):
    for email, name, gpa, old_name in STUDENTS:
        sql = "SELECT role, full_name, gpa FROM users WHERE email = ?"
        user = db.execute(sql, (email,)).fetchone()
        if user is None:
            sql = "INSERT INTO users (email, role, full_name, gpa) VALUES (?, 'student', ?, ?)"
            db.execute(sql, (email, name, gpa))
            continue
        role, saved_name, saved_gpa = user
        if role != "student":
            continue
        if saved_name is None or not saved_name.strip() or saved_name == old_name:
            db.execute("UPDATE users SET full_name = ? WHERE email = ?", (name, email))
        if saved_gpa is None:
            db.execute("UPDATE users SET gpa = ? WHERE email = ?", (gpa, email))


def update_company(db, name, old_name):
    db.execute("UPDATE OR IGNORE companies SET name = ? WHERE name = ?", (name, old_name))
    company_id = get_or_create_company(db, name)
    # If both names existed, keep all internships under the English name.
    old = db.execute("SELECT id FROM companies WHERE name = ?", (old_name,)).fetchone()
    if old is not None:
        db.execute("UPDATE internships SET company_id = ? WHERE company_id = ?", (company_id, old[0]))
        db.execute("DELETE FROM companies WHERE id = ?", (old[0],))
    return company_id


def fill_offer_details(db):
    for title, company, _ in INITIAL_OFFERS:
        old_company, old_title, old_text = OLD_OFFERS[title]
        company_id = update_company(db, company, old_company)
        seats, minimum, start, description = OFFER_DETAILS[title]
        sql = """SELECT id, capacity, min_gpa, start_date, description FROM internships
                 WHERE company_id = ? AND title IN (?, ?)"""
        offers = db.execute(sql, (company_id, title, old_title)).fetchall()
        # Keep existing settings and enough seats for all accepted students.
        for offer_id, capacity, gpa, date, text in offers:
            if capacity is None:
                sql = "SELECT COUNT(*) FROM applications WHERE internship_id = ? AND status = 'Accepted'"
                accepted = db.execute(sql, (offer_id,)).fetchone()[0]
                capacity = max(seats, accepted)
            if gpa is None:
                gpa = minimum
            if date is None:
                date = start
            if text == "" or text == old_text:
                text = description
            sql = """UPDATE internships SET title = ?, capacity = ?, min_gpa = ?,
                     start_date = ?, description = ? WHERE id = ?"""
            db.execute(sql, (title, capacity, gpa, date, text, offer_id))


def seed_demo_data(db, fresh):
    prepare_students(db)
    fill_offer_details(db)
    for company in OTHER_COMPANIES:
        db.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (company,))

    # Existing databases keep their own applications and grades.
    if fresh:
        db.executemany("""
            INSERT INTO applications (student_email, internship_id, status, supervisor_email, training_status, grade)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            ("student@example.com", 1, "Accepted", "supervisor@example.com", "Completed", 92),
            ("salma@example.com", 2, "Pending", None, "Not started", None),
            ("omar@example.com", 3, "Rejected", None, "Not started", None),
        ])


def add_new_placements(db):
    for company, title, weeks, capacity, gpa, description in EXTRA_OFFERS:
        company_id = get_or_create_company(db, company)
        sql = "SELECT id FROM internships WHERE company_id = ? AND title = ?"
        if db.execute(sql, (company_id, title)).fetchone() is None:
            sql = """INSERT INTO internships (company_id, title, weeks, capacity, min_gpa, description)
                     VALUES (?, ?, ?, ?, ?, ?)"""
            db.execute(sql, (company_id, title, weeks, capacity, gpa, description))
