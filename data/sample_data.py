# Stable fictional records keep the same students and companies across restarts.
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


def add_new_placements(db):
    placements = (
        ("Northstar Systems", "Cloud Operations", 8, 6, 2.8, "Monitor services and document deployments."),
        ("Riverstone Labs", "Data Engineering", 8, 8, 3.0, "Build data pipelines and check data quality."),
        ("Copperline Studio", "Product Design", 6, 7, 2.5, "Design and test interface prototypes."),
        ("Parkside Technologies", "Mobile Development", 8, 5, 2.7, "Build and test mobile application features."),
        ("Fieldstone Research", "Business Analysis", 6, 6, 2.5, "Analyze requirements and present findings."),
    )
    for company, title, weeks, capacity, min_gpa, description in placements:
        db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (company,))
        db.execute("""
            INSERT INTO internships (company_id, title, weeks, capacity, min_gpa, description)
            SELECT c.id, ?, ?, ?, ?, ? FROM companies AS c WHERE c.name = ?
            AND NOT EXISTS (SELECT 1 FROM internships WHERE company_id = c.id AND title = ?)
        """, (title, weeks, capacity, min_gpa, description, company, title))


def seed_demo_data(db, fresh):
    for email, name, old_name, gpa in STUDENTS:
        db.execute("""
            INSERT INTO users (email, role, full_name, gpa) VALUES (?, 'student', ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                full_name = CASE WHEN trim(coalesce(full_name, '')) = '' OR full_name = ?
                                 THEN excluded.full_name ELSE full_name END,
                gpa = coalesce(gpa, excluded.gpa)
            WHERE users.role = 'student'
        """, (email, name, gpa, old_name))

    for name, old_name in COMPANIES:
        # Keep the original company ID when possible, including its internship links.
        db.execute("UPDATE OR IGNORE companies SET name=? WHERE name=?", (name, old_name))
        db.execute("INSERT INTO companies (name) VALUES (?) ON CONFLICT(name) DO NOTHING", (name,))
        if old_name:
            db.execute("""UPDATE internships SET company_id = (SELECT id FROM companies WHERE name=?)
                          WHERE company_id = (SELECT id FROM companies WHERE name=?)""", (name, old_name))
            db.execute("DELETE FROM companies WHERE name=?", (old_name,))

    for company, title, old_title, seats, minimum, start, description, old_description in OFFERS:
        db.execute("""
            UPDATE internships SET title=?, min_gpa=coalesce(min_gpa, ?),
                capacity=coalesce(capacity, max(?, (SELECT count(*) FROM applications
                    WHERE internship_id=internships.id AND status='Accepted'))),
                start_date=coalesce(start_date, ?),
                description=CASE WHEN description IN ('', ?) THEN ? ELSE description END
            WHERE title IN (?, ?) AND company_id=(SELECT id FROM companies WHERE name=?)
        """, (title, minimum, seats, start, old_description, description, old_title, title, company))

    if not fresh:
        return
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
