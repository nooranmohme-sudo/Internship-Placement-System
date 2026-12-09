def seed_demo_data(db):
    """Populate the initial catalog and applications inside the setup transaction."""
    student = "student@example.com"
    supervisor = "supervisor@example.com"
    db.execute("UPDATE users SET full_name = ?, gpa = ? WHERE email = ?",
               ("نور أحمد", 3.6, student))
    db.executemany("INSERT INTO users (email, role, full_name, gpa) VALUES (?, 'student', ?, ?)", [
        ("salma@example.com", "سلمى أحمد", 3.8),
        ("omar@example.com", "عمر حسن", 3.2),
        ("mariam@example.com", "مريم علي", 2.9),
        ("youssef@example.com", "يوسف محمود", 2.6),
    ])
    db.executemany("""
        UPDATE internships SET capacity = ?, min_gpa = ?, description = ?, start_date = ?
        WHERE id = ?
    """, [
        (4, 3.0, "تحليل بيانات المبيعات وإعداد تقارير أسبوعية.", "2026-06-01", 1),
        (3, 2.8, "بناء تطبيقات مكتبية صغيرة باستخدام بايثون.", "2027-02-01", 2),
        (2, 2.5, "كتابة حالات اختبار وتوثيق نتائجها.", "2026-07-01", 3),
    ])
    db.executemany("""
        INSERT INTO applications (student_email, internship_id, status, supervisor_email, training_status, grade)
        VALUES (?, ?, ?, ?, ?, ?)
    """, [
        (student, 1, "مقبول", supervisor, "مكتمل", 92),
        ("youssef@example.com", 3, "مقبول", supervisor, "مكتمل", 85),
        ("mariam@example.com", 3, "مقبول", supervisor, "قيد التدريب", None),
        ("salma@example.com", 2, "قيد المراجعة", None, "لم يبدأ", None),
        ("omar@example.com", 2, "قيد المراجعة", None, "لم يبدأ", None),
        ("salma@example.com", 1, "مرفوض", None, "لم يبدأ", None),
        ("omar@example.com", 3, "مرفوض", None, "لم يبدأ", None),
    ])
