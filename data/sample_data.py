# The first three offers keep their order because the demo applications use IDs 1, 2 and 3.
INITIAL_OFFERS = (
    ("Data Analytics", "Horizon Analytics", 6),
    ("Python Application Development", "Core Software", 8),
    ("Software Testing", "Orbit Quality", 4),
)

# Each profile has an email, English name, previous demo name and GPA.
STUDENTS = (
    ("student@example.com", "Nour Ahmed", "نور أحمد", 3.6),
    ("salma@example.com", "Salma Ahmed", "سلمى أحمد", 3.8),
    ("omar@example.com", "Omar Hassan", "عمر حسن", 3.2),
    ("mariam@example.com", "Mariam Ali", "مريم علي", 2.9),
    ("youssef@example.com", "Youssef Mahmoud", "يوسف محمود", 2.6),
    ("lina@example.com", "Lina Brooks", None, 3.45),
    ("adam@example.com", "Adam Reed", None, 3.1),
    ("maya@example.com", "Maya Chen", None, 3.95),
    ("leo@example.com", "Leo Carter", None, 2.85),
    ("sara@example.com", "Sara James", None, 3.35),
)

# The first three companies and internships also existed in the Arabic demo.
COMPANIES = (
    ("Horizon Analytics", "شركة أفق"), ("Core Software", "شركة نواة"),
    ("Orbit Quality", "شركة مدار"), ("Cedar Networks", None), ("Juniper Design", None),
    ("Brightfield Energy", None), ("Maple Robotics", None), ("Harbor Logistics", None),
    ("Willow Finance", None), ("Silverline Media", None),
)

OFFERS = (
    ("Horizon Analytics", "Data Analytics", "تحليل البيانات", 4, 3.0, "2026-06-01",
     "Analyze sales data and prepare weekly reports.", "تحليل بيانات المبيعات وإعداد تقارير أسبوعية."),
    ("Core Software", "Python Application Development", "تطوير تطبيقات بايثون", 3, 2.8, "2027-02-01",
     "Build desktop applications in Python.", "بناء تطبيقات مكتبية صغيرة باستخدام بايثون."),
    ("Orbit Quality", "Software Testing", "اختبار البرمجيات", 2, 2.5, "2026-07-01",
     "Write test cases and document results.", "كتابة حالات اختبار وتوثيق نتائجها."),
)


EXTRA_OFFERS = (
    ("Northstar Systems", "Cloud Operations", 8, 6, 2.8, "Monitor services and document deployments."),
    ("Riverstone Labs", "Data Engineering", 8, 8, 3.0, "Build data pipelines and check data quality."),
    ("Copperline Studio", "Product Design", 6, 7, 2.5, "Design and test interface prototypes."),
    ("Parkside Technologies", "Mobile Development", 8, 5, 2.7, "Build and test mobile application features."),
    ("Fieldstone Research", "Business Analysis", 6, 6, 2.5, "Analyze requirements and present findings."),
)


def add_initial_offers(db):
    for title, company, weeks in INITIAL_OFFERS:
        company_id = get_or_create_company(db, company)
        sql = "INSERT INTO internships (title, company_id, weeks) VALUES (?, ?, ?)"
        db.execute(sql, (title, company_id, weeks))


def seed_demo_data(db, fresh):
    prepare_students(db)
    prepare_companies(db)
    fill_offer_details(db)
    if fresh:
        add_sample_applications(db)


def prepare_students(db):
    for email, name, old_name, gpa in STUDENTS:
        sql = "SELECT role, full_name, gpa FROM users WHERE email = ?"
        student = db.execute(sql, (email,)).fetchone()
        if student is None:
            sql = "INSERT INTO users (email, role, full_name, gpa) VALUES (?, 'student', ?, ?)"
            db.execute(sql, (email, name, gpa))
            continue

        role, saved_name, saved_gpa = student
        if role != "student":
            continue

        # Keep custom names and recorded GPAs, including zero.
        if saved_name is None or not saved_name.strip() or saved_name == old_name:
            saved_name = name
        if saved_gpa is None:
            saved_gpa = gpa
        sql = "UPDATE users SET full_name = ?, gpa = ? WHERE email = ?"
        db.execute(sql, (saved_name, saved_gpa, email))


def get_or_create_company(db, name):
    row = db.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()
    if row is not None:
        return row[0]
    cursor = db.execute("INSERT INTO companies (name) VALUES (?)", (name,))
    return cursor.lastrowid


def prepare_companies(db):
    for name, old_name in COMPANIES:
        if old_name:
            # Rename the original company unless the English name already exists.
            db.execute("UPDATE OR IGNORE companies SET name = ? WHERE name = ?", (name, old_name))
        company_id = get_or_create_company(db, name)
        if old_name:
            # If both names existed, link the offers before removing the duplicate.
            old = db.execute("SELECT id FROM companies WHERE name = ?", (old_name,)).fetchone()
            if old is not None:
                db.execute("UPDATE internships SET company_id = ? WHERE company_id = ?", (company_id, old[0]))
                db.execute("DELETE FROM companies WHERE id = ?", (old[0],))


def fill_offer_details(db):
    for company, title, old_title, seats, minimum, start, description, old_description in OFFERS:
        company_id = get_or_create_company(db, company)
        sql = """
            SELECT id, capacity, min_gpa, start_date, description
            FROM internships WHERE company_id = ? AND title IN (?, ?)
        """
        offers = db.execute(sql, (company_id, title, old_title)).fetchall()
        for offer_id, capacity, gpa, date, text in offers:
            if capacity is None:
                # An upgraded internship must have room for everyone already accepted.
                sql = "SELECT COUNT(*) FROM applications WHERE internship_id = ? AND status = 'Accepted'"
                accepted = db.execute(sql, (offer_id,)).fetchone()[0]
                capacity = max(seats, accepted)
            if gpa is None:
                gpa = minimum
            if date is None:
                date = start
            if text == "" or text == old_description:
                text = description

            sql = """
                UPDATE internships SET title = ?, capacity = ?, min_gpa = ?, start_date = ?, description = ?
                WHERE id = ?
            """
            db.execute(sql, (title, capacity, gpa, date, text, offer_id))


def add_new_placements(db):
    for company, title, weeks, capacity, min_gpa, description in EXTRA_OFFERS:
        company_id = get_or_create_company(db, company)
        sql = "SELECT id FROM internships WHERE company_id = ? AND title = ?"
        existing = db.execute(sql, (company_id, title)).fetchone()
        if existing is None:
            sql = """
                INSERT INTO internships (company_id, title, weeks, capacity, min_gpa, description)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            db.execute(sql, (company_id, title, weeks, capacity, min_gpa, description))


def add_sample_applications(db):
    student = "student@example.com"
    supervisor = "supervisor@example.com"
    db.executemany("""
        INSERT INTO applications (student_email, internship_id, status, supervisor_email, training_status, grade)
        VALUES (?, ?, ?, ?, ?, ?)
    """, [
        (student, 1, "Accepted", supervisor, "Completed", 92),
        ("youssef@example.com", 3, "Accepted", supervisor, "Completed", 85),
        ("mariam@example.com", 3, "Accepted", supervisor, "In progress", None),
        ("salma@example.com", 2, "Pending", None, "Not started", None),
        ("omar@example.com", 2, "Pending", None, "Not started", None),
        ("salma@example.com", 1, "Rejected", None, "Not started", None),
        ("omar@example.com", 3, "Rejected", None, "Not started", None),
    ])
