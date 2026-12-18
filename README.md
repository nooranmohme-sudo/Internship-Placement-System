# Internship Placement System

A Python desktop application for student applications, internship placement and supervisor evaluations. The interface uses Tkinter and the database uses SQLite.

## Run in VS Code

Open the project folder, choose **Terminal → New Terminal**, and run:

```powershell
python main.py
```

On Windows you can also run `py main.py`. Use a Python installation that includes Tkinter. On the first sign-in or registration the application prepares `student_training.db` next to `main.py`.

## Student sign-up and sign-in

Select **Student Sign Up**, enter your full name, a new email address, your GPA from 0 to 4, and a password of at least eight characters. **Create Account** opens your Student Dashboard. After signing out, use **Sign In** with the same email and password. Email matching is case-insensitive. New registrations always have the student role. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Student | student@example.com | StudentDemo1 |
| Admin | admin@example.com | AdminDemo1 |
| Supervisor | supervisor@example.com | SupervisorDemo1 |

The sample directory contains ten fictional student profiles with different GPAs and fifteen companies. The default student is **Nour Ahmed**, GPA **3.6**. Use the three accounts above to test existing roles, or register a student under a new email address.

## Walkthrough

- **Student:** Browse open internships, view details, and apply. Track decisions, training status and grades in **My Applications**. The same student can apply to multiple internships and can be accepted into one.
- **Admin:** Add companies, edit internship details and student profiles, and review applications. Combine a name or email search with a status filter. Accept or reject a pending application and assign a supervisor to an accepted placement.
- **Supervisor:** Open an assigned placement, update training status and optionally enter a grade from 0 to 100. Saved changes appear on the student's dashboard.
- **Reports and Statistics:** Review application counts by status and see each internship's capacity, accepted students and remaining seats. Use **Export Seat Report to CSV** to save the seat table.

On a **new database**, eight internships offer 41 seats in total. Three students each have one application. Nour Ahmed is accepted for Data Analytics, Salma Ahmed is pending for Python Application Development, and Omar Hassan was rejected for Software Testing. Searching for `Ahmed` with the **Pending** filter finds Salma Ahmed. Nour has a completed evaluation of 92/100. Initial seat totals are:

| Internship | Capacity | Accepted | Remaining |
| --- | ---: | ---: | ---: |
| Data Analytics | 4 | 1 | 3 |
| Python Application Development | 3 | 0 | 3 |
| Software Testing | 2 | 0 | 2 |
| Cloud Operations | 6 | 0 | 6 |
| Data Engineering | 8 | 0 | 8 |
| Product Design | 7 | 0 | 7 |
| Mobile Development | 5 | 0 | 5 |
| Business Analysis | 6 | 0 | 6 |

On upgrade, the application keeps existing applications, assignments, grades and credentials. It translates built-in demo records and stored status values, fills missing demo profile information and adds the sample directory. Custom names and recorded GPAs are preserved.

## Project files

| Location | Responsibility |
| --- | --- |
| `main.py`, `pages/` | Application entry point, sign-in and sign-up forms, dashboards and reports |
| `business_logic/services.py` | Registration validation, GPA and seat checks, and placement decisions |
| `data/accounts.py` | Student account creation and password verification |
| `data/database.py`, `data/sample_data.py` | SQLite setup, version upgrades and demo records |
| `data/repositories.py`, `data/catalog.py`, `data/placements.py` | Database reads, writes and reports |
| `tests/` | Tests using isolated SQLite databases, including Tkinter workflows |

Run the tests from the project directory:

```powershell
python -m unittest discover -v
```
