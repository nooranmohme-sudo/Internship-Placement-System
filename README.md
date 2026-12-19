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

## Built-in accounts

| Role | Email | Password |
| --- | --- | --- |
| Student | student@example.com | StudentDemo1 |
| Admin | admin@example.com | AdminDemo1 |
| Supervisor | supervisor@example.com | SupervisorDemo1 |

## First use

A new installation starts with the three sign-in accounts above. The company, internship and application lists are empty. The report shows zero requests for each status. The app reuses an existing version 4 database without resetting its records. It does not upgrade older databases. Keep a backup of your database before switching versions.

1. Sign in as the administrator. Open **Companies** to add a company, then **Internships** to create its first opportunity.
2. Register a student with **Student Sign Up**, or use the built-in student account. The built-in account starts without a name or GPA. Use **Student Profiles** as the administrator to enter them before applying to an internship with a minimum GPA.
3. Sign in as the student, select an internship and apply. The request appears under **My Applications** as **Pending**.
4. Sign in as the administrator to review the request. Accept or reject it. For an accepted request, select a supervisor and click **Assign Supervisor**.
5. Sign in as the supervisor and save the training status. You can also enter a grade from 0 to 100. Return to the student account to see the result.

Use the same project folder for all roles. Each installation stores its own records.

## Applications and reports

- Students can apply to several internships and receive one acceptance. Only accepted applications use seats.
- Administrators can combine a name or email search with a status filter. **Reports and Statistics** shows application counts and seats per internship. **Export Seat Report to CSV** saves the seat table.

## Project files

| Location | Responsibility |
| --- | --- |
| `main.py`, `pages/` | Application entry point, sign-in and sign-up forms, dashboards and reports |
| `business_logic/services.py` | Registration validation, GPA and seat checks, and placement decisions |
| `data/accounts.py` | Student account creation and password verification |
| `data/database.py` | Create the tables, internship view and three built-in accounts on first use |
| `data/repositories.py`, `data/catalog.py`, `data/placements.py` | Database reads, writes and reports |
| `test_console.py` | Three console tests for GPA input and internship eligibility |

## Run the console tests

From the folder containing `main.py`, run the following command.

```powershell
python test_console.py
```

The tests use Python's built-in `unittest` module. They call the GPA and eligibility checks directly without opening the app or changing the database.

| Input | Expected result |
| --- | --- |
| GPA `3.0`, minimum `3.0`, one seat open | The student meets the minimum and can apply. |
| GPA `2.5`, minimum `3.0`, one seat open | The app raises `ValidationError` because the GPA is too low. |
| Letters `abc` in the GPA field | The app raises `ValidationError` because the input is not a number. |

A successful run shows `Ran 3 tests` and ends with `OK`. The last two tests pass when the program rejects the input as expected.
