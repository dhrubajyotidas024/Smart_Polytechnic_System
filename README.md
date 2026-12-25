# Smart Polytechnic Management & AI Decision Support System

**Nalbari Polytechnic, Assam**  
Department of Computer Science & Engineering  
**Project group:** Mayuri Barman, Hiyamani Sarma and Jyotismita Talukdar

## Welcome!

This guide is for someone who has never installed Python, used Visual Studio Code, worked with MySQL, or run a Flask website before. You do not have to know the code to follow it. Work through the sections in order. The commands are written for Windows 10/11 and PowerShell in VS Code.

The project is an academic prototype of a polytechnic management portal. You can use it to understand how a student's journey begins with an admission application, how the administrator verifies applicants and activates access, how faculty manage classes and academic records, and how students view their academic progress. It also includes two machine learning models.

**Important:** Use sample records and a test database. Payments are simulated; no actual money is collected. Do not upload real identity documents, private student information, or use other people's email addresses for experiments. The portal is intended for local demonstration, not production use.

This guide describes the reviewed project and the updates made since that review. Some final updates were applied on the owner's computer after the reviewed ZIP was created. Confirm them during testing instead of assuming they have all passed.

---

## Contents

1. [What the project does](#1-what-the-project-does)
2. [How the system works](#2-how-the-system-works)
3. [What files you need](#3-what-files-you-need)
4. [Install the software from scratch](#4-install-the-software-from-scratch)
5. [Open the project and install Python packages](#5-open-the-project-and-install-python-packages)
6. [Set up MySQL and the database](#6-set-up-mysql-and-the-database)
7. [Configure environment variables and email](#7-configure-environment-variables-and-email)
8. [Start the project for the first time](#8-start-the-project-for-the-first-time)
9. [Prepare for testing](#9-prepare-for-testing)
10. [Test the admission process](#10-test-the-admission-process)
11. [Test account requests and activation](#11-test-account-requests-and-activation)
12. [Test the administrator portal](#12-test-the-administrator-portal)
13. [Test faculty onboarding](#13-test-faculty-onboarding)
14. [Test the faculty portal](#14-test-the-faculty-portal)
15. [Test the student portal](#15-test-the-student-portal)
16. [Understand and test the machine learning models](#16-understand-and-test-the-machine-learning-models)
17. [Open and understand Jupyter notebooks](#17-open-and-understand-jupyter-notebooks)
18. [Test academic term management](#18-test-academic-term-management)
19. [Test authentication and security](#19-test-authentication-and-security)
20. [Final QA checklist](#20-final-qa-checklist)
21. [Understand the project files and database](#21-understand-the-project-files-and-database)
22. [Common errors and how to fix them](#22-common-errors-and-how-to-fix-them)
23. [Demonstration plan and handover](#23-demonstration-plan-and-handover)
24. [Current limitations and future improvements](#24-current-limitations-and-future-improvements)

---

## 1. What the project does

A polytechnic has to manage admissions, students, teachers, attendance, internal marks, results, feedback and academic terms. This project brings these activities into one system.

There are three login roles:

| Role | What the person can do |
|---|---|
| Administrator | Review admissions, verify requests, invite faculty, manage accounts, allocate subjects and manage academic terms. |
| Faculty | Manage attendance and marks for allocated subjects, review student performance and see feedback for their teaching subjects. |
| Student | View enrolled subjects, syllabus, attendance, results and academic progress, send subject feedback and view their profile. |

An applicant does not need an account to submit an admission application or track it. Account access is a separate process after institutional verification.

The three diploma programmes in this project are:

- Computer Science & Engineering (CSE)
- Electrical Engineering (EE)
- Printing Technology (PT)

### 1.1 Main features

- Role-based login, logout, email verification, activation and password reset.
- Online admission form, document upload, application tracking and simulated payment.
- Administrator approval of student admission and creation of institutional membership.
- Institution-generated student roll numbers and faculty employee IDs.
- Account requests with private institutional access codes.
- Faculty invitations and separate account activation.
- Pending-item notification badges in the administrator sidebar.
- User management with search, role filters, edit, activation/deactivation and deletion.
- Verified Members directory, including people who have not activated their account.
- Academic year, Odd/Even semester, enrollment, semester advancement and hold/resume.
- Term-specific subject allocation for faculty.
- Period-wise attendance with finalization.
- Internal marks (G1, G2), final marks, results and academic progress.
- Academic risk prediction and feedback sentiment analysis, with multiple feedback submissions per eligible subject throughout the term.
- Read-only student and faculty profiles; downloadable/viewable syllabus PDFs.
- Responsive dashboard sidebar, shared design, institution logo and footer.

---

## 2. How the system works

### 2.1 Technology used

| Technology | Simple explanation |
|---|---|
| HTML, CSS, JavaScript, Tailwind CSS | The pages, colors, tables, forms and interactive elements you see. |
| Flask (Python) | Receives a browser request, checks permissions, processes it and returns the correct page. |
| Jinja2 | Fills HTML templates with real values such as a user's name, subjects or marks. |
| MySQL | Stores accounts, admission applications, enrollments, attendance, marks and feedback. |
| SMTP email | Delivers verification codes, invitations, admission updates and activation/password reset messages. |
| scikit-learn, pandas, NumPy, joblib | Prepare and use the saved machine learning models. |
| Jupyter notebooks | Used to explore data, train and evaluate models. Not required for daily use of the website. |

```text
User's browser
      |
HTML / CSS / JavaScript + Jinja templates
      |
Flask (app.py)
      |------------------------|
      |                        |
MySQL (db.py)           ML service (ml_service.py)
      |                        |
Academic records         Saved model files
      |
Email service (mail_service.py) when required
```

The website runs on your laptop. The browser and the Flask server communicate locally. MySQL stores data even when you close VS Code. Email requires internet access and valid email settings.

### 2.2 Student's journey

```text
Apply for admission
  -> Verify applicant email and submit documents
  -> Simulated fee payment and submission
  -> Administrator reviews and confirms the admission
  -> Institution issues roll number and private access code
  -> Student requests portal access
  -> Administrator reviews the account request
  -> Student explicitly requests an activation OTP
  -> Student verifies OTP and sets a password
  -> Student receives a unique username
  -> Student logs in and views academic records
```

An approved older application that is still unpaid must finish its simulated payment through Track Application before confirmation. A newly submitted application already follows the simulated-payment step during submission.

### 2.3 Faculty's journey

```text
Administrator invites faculty
  -> Employee ID and private access code are issued
  -> Faculty submits an account request
  -> Administrator approves the request
  -> Faculty requests and verifies activation OTP
  -> Faculty sets a password and logs in
  -> Administrator allocates teaching subjects
  -> Faculty records attendance and marks
  -> Student can view the updated records
```

### 2.4 Three different things to remember

| Item | Purpose |
|---|---|
| Admission application reference | Used to track an application. It is not a login username. |
| Institutional ID (roll number or employee ID) | Identifies a verified student or faculty member. |
| Access code | A private, single-use code for requesting access. It is not an OTP. |
| OTP | A short-lived verification code delivered to the registered email when requested for the appropriate operation. |
| Username and password | Used to sign in after activation. The username is based on the person's name for the normal activation flow. |

---

## 3. What files you need

Ask the project maintainer for the **latest** project ZIP, not an old development ZIP.

### 3.1 Check before starting

- [ ] Latest `app.py`, `db.py`, `mail_service.py`, `ml_service.py`.
- [ ] Complete `templates/` and `static/` folders, including logos, CSS, JavaScript and syllabus PDFs.
- [ ] Complete `models/` folder with saved models and model metadata.
- [ ] Latest, nonempty `requirements.txt`, or the supplied alternative `requirements-runtime.txt`.
- [ ] `database/schema.sql` exported from the current MySQL schema.
- [ ] A **reviewed synthetic-only** database setup file, `database/demo_setup.sql`, containing the current schema and the sample rows needed to run the demonstration on a new computer.
- [ ] `README.md` (this guide), `requirements-notebooks.txt` and `.env.example`.
- [ ] `notebooks/` and `datasets/` if you want to inspect the machine learning training work.
- [ ] A privately provided demo admin login, or permission to reset the password of an existing demo admin account.

**Stop if the database setup file is missing and you are installing on a fresh laptop.** A schema-only SQL file creates empty tables. It does not create students, faculty, login accounts, current term, subject allocation or marks. Do not run old generation/migration scripts to guess missing data: several were written for earlier versions of the database.

The original ZIP reviewed during QA had an empty requirements file and did not include a complete current schema-and-data export. The owner has since generated a package list and reported regenerating both schema.sql and demo_setup.sql after the multiple-feedback update. Before sharing, confirm that the data export contains only authorized demonstration records and that it imports successfully into an empty database. This guide does not contain a database dump or any passwords.

### 3.2 Files you should NOT share

- The real `.env` file (contains private keys, database and email credentials).
- `venv/`, `venv-notebooks/`, `__pycache__/` or other machine-specific cache folders.
- Real admission documents or screenshots showing OTPs and passwords.
- Database backups containing real personal records, access codes or live OTPs.
- Your editor settings or credentials.

A blank VS Code installation is fine. You will create your own Python environment instead of copying someone else's.

---

## 4. Install the software from scratch

If a program is already installed, verify it and skip its installation. All of these steps are done once per computer.

### 4.1 Install Python 3.11

Use the same Python version family as the original working project (Python 3.11; the owner's VS Code showed 3.11.9).

1. Go to [Python Windows downloads](https://www.python.org/downloads/windows/).
2. Download a suitable 64-bit Python 3.11 Windows installer. Use a supported patch release if available for your computer.
3. Run the installer. Select **Add Python to PATH** if the option is shown. Include the Python launcher if offered.
4. Finish the installation. Close and reopen any terminal.
5. Open Windows PowerShell (Start menu).
6. Type the command and press Enter:

```powershell
py -3.11 --version
```

Expected: a line beginning with `Python 3.11.`. Do not install Python packages globally yet. If `py` is unavailable, try `python --version` and confirm it is 3.11.

### 4.2 Install Visual Studio Code

1. Go to [VS Code downloads](https://code.visualstudio.com/download).
2. Download and install the Windows version.
3. Open VS Code.
4. Open **Extensions** using the left sidebar or Ctrl+Shift+X.
5. Search for and install the Microsoft extensions below.

| Extension name | Extension ID | Why |
|---|---|---|
| Python | `ms-python.python` | Python execution and interpreter selection. |
| Pylance | `ms-python.vscode-pylance` | Code suggestions and Python analysis. |
| Jupyter | `ms-toolsai.jupyter` | Opening and running notebook cells. |

The first two are for Python development. The Jupyter extension is needed for the notebooks, not to open the website. A terminal is included in VS Code; no separate terminal extension is required.

### 4.3 Install MySQL

1. Download MySQL Community Server 8 for Windows using the [MySQL downloads](https://dev.mysql.com/downloads/installer/). Match the project owner's server version where possible.
2. Install the database server and command-line client. MySQL Workbench is optional and useful for viewing tables.
3. Select a local standalone server configuration. Leave the usual port at `3306` unless another MySQL server already uses it.
4. During configuration, set a private root password. Remember it; do not send it in a group chat.
5. Configure the MySQL Windows service to start, and finish the installer.
6. Open a **new** PowerShell terminal.

```powershell
mysql --version
```

Expected: a MySQL version line. If it says the command is not recognized, open **MySQL Command Line Client** from the Start menu, or add the installed server's `bin` folder to PATH and reopen the terminal. For further help: [MySQL Windows installation instructions](https://dev.mysql.com/doc/refman/8.0/en/windows-installation.html).

You do not need XAMPP, Apache, PHP, Node.js, npm, React or a separate web server. The project's Tailwind stylesheet is already built and the Flask app provides the local web server.

---

## 5. Open the project and install Python packages

### 5.1 Extract and open

1. Extract the ZIP (right-click > Extract All).
2. For an easy path, move the extracted project folder to `C:\Projects\Smart_Polytechnic_System`. Avoid editing the ZIP directly. You may choose another folder.
3. Open VS Code.
4. Click **File > Open Folder**.
5. Select the folder that directly contains `app.py`.
6. If VS Code asks about workspace trust, trust the project only if it came from your project maintainer.
7. Click **Terminal > New Terminal**.

The following commands assume you are in the project folder. Check:

```powershell
Get-Location
Get-ChildItem
```

You should see `app.py`, `templates`, `static`, `database` and the other project files.

### 5.2 Create a virtual environment

A virtual environment is a private set of Python packages for this project. This prevents other Python projects from interfering.

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python --version
```

You should now see `(venv)` at the start of the terminal prompt.

If PowerShell blocks the activation script, run the following in the **same terminal** (it applies only to the current process):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
```

Alternatively, you can use the environment without activating it, by replacing `python` with `.\venv\Scripts\python.exe` in the commands below.

Press Ctrl+Shift+P, select **Python: Select Interpreter**, and choose the interpreter inside this project's `venv\Scripts\python.exe`. Keep using that interpreter.

### 5.3 Install packages

Use the owner's latest complete, nonempty `requirements.txt` as the first choice. This installs the project's Python dependencies in one command.

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

Expected from the final command: `No broken requirements found.`

If the complete requirements file is unavailable or empty, use the provided companion file instead:

```powershell
python -m pip install -r requirements-runtime.txt
python -m pip check
```

Do not install both sets just to be safe. The curated companion list contains the reported runtime versions from the owner's working environment and the tested Flask-Limiter version. The complete clean installation of that alternative has not been independently verified on your laptop. If a pinned version is unavailable, send the error to the maintainer instead of changing ML package versions randomly.

### 5.4 Package list and purpose

These are the main dependencies. pip also installs their required supporting packages.

| Package | Pinned version | Purpose |
|---|---|---|
| Flask | 3.1.3 | Web framework |
| Flask-WTF | 1.3.0 | Forms and CSRF protection |
| Flask-Limiter | 4.1.1 | Login request rate limiting (patch tested separately) |
| Werkzeug | 3.1.9 | Web utilities and password hashing |
| Jinja2 | 3.1.6 | Dynamic HTML templates |
| WTForms | 3.3.2 | Form handling |
| mysql-connector-python | 26.10.0 | Python connection to MySQL |
| python-dotenv | 1.2.4 | Reads the local `.env` file |
| NumPy | 2.4.6 | Numerical processing |
| pandas | 3.1.2 | Tabular data processing |
| scikit-learn | 1.8.0 | Machine learning models |
| SciPy | 1.17.1 | Numerical and ML support |
| joblib | 1.6.0 | Loads saved model files |
| Faker | 40.83.0 | Supporting synthetic-data utilities |

Optional notebook packages: ipykernel 7.4.0, matplotlib 3.11.2, seaborn 0.13.2 and SHAP 0.52.0 (training metadata; not verified in the owner's present environment). See Section 17. Saved models are sufficient for website use.

### 5.5 Check which Python is running

```powershell
where.exe python
python -m pip --version
```

The project virtual environment should be the first Python path when it is active. Otherwise select and activate it again.

---

## 6. Set up MySQL and the database

**If you are demonstrating on the original working laptop:** do not import anything or reset the database. Keep your existing verified configuration and move to Section 7 (or Section 8 if already configured).

**If this is your own fresh laptop:** follow this section with the reviewed demo setup file supplied by the maintainer. A fresh install cannot be completed from only the old ZIP.

### 6.1 Log in to MySQL

In a VS Code terminal:

```powershell
mysql -u root -p
```

Type your local MySQL root password and press Enter. The password may not be displayed as you type. When you see `mysql>`, you are inside MySQL. SQL commands below must be entered there, **not** directly in PowerShell.

### 6.2 Create an empty local database

```sql
CREATE DATABASE IF NOT EXISTS smart_polytechnic CHARACTER SET utf8mb4;
USE smart_polytechnic;
SHOW TABLES;
```

If there are existing tables, stop. Do not import over them. Ask the maintainer whether to create a separate empty test database and use that name in your `.env` file.

### 6.3 Import the prepared demonstration database

Run this only in your newly created, empty database.

```sql
SOURCE C:/Projects/Smart_Polytechnic_System/database/demo_setup.sql;
SHOW TABLES;
```

Use the actual full path if you extracted elsewhere. Forward slashes work in the MySQL client. You can also open the file in MySQL Workbench and run it against the empty database after confirming the selected database.

The current schema export shown by the owner contained 22 tables. A schema-only file is different: if you only need to examine the structure on an empty disposable database, `SOURCE C:/Projects/Smart_Polytechnic_System/database/schema.sql;` can create the tables, but **do not proceed to login or assume the application works until the required data is supplied**. Never import both files over each other: the export may contain DROP TABLE statements.

### 6.4 Check data was imported

```sql
SELECT department_code, annual_demo_fee FROM departments;

SELECT academic_year, term_kind, is_current, is_demo
FROM academic_terms
WHERE is_current = 1;

SELECT role, COUNT(*) AS total
FROM users
GROUP BY role;

SELECT COUNT(*) AS catalogue_subjects
FROM subjects
WHERE curriculum_scheme <> 'DEMO';
```

Expected:

- Three programme codes (CSE, EE, PT) with valid positive simulated annual fees.
- One current academic term.
- At least one admin account; demo students and demo faculty if supplied.
- The working project had 172 curriculum subjects (71 CSE, 50 EE, 51 PT). A smaller fresh test fixture may intentionally differ. Check against the fixture documentation.

The data should also contain the correct sequence counters, verified memberships, student and faculty profiles, semester enrollments, current-term subject assignments and any sample attendance/marks/feedback intended for the demo. A table existing does not prove it has all the required records.

### 6.5 Create a local application database user

Use a limited MySQL account for the app, rather than using root for daily web requests. In MySQL, run the following after replacing the example password with a private password of your choice. If you named your database differently, use that name instead.

```sql
CREATE USER 'polytechnic_app'@'localhost'
IDENTIFIED BY 'REPLACE_WITH_PRIVATE_PASSWORD';

GRANT SELECT, INSERT, UPDATE, DELETE
ON smart_polytechnic.* TO 'polytechnic_app'@'localhost';

EXIT;
```

Do not use the literal placeholder as your password. If the account already exists, stop and check its configuration instead of resetting someone else's password. Use the same new database username and password in the project's `.env`.

**For the maintainer:** prepare a separate database containing only reviewed synthetic records and valid current-schema rows. Do not export a live database to share. If a safe separate database named `smart_polytechnic_demo` already exists, a possible export command from PowerShell is:

```powershell
mysqldump -u root -p --no-tablespaces --routines --triggers --result-file="database/demo_setup.sql" smart_polytechnic_demo
```

Review the export before sharing. Remove sensitive documents and identifiers, real emails/phone numbers, live OTPs/access digests, private credentials and inappropriate DEFINER references. Use synthetic dataset records, admin password hashes rather than plaintext passwords, valid foreign keys, membership links and fresh access codes issued on the new installation. Validate an import on an empty test database first. This command does not itself sanitize data.

After a schema change, regenerate both export files from the intended databases. To refresh the structure-only file, replace YOUR_DATABASE_NAME with the current database name and run from the project folder:

```powershell
mysqldump -u root -p --no-tablespaces --no-data --result-file="database/schema.sql" YOUR_DATABASE_NAME
```

Refresh demo_setup.sql using the reviewed synthetic-only database export command above. These commands overwrite the corresponding SQL export files, not the database itself. The updated feedback table must include the non-unique index described in Section 21.4.

---

## 7. Configure environment variables and email

### 7.1 Create a local .env file

In VS Code's file explorer, create a file named exactly `.env` at the same level as `app.py`. If you received `.env.example`, you may copy it:

```powershell
Copy-Item .env.example .env
```

Only do this if you do not already have a working `.env`. Open `.env` in VS Code.

```dotenv
SECRET_KEY=REPLACE_WITH_YOUR_OWN_RANDOM_SECRET
OTP_SECRET=REPLACE_WITH_A_DIFFERENT_RANDOM_SECRET
SESSION_COOKIE_SECURE=false
DB_HOST=localhost
DB_PORT=3306
DB_USER=polytechnic_app
DB_PASSWORD=REPLACE_WITH_YOUR_LOCAL_DATABASE_PASSWORD
DB_NAME=smart_polytechnic
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_EMAIL=REPLACE_WITH_YOUR_PROJECT_EMAIL
SMTP_APP_PASSWORD=REPLACE_WITH_YOUR_EMAIL_APP_PASSWORD
```

Replace every relevant placeholder. The database values must match Section 6. The two secret values must be different, private random strings. Generate them in the activated virtual environment:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Run twice, paste the first result for `SECRET_KEY` and the second for `OTP_SECRET`. These are individual installation secrets; you do not need the original owner's secret key. Changing a key on an existing installation can invalidate sessions or previously issued codes, so use fresh keys on a fresh demo database and issue new codes.

Keep `SESSION_COOKIE_SECURE=false` for the local HTTP address only. Production HTTPS would require different settings. Never share your filled-out file, put it into Git, or paste keys into screenshots. Make sure Windows did not save the filename as `.env.txt`.

### 7.2 Configure email delivery

Email is required for the normal online admission, verification, account request and password reset flows. You can still view existing demo accounts and records without SMTP if those accounts already exist.

1. Use a dedicated test/project Gmail account under your control, with permission to send test messages.
2. Enable 2-Step Verification and, if available on the account, create an app password using [Google's app password instructions](https://support.google.com/accounts/answer/185833).
3. Put the account's email address in `SMTP_EMAIL` and its app password in `SMTP_APP_PASSWORD` (not the normal Gmail password).
4. Use only controlled test recipients. Do not reuse a shared person's real credentials.
5. Confirm `SMTP_HOST=smtp.gmail.com` and `SMTP_PORT=465`.

If app passwords are not available for this account, ask the maintainer to configure an authorized SMTP service. Do not weaken the account's security settings to make it work.

### 7.3 Check the database and email separately

In the activated VS Code terminal run:

```powershell
python db.py
```

Expected: the database connection success message.

For an optional email delivery test, replace the address with your own controlled inbox before running:

```powershell
python -c "from mail_service import send_email; send_email('REPLACE_WITH_YOUR_OWN_EMAIL', 'Local portal test', 'This is a test message from the project.')"
```

Check your inbox and spam folder. This is a real test email, so send it only to yourself. If it fails, use the troubleshooting section before attempting admission and activation.

---

## 8. Start the project for the first time

### 8.1 Load both ML models

```powershell
python -c "from ml_service import load_model; load_model('risk'); load_model('sentiment'); print('Both ML models loaded successfully')"
```

Expected: `Both ML models loaded successfully`. Keep the model files and Python library versions used for the saved models. You do not have to open or run the training notebooks.

### 8.2 Start the Flask server

```powershell
python app.py
```

Look for a local server address similar to:

```text
Running on http://127.0.0.1:5000
```

Leave this terminal running. Open Chrome, Edge or Firefox and enter [http://127.0.0.1:5000/](http://127.0.0.1:5000/).

You should see the login/home page, logo, programme details, navigation and public options for admission, account request, activation and password reset. A user can browse those public pages without signing in.

Use Ctrl+C in the terminal to stop the server. To start again the next day:

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

MySQL must be running too. No Live Server extension or separate frontend command is needed. The local address works on this computer; do not expose it to the internet.

### 8.3 Sign in as the administrator

Ask the maintainer for the approved local demo admin username and password privately. The usual admin username is `admin`, but the password is not in this guide.

- Enter the credentials and click Sign In.
- The admin dashboard should open.
- If you are authorized to reset the existing demo admin password on your **own disposable installation**, stop the server and use `python reset_admin_password.py`. Follow its prompts, choose a strong password (12–128 characters for the updated script), then restart. This script resets an existing account; it does not create one.
- Do not reset the original working installation's password without permission.

---

## 9. Prepare for testing

The following tests are written as instructions for a human tester. A test has a **step** (what you do) and an **expected result** (what should happen). Mark PASS only when you observe that result. Mark FAIL or BLOCKED otherwise and note the error.

### 9.1 Test data

Use a separate disposable local database copy preferably containing sample data. You need:

- One existing admin account.
- One existing sample student with previous marks and attendance (for quick testing).
- One existing faculty account allocated to a current-term subject shared by that student.
- One new synthetic applicant, one new synthetic faculty member, and controlled email addresses for testing OTPs.
- A current academic term and at least one valid compulsory subject in its semester.
- Fake image/PDF documents prepared for admission testing (see below).

Record the sample applicant's reference, student roll number, faculty employee ID and generated usernames in a private test note. Do not record passwords, OTPs or access codes in the test report.

### 9.2 Keep two roles open

Open the admin in a normal browser window. Use a private/incognito window or a different browser profile for a student. For faculty use another separate profile, or log out of the student first. Tabs of the same browser profile share the same login session. Two ordinary tabs do not create two independent accounts.

### 9.3 Important order

1. Verify that existing sample users work.
2. Test new admission and account activation.
3. Test faculty invitation, then subject allocation.
4. Use faculty attendance/marks and verify the results as a student.
5. Check feedback and its ML result.
6. Test edit/deactivation/deletion only on disposable test accounts.
7. Perform academic term advancement and login-rate-limit tests last, on a backup/test database.

Never advance the real demo term, delete the main sample accounts, or overwrite trained models just before the demonstration.

## 10. Test the admission process

**Purpose:** A new student should be able to apply for a diploma without having a portal account. The administrator checks the application before that student is allowed to request an account.

### 10.1 Prepare safe sample documents

Create dummy files using Paint (save as JPG or PNG) and Notepad or Word (print to PDF). Write "SAMPLE — FOR TESTING ONLY" on each. These do not need to contain real personal information. Prepare:

- Photograph (JPG/JPEG/PNG).
- Signature image (JPG/JPEG/PNG).
- Sample government identity document (PDF).
- Sample Class 10 marksheet (PDF).
- Sample Class 10 passing certificate (PDF).
- Other applicable sample certificates only if testing Class 12, reserved categories or disability-related selections.

The reviewed code limits each uploaded file to 2 MB and the complete request to 25 MB. Use small files and the supported format. Do not use actual identity documents, signatures or marksheets.

### 10.2 Fill an application

**Browser:** public login page, not the admin portal.

1. Click the online admission/application link.
2. Fill the personal information: fictional full name, date of birth, gender, nationality, relevant parent/guardian information and a valid-format test contact number.
3. Enter a controlled email address which you can access.
4. Use **Send OTP**. Open your email, enter the code on the form, and click **Verify Email**. Verification must succeed.
5. Fill the permanent address, district, state, six-digit PIN and correspondence address. If the addresses are the same, use that checkbox.
6. Select a programme such as Computer Science & Engineering. Fill previous institute, Class 10 board, passing year, roll number and valid percentage. If testing Class 12 qualifications, enter all relevant fields; otherwise leave optional qualification fields appropriately blank. Select category/disability options appropriate to your sample case.
7. Upload the sample documents. The form should require the relevant files.
8. Review the simulated annual fee, select the payment and declaration checkboxes and click **Pay & Submit Application**.
9. Save the application reference privately from the confirmation/email. No real money is required.

**Expected:** Email becomes verified before submission; the application is accepted only after the required fields and samples are present. New applications should appear as Pending with simulated payment recorded. The applicant is not yet a portal user.

### 10.3 Test invalid inputs

Try these on a blank test application (do not create duplicate valid submissions).

| Test | Expected |
|---|---|
| Skip required fields | Form rejects submission or indicates what is missing. |
| Submit without verified email | Verification is required. |
| Enter wrong OTP | Verification fails; no account or admission is created. |
| Enter invalid marks percentage or PIN | The value is rejected. |
| Missing required sample certificate, wrong file format or file over limit | Validation rejects the upload/submission. |
| Use the same email to submit another application while the original is pending, approved or confirmed | Duplicate application is blocked. |

The admission verification OTP is normally valid for 10 minutes; resending has a 60-second interval, and a verified admission email challenge is time-limited. Do not repeatedly send codes just to test the screen.

### 10.4 Review applications as admin

1. In the admin browser, sign in and check the sidebar next to **Admission Management**.
2. Wait for the notification badge to update (about 15 seconds when online), or refresh the page.
3. Click **Admission Management**.
4. Filter by Pending, find the new application and click **View**.
5. Review the submitted personal, contact, academic and programme details.
6. Open each sample document through the admin document link. Confirm it is accessible to the admin.
7. Review the simulated payment state.
8. Click **Approve & Confirm Admission** (the paid application path). If your application was an older unpaid one, use the displayed review and simulated payment path instead.

**Expected:** A newly paid application becomes Confirmed. The system creates the institutional student record, membership, annual enrollment and roll number, and sends the appropriate admission/access information by email. The student has not yet set a portal password. The confirmation should not generate an account activation OTP.

Roll numbers follow department sequences, for example `NP-CSE-104` (your number will be different). Confirmed and rejected applications are excluded from the admission notification count.

### 10.5 Track the application as the applicant

1. Open the public page and use **Track Application**.
2. Enter the application reference and the registered email.
3. Request the verification OTP and enter the correct code.
4. Open the application status. It should agree with the admin result.
5. If an older application is approved but unpaid, use the displayed **Complete Demo Payment** action and follow the confirmation steps.
6. For a confirmed application with an unused access code, use **Resend Access Code** if you need to test a fresh code. Wait for the resend interval. This code is different from the OTP.

**Expected:** An unrelated email/reference or invalid OTP must not give access to the application. A confirmed student receives the institutional ID and private access code. A fresh access code is single-use and normally expires after seven days; resending is limited. Keep it private.

### 10.6 Test rejection

Use another disposable test application.

1. In Admission Management, open the application.
2. Choose Reject and provide the reason required by the form.
3. View the status as applicant through the tracking workflow.

**Expected:** Status becomes Rejected, the decision is recorded, and there is no portal account for that rejected application. Where applicable the simulated payment status is adjusted; no real refund/payment takes place.

---

## 11. Test account requests and activation

**Purpose:** Admission confirmation or faculty invitation establishes eligibility to join the institution. It does not automatically create login credentials. An additional admin-approved account request and email activation are needed.

### 11.1 Submit an account request as the admitted student

1. Open the public login page in the applicant browser.
2. Click **Request for Account** / **Request Account Access**.
3. Enter the newly assigned institutional ID.
4. Enter the registered email used during admission.
5. Enter the private institutional access code received after confirmation.
6. Submit **Request Account**.

**Expected:** A valid request is created for the verified institutional member, with Pending status. The access code cannot be reused to create another independent request. An invalid ID/email/code is rejected.

### 11.2 Review as the administrator

1. Check the Account Requests badge in the admin sidebar.
2. Open **Account Requests**.
3. Select the Pending filter if necessary.
4. Check the person's institutional ID, name, role, department, registered email and email verification status.
5. Click **Approve** on the correct verified request. If verification is incomplete, the approval should not proceed.
6. Review the updated status. An approved request says Awaiting activation.
7. Check the applicant's inbox.

**Very important expected result:** The approval email should say that the request has been approved and explain how to activate the account. It must **not** contain an activation OTP. The student should receive an activation OTP only after deliberately clicking the button to send it.

If approval sends an OTP immediately, record a failure and tell the maintainer: this is the exact issue the updated activation flow was designed to fix.

### 11.3 Activate the account

1. In the applicant browser, return to the login page.
2. Click **Activate Account**.
3. Enter the institutional ID and registered email.
4. Click **Send OTP** (or the equivalent send/resend button).
5. Open the inbox and enter the six-digit activation OTP.
6. Complete OTP verification.
7. Enter a password of your choice, 12–128 characters, and enter the same password in the confirmation field.
8. Submit the activation form.
9. Find the new username shown/provided in the activation confirmation email. Normal activation creates a unique name-based username; it may add a suffix if the name is already used.
10. Return to Sign In and sign in using the generated username and the chosen password.

**Expected:** OTP arrives only following the explicit send action. The code normally expires in 10 minutes, cannot be used indefinitely, and is protected by resend/attempt limits. The account request becomes Activated. The admin's User Management and Verified Members screens show the corresponding active account. The correct student dashboard opens.

The password should not be emailed. Do not copy any code or password into a screenshot/test report.

### 11.4 Other account request checks

| Test | Expected |
|---|---|
| Request with someone else's email or wrong code | Rejected without creating an account. |
| Activate before admin approval | Not allowed. |
| Wrong, expired or exhausted OTP | Activation fails; request a fresh code when allowed. |
| Passwords do not match or are too short | No account activation. |
| Try the same completed request/code again | No second account is created. |
| Reject another disposable request as admin | It becomes Rejected. If eligible, the admin may reconsider and approve it. |
| Filter Approved, Rejected and Activated | Only the corresponding requests appear. |
| Open Verified Members | Membership and account status correspond to the same person/request. |

---

## 12. Test the administrator portal

The administrator is responsible for managing the institution. Use the sidebar to open each of these screens.

### 12.1 Admin Dashboard

1. Sign in as admin and open Dashboard.
2. Compare student, faculty, programme and subject counts with the sample database.
3. Look at the feedback sentiment summary and the available management sections.

**Expected:** The admin can see institution-level statistics. Counts depend on the currently loaded database; new demo rows can change them. This is not a student or faculty dashboard.

### 12.2 User Management — search and filters

1. Open **User Management**.
2. See Registered Users with name, username, institutional ID, role, department, email and account status.
3. Search for one known name, username or institutional ID.
4. Choose Students or Faculty from the role filter and search again.
5. Search for a name that does not exist.

**Expected:** Correct results, matching count and a no-results message when appropriate. The email column should no longer show the redundant "Demo only — no OTP" text beneath sample email addresses. The absence of that label does not make an illustrative email verified or usable for OTP delivery.

### 12.3 Directly add a student or faculty user

This is an administrative alternative to the normal admission/invitation request flow. It does not automatically prove that a supplied email belongs to that person.

1. Use **+ Add Student** (or **+ Add Faculty**).
2. Enter a synthetic name, chosen unique username, department, password, and the role-specific semester or designation.
3. Complete the required confirmation fields/checkboxes. An email field may be optional; if used, use an authorized test email.
4. Submit and check the new entry in User Management.
5. Test login in a separate browser profile.

**Expected:** The appropriate profile and account are linked and assigned a unique institutional ID. The account should appear under the correct role/department. Duplicate usernames or invalid data should be rejected. An unverified email must not qualify as verified for password reset.

Use the full public admission/invitation flow for the main demonstration; direct creation is an additional administrator tool.

### 12.4 Edit an existing user

1. Locate a disposable account with a linked institutional membership.
2. Use the edit action in User Management.
3. Change its name or username to a different permitted value; for faculty, update designation if offered.
4. Save. Check the table and the person's profile after signing in.
5. Attempt a duplicate username on a disposable account.

**Expected:** Supported details are updated consistently; a duplicate username is rejected. Department, registered email and semester are not general editable fields in this form. Their special workflows preserve academic integrity. Changes to usernames/status may invalidate old login sessions.

If the edit option is absent or the template is empty, check that you have the owner's updated `admin/edit_user.html` and latest `app.py`, not an older ZIP.

### 12.5 Deactivate and reactivate

1. Open Edit User for a disposable test account.
2. Set it to Inactive and save.
3. Attempt to sign in to that user in a separate browser, or refresh an existing session.
4. Restore Active and test again with its current credentials.

**Expected:** Inactive users cannot sign in or keep using protected pages after session validation. Reactivation restores access if other requirements are met. Records remain in the database.

### 12.6 Delete a test user

**Warning:** Deletion is permanent and can remove associated personal and academic records. Do this only on a disposable account in a test database.

1. Click the delete/trash icon next to that account.
2. Confirm that the modal shows the correct user's name.
3. Click Cancel. Verify the account still exists.
4. Open the modal again and confirm deletion.
5. Search for the deleted account, and try that user's old login.

**Expected:** Cancel does nothing; confirmed deletion removes the appropriate account and associated records. Old credentials no longer grant access. Do not delete a primary demo student/faculty or a real account to test this.

### 12.7 Verified Members directory

1. Open **Account Requests**.
2. Use the **Verified Members** navigation button/link added to the requests screen.
3. Search by name, institutional ID or username.
4. Filter members by Students/Faculty and by Active, Inactive or Not Activated.
5. Compare a recently confirmed student or invited faculty who has not yet activated with an activated member.

**Expected:** Institutional membership and login status are separate. A verified member may have No request, Pending, Approved, Rejected or Activated request status, while account status is Not Activated, Active or Inactive.

The directory does not replace the account request approval screen; it helps the admin see who belongs to the institution.

### 12.8 Notification badges

The red numbered circles beside the admin sidebar items are reminders of actionable work, not total historical records.

| Sidebar item | Counted records |
|---|---|
| Admission Management | Pending and Approved applications not yet confirmed or rejected. |
| Account Requests | Pending account requests waiting for admin review. |

For example: 7 admission records, with 2 Confirmed, 1 Rejected, 2 Pending and 2 Approved, should show **4**. Confirmed/rejected items no longer require the same action. If all seven records except two confirmed are still unresolved, the count would be 5; the actual count depends on status.

1. Leave the admin page open in one browser.
2. Create a new eligible application or account request in a different browser profile.
3. Wait about 15 seconds or refresh. Check the relevant badge increases.
4. Resolve that specific item and check again.
5. When no items remain, the badge is hidden. Large values may show 99+.

**Expected:** The counter matches the database status, changes automatically while a logged-in admin has the page open, and is not visible on other roles. Opening the sidebar item alone does not resolve a record.

### 12.9 Subject Allocation

Faculty can teach only the subjects assigned for the current academic term. An activated faculty account does not automatically have a timetable or teaching subjects.

1. Open **Subject Allocation**.
2. Check the academic term and select department.
3. Select an eligible semester for the current Odd/Even term.
4. Find a curriculum subject that has students enrolled.
5. Choose an active faculty member of that department from the available dropdown.
6. Save the allocation. If moving an already allocated subject, review and confirm the change.
7. Sign in as that faculty member and check the subject appears in the faculty dashboard/attendance or marks selection.
8. Sign in as an enrolled student and check the assigned faculty in My Subjects.

**Expected:** The current-term allocation is visible to the relevant faculty and students. Cross-department or inactive faculty selection is not permitted. Reassignment/removal with unfinalized attendance may be blocked. Previous finalized attendance, marks and feedback should not be silently reassigned or erased.

To test a newly added Electrical Engineering faculty, filter EE and choose a current eligible EE subject. Select an enrolled class rather than a subject with zero students. Subject lists and availability depend on your current database.

Academic Management (semester advancement) is tested separately in Section 18 because it changes term and enrollment data.

---

## 13. Test faculty onboarding

**Purpose:** Faculty should not be able to claim an arbitrary institutional identity by signing up themselves.

1. Sign in as administrator.
2. Open **Account Requests > + Invite Faculty**.
3. Fill a fictional faculty name, department (for example, EE), designation (for example, Lecturer), and a controlled registered email.
4. Check the confirmation that the person is an authorized institutional member.
5. Submit.
6. View the assigned faculty employee ID and check the invitation email. An example pattern is `NP-FAC-EE-007`; the actual suffix depends on the department sequence.
7. Check Verified Members and/or Faculty Onboarding. Until activation, the membership may be present without an active login account.
8. If needed, use the displayed resend invitation/access-code action once the cooldown allows it. Do not reuse an already consumed code.
9. In a separate browser, complete the same **Request Account Access -> Admin Approve -> Activate Account** workflow described in Section 11 using that faculty employee ID, registered email and access code.
10. Log in using the generated faculty username/password.
11. As admin, use Subject Allocation to assign an eligible class to the new faculty member.

**Expected:** The invited faculty member can activate one account after verification and approval, is listed under the correct department, and initially may have zero subjects. After allocation, the class is available. A repeated or invalid invite/account code should not create duplicate identities. The approval mail must not send the activation OTP until specifically requested.

---

## 14. Test the faculty portal

Use either the newly activated and allocated faculty account or a preloaded sample faculty account. Keep a known enrolled student ready to verify changes.

### 14.1 Faculty Dashboard

1. Sign in as faculty.
2. Check the greeting, name, department/current term, assigned subjects and available overview.
3. Open each sidebar option: Attendance Management, Marks Management, Student Performance, Feedback Analysis, My Profile.

**Expected:** Only faculty-level teaching data and faculty navigation are available; no administrator functions. A new faculty member with no allocations may have an empty subject list until admin allocates one.

### 14.2 Attendance Management

1. Open **Attendance Management**.
2. Select an assigned subject with enrolled students.
3. Select today's class date (not a future date).
4. Choose a period between 1 and 12 that has not already been used for a conflicting class.
5. Click **Load Students**.
6. Confirm the list belongs to the chosen class.
7. Mark each student Present or Absent. Use the Mark all Present or Clear selections buttons if available, then adjust one student's status manually.
8. Review all entries; check the confirmation box.
9. Click **Save and Finalize Attendance**.
10. Look at **Recent Attendance Sessions** (up to 20 recent records for the current term).
11. Click **View** on the session you just recorded.

**Expected:** The session is recorded and finalized. The finalized data is read-only rather than silently editable. The next time the student opens My Attendance, attendance and counts reflect the new record. Status should be Finalized without the redundant "(Demo)" suffix in the updated template. Any maintained notice must accurately identify sample/illustrative records.

Test another independent period if needed. Do not create multiple duplicate sessions to test a percentage.

### 14.3 Attendance validation

| Test | Expected |
|---|---|
| Choose unallocated subject | Faculty cannot record another faculty member's class. |
| Future date, invalid period | Rejected. |
| Omit a required student status or confirmation | Cannot finalize incomplete attendance. |
| Repeat same subject/date/period or a conflicting slot | Existing session is reused/read-only or duplicate/conflict is rejected; no duplicate final record. |
| Attempt to change finalized attendance | Not allowed through the normal entry form. |

Example mathematics: if a student has attended 3 of 4 recorded and eligible classes, their attendance is 75%. Overall percentages are calculated from recorded eligible classes; they are not obtained by treating missing classes as absences.

### 14.4 Marks Management

1. Open **Marks Management**.
2. Choose an allocated subject with enrolled students.
3. Load the students.
4. For the chosen test student, enter G1 internal marks (for example, 12), G2 internal marks (for example, 15), and final marks only if you intend to record them (for example, 68).
5. Review the table, complete the required confirmation and save.
6. Reload the page and verify the saved marks.
7. Sign in as that student and open **My Results** and **Academic Progress**.

**Expected:** The student's result shows the recorded marks for that subject/current term. G1 and G2 each accept whole numbers from 0 to 20. Final marks accept 0 to 100 with up to two decimal places. A blank mark means no mark has been recorded; it should not become zero by accident. Use the explicit clear action for existing marks only when authorized to remove them.

Test invalid values such as G1 = 21, negative values or final marks > 100 on the form. These should be rejected. The application also protects against stale simultaneous changes to a marks sheet. If a page has become outdated, reload and review before saving.

### 14.5 Student Performance

1. Open **Student Performance**.
2. Select an allocated subject and load its performance.
3. View student counts, available marks, attendance and academic-risk indicators.
4. Find a preloaded student with sufficient model inputs.
5. Compare against a newly admitted student with no recorded assessments.

**Expected:** The faculty can see performance for their teaching subject. The model uses available supported inputs; students lacking required data may be shown as Not Available. The result is a decision-support indication, not an official pass/fail decision.

### 14.6 Feedback Analysis

1. Use an enrolled student in a separate profile to submit two different feedback comments for the same allocated subject (Section 15.7).
2. In faculty portal, open **Feedback Analysis**.
3. Choose the subject and sentiment filters.
4. Review total feedback, positive/negative/neutral distribution and comments.

**Expected:** Both feedback entries appear for the appropriate faculty member, with their own saved sentiment classifications. The feedback count increases by two; this counts submissions, not unique students. Faculty are not shown students' names, roll numbers or submission times in the reviewed feedback view. Do not assume comments can never reveal the author; avoid personal details in feedback text.

Sentiment is a model prediction and can be wrong. Do not judge a teacher's performance solely from the ML label.

### 14.7 My Profile

1. Open **My Profile**.
2. Check faculty name, employee ID, department, designation, username, contact/account status and role.
3. Check that the identity is that of the current faculty session.
4. Try a normal edit; the profile is read-only and tells the user to contact admin for changes.

**Expected:** The updated UI uses suitable email/account labels without repeatedly printing "Demo" next to every field. Verification status remains truthful: an illustrative email is not a verified delivery address.

---

## 15. Test the student portal

Sign in as a preloaded student to see existing academic data. Then repeat with the newly admitted student to understand how the new-account state differs.

### 15.1 Student Dashboard

1. Open Dashboard.
2. Verify the greeting uses the correct full name.
3. Verify department, semester, roll number, academic year and Odd/Even term.
4. Check Enrolled Subjects, Overall Attendance, Average Final Marks and Classes Attended.
5. Compare the counts with My Subjects, My Attendance and My Results.

**Expected:** Values reflect the student and current term. A new student may see N/A because classes or marks have not yet been recorded. That is not a zero score or a failed subject. Sample students with historical data should show recorded values. The updated notice can describe illustrative academic records without repeating the long earlier demonstration wording.

### 15.2 My Subjects

1. Open **My Subjects**.
2. Verify the enrolled subject codes, names, semester, course type/other displayed information and assigned faculty.
3. Compare one subject against the admin's current Subject Allocation record.

**Expected:** You see your own current enrolled curriculum subjects, not every subject in the department. Missing faculty allocation is shown appropriately until an admin assigns it.

### 15.3 Syllabus

1. Open **Syllabus**.
2. Select a semester from 1 to 6.
3. Open the available PDF for your department and chosen semester using the displayed link.
4. Test another semester and confirm the PDF corresponds to it.

**Expected:** The PDF opens/downloads from the packaged syllabus files. The project included 18 semester/programme PDFs with different curriculum scheme labels (including NEP and older schemes). These are the bundled reference documents; do not assume every PDF represents the newest formally approved syllabus. Keep `static/syllabus/` with the project.

### 15.4 My Attendance

1. Open **My Attendance**.
2. Check classes conducted, attended, absent and the percentage by subject where displayed.
3. Identify the subject recorded in Section 14.2.
4. Refresh the page after the faculty finalizes the class.

**Expected:** The correct student's counts reflect available finalized attendance. If faculty marked that student Present, the attended count increases; if Absent, it does not. A student cannot record or edit attendance.

### 15.5 My Results

1. Open **My Results**.
2. Find the marked subject.
3. Compare G1, G2 and final marks with the faculty page.
4. Check another subject lacking marks.

**Expected:** Recorded values match; unrecorded marks are shown as unavailable/blank as designed, not automatic failure. A student cannot edit marks or see another student's private results.

### 15.6 Academic Progress

1. Open **Academic Progress**.
2. Review the attendance/marks summaries and available charts.
3. Read the academic-risk level and recommendation if available.
4. Compare a sample student with recorded internal marks and profile inputs against the new student without enough data.

**Expected:** The screen combines the current student's academic information and prediction results. Where required inputs are missing, the risk result may be unavailable. A risk level is an estimated support signal, not a guaranteed future result. See Section 16 to explain this scientifically.

### 15.7 Faculty Feedback

1. Open **Faculty Feedback**.
2. Choose an enrolled subject with assigned active faculty.
3. Type an honest synthetic comment, at least 10 and no more than 1000 characters.
4. Submit it.
5. Select the same subject again and submit a different comment. There is no per-day or per-term submission limit.
6. Open **My Submitted Feedback** and verify that both comments appear as separate records with submission date and time and their own saved AI sentiment labels.
7. Sign in as the assigned faculty and check Feedback Analysis for both entries.
8. Return to the student dashboard and verify that the enrolled-subject count, attendance, average marks and academic-risk inputs have not changed merely because more feedback was submitted.
9. Try an empty/too-short comment or a subject that the student is not enrolled in; invalid submissions should be rejected.

**Expected:** Each valid submission is stored independently with its sentiment (Positive, Negative or Neutral when classification succeeds; Not analysed if unavailable). The same eligible subject remains selectable after submission, and earlier feedback is preserved. The faculty receives the separate entries in the feedback analysis. Feedback cannot be submitted for an unrelated subject. Feedback is linked to the faculty at the time of submission. Multiple entries do not duplicate enrollments, attendance, marks or progress statistics. Submit constructive, relevant feedback rather than repeated spam.

Sample comments you can use on the same eligible subject, on different eligible subjects, or with different students:

- Positive: "The teacher explains difficult concepts clearly and answers questions patiently."
- Negative: "The explanations are confusing and my questions are often left unanswered."
- Neutral: "The class covered the planned chapter and used the available notes."

The expected classification is a human interpretation, not a guarantee of model output. Record the actual prediction and report mismatches.

### 15.8 My Profile

1. Open **My Profile**.
2. Check name, roll number, department, semester, username, email and role.
3. Confirm details agree with the admission and institution records.
4. Confirm that the profile is read-only.

**Expected:** Only the current student's own data is displayed. Contact administrator for corrections rather than editing identity details by yourself.

---

## 16. Understand and test the machine learning models

Two trained models are already saved in `models/`. The Flask app loads them through `ml_service.py`. Think of a model as a function that uses patterns learned from training data to make a prediction on new inputs.

### 16.1 Academic risk prediction

**What is the problem?** A teacher may have many students and would like to identify who might need extra academic support.

**Model:** Random Forest classifier. It combines predictions from many decision trees.

**Training source:** UCI Student Performance mathematics dataset; the notebook uses historical outcomes. G3 below 10 out of 20 is the training definition of risk. The model is not trained on a representative cohort of Nalbari Polytechnic students.

| Input | What it means |
|---|---|
| G1 | First internal marks, 0–20 |
| G2 | Second internal marks, 0–20 |
| failures | Previous academic failures from the student's profile |
| studytime | Study-time category from the student's profile |

The backend maps the profile and current subject marks to the model's expected features. It evaluates eligible subjects separately, which is why the student's highest subject risk can drive the overall displayed level.

- Low: model probability below 30%.
- Medium: 30% to below 70%.
- High: 70% or more.

Missing required inputs are not made up. The website may display an unavailable result. If final marks already exist, the risk indicator is a retrospective support signal, not a prediction before the exam. The thresholds are model display rules, not college grading policy.

Stored notebook evaluation: approximately 88.61% accuracy, 82.35% F1 and 0.9699 ROC-AUC on a 79-row test split. These figures describe that notebook's test data, not validated accuracy on new local students. The high score does not guarantee the same accuracy for polytechnic students.

**Technical quick test** (second terminal, activated environment):

```powershell
python -c "from ml_service import predict_academic_risk; p={'previous_failures':1,'studytime':2}; s=[{'subject_id':1,'subject_code':'TEST','subject_name':'Test Theory','course_type':'theory','G1':4,'G2':6,'final_marks':None}]; print(predict_academic_risk(p,s))"
```

This runs a sample prediction without changing database records. Check that the model produces an assessment or an informative unavailable state rather than crashing. Actual risk scores depend on the saved model. Use a complete preloaded student profile to demonstrate the result in the browser.

**Simple explanation for a presentation:** "The academic risk model analyses internal marks, previous failures and study-time information. It helps identify students who may need support; it does not decide whether they pass or fail."

### 16.2 Feedback sentiment analysis

**What is the problem?** Reading every feedback comment manually is time-consuming, so the system helps group comments into broad categories.

**Model:** TF-IDF text features with Logistic Regression classification. TF-IDF converts important words into numerical features; Logistic Regression uses these features to predict a sentiment class.

**Classes:** Positive, Negative and Neutral. The model metadata/notebook records 1,061 cleaned examples (548 positive, 414 negative, 99 neutral). The smaller number of neutral examples is one reason neutral classification may be weaker.

Stored evaluation: approximately 67.14% accuracy, 58.24% macro F1, and 32% F1 for Neutral. During review, some clearly negative examples were incorrectly classified as Positive. A proposed sentiment retraining/improvement was deferred.

```powershell
python -c "from ml_service import predict_sentiment; print(predict_sentiment('The teacher explains difficult topics clearly.')); print(predict_sentiment('The teaching is confusing and my questions are ignored.')); print(predict_sentiment('The class covered the planned chapter.'))"
```

Observe what the model predicts for each sample. This does not insert feedback into MySQL.

**Expected:** The app can load and run the model. Correct classification is a separate quality test; if a negative review is misclassified, report the problem instead of treating it as a pass. Human staff should read feedback in context.

**Simple explanation for a presentation:** "The feedback model reads the text and predicts whether the comment expresses a positive, negative or neutral sentiment. The result helps summarize feedback, but the model is imperfect."

### 16.3 What not to do

- Do not retrain the models just to start the website.
- Do not install a newer scikit-learn version randomly; saved model compatibility matters.
- Do not delete the metadata or background CSV files in `models/`.
- Do not load unknown models from other people; joblib/model files must come from a trusted project source.
- Do not claim these models have been certified on real institutional records.
- Do not use ML predictions as the sole basis for academic or employment decisions.

---

## 17. Open and understand Jupyter notebooks

This section is optional for running the website, but important to understand the AI/ML portion of the project. You can open notebook files even if you have never used Jupyter.

### 17.1 Create a separate notebook environment

Keep the working Flask environment unchanged. In a new VS Code terminal, from the project root:

```powershell
py -3.11 -m venv venv-notebooks
.\venv-notebooks\Scripts\python.exe -m pip install --upgrade pip
.\venv-notebooks\Scripts\python.exe -m pip install -r requirements-notebooks.txt
.\venv-notebooks\Scripts\python.exe -m pip check
```

The companion notebook requirements file includes runtime dependencies, ipykernel, matplotlib, seaborn and the SHAP version recorded in training metadata. SHAP installation in the original Windows environment was not confirmed. If pip reports that a version does not support Python 3.11, stop and ask the maintainer to validate a compatible notebook-only environment; do not change the `venv` used by the website.

The Jupyter VS Code extension is not a replacement for Python packages. The `ipykernel` package lets VS Code execute Python notebook cells; a separate Jupyter server is not required for this workflow.

### 17.2 Open a notebook

1. Make sure the Microsoft Jupyter extension is installed (Section 4.2).
2. In VS Code Explorer, expand `notebooks/`.
3. Open `academic_risk.ipynb` or `feedback_analysis.ipynb`.
4. At the top right click **Select Kernel > Python Environments**.
5. Select `venv-notebooks\Scripts\python.exe`.
6. If VS Code asks to install a kernel package, make sure it uses that environment, not the global Python installation.
7. A notebook has Markdown cells (explanations) and code cells (Python). Use Shift+Enter to run one selected cell.

For details: [VS Code Jupyter kernel guide](https://code.visualstudio.com/docs/datascience/jupyter-kernel-management).

### 17.3 Check the notebook's working directory

The training notebooks use relative paths like `../datasets/` and `../models/`. They should run with the notebook folder as the working directory.

You can add a temporary code cell at the top:

```python
from pathlib import Path
print(Path.cwd())
```

If it prints the project root rather than the notebooks folder, run this once in the notebook:

```python
%cd notebooks
```

Check the path:

```python
from pathlib import Path
print(Path("../datasets/raw/student-mat.csv").exists())
print(Path("../models").exists())
```

Expected: True if the corresponding files/folders are present. If False, check the actual working directory and dataset files. Do not repeatedly run `%cd notebooks` or move the datasets around blindly.

### 17.4 Read the notebook in this order

| Stage | What you should understand |
|---|---|
| Imports | Which Python libraries the notebook uses. |
| Dataset loading | Reads source files into dataframes. |
| Data cleaning | Handles missing or invalid records, prepares input features/text. |
| Exploratory analysis | Uses counts, charts and distributions to understand the data. |
| Train/test split | Separates learning data from evaluation data. |
| Feature preparation | Selects numerical features or transforms text into TF-IDF. |
| Training | Random Forest for academic risk; Logistic Regression for sentiment. |
| Evaluation | Accuracy, precision/recall/F1, confusion matrix and other relevant metrics. |
| Saving | Writes trained artifacts and metadata for the Flask website. |

First open the notebook and read its existing output. If you execute cells, use a disposable copy of the project/models folder. **Do not click Run All on the only copy of the working project.** The saving cells may overwrite the model files the Flask site uses. Retraining and comparing results should happen separately.

---

## 18. Test academic term management

**Perform only after making a backup and preferably in a separate disposable database.** This feature changes the current academic term and student enrollment. It is not necessary to advance the term during a normal demonstration.

### 18.1 Understand semesters

| Term | Eligible semesters |
|---|---|
| Odd | 1, 3, 5 |
| Even | 2, 4, 6 |

The project tracks academic years, a current term, individual term runs, student participation and subject enrollment. Each new term has its own academic records. A faculty assignment is term-specific.

### 18.2 Review the current term

1. As admin, open **Academic Management**.
2. Check the year, current term and enrollment/eligible student list.
3. Inspect the displayed semester advancement and hold options.
4. Check if there are unfinished attendance sessions. Finalize them through the proper faculty workflow before attempting advancement.

**Expected:** The current year/term matches the dashboards. Only one term is current.

### 18.3 Advance a disposable test term

1. Select only the students you intend to advance.
2. Review the transition and confirmation.
3. Enter the requested confirmation word `ADVANCE` and submit.
4. Check the new current term and sample student semesters.
5. Sign in as an advanced student and look at new-term subjects and records.
6. Open Subject Allocation as admin to confirm which teaching assignments are now required.

**Expected:** Eligible selected students progress to the next semester; unselected eligible students can be held back. Students completing semester 6 can complete their programme. The appropriate compulsory subjects are enrolled. Old records remain associated with their original term, and new-term records are not copied across as if they were new attendance or marks. New allocations may be needed. Open attendance sessions and invalid confirmations should prevent unsafe advancement.

### 18.4 Resume held students

1. Find a held student in Academic Management.
2. Select the Resume action where available.
3. Confirm it only when the student's semester fits the current Odd/Even term.

**Expected:** The held student's enrollment is resumed under the appropriate term/semester rules. An incompatible semester/term combination must not be resumed incorrectly.

When testing is complete, switch back to your untouched demo installation for the presentation. Do not manually edit database rows just to make the old term current again.

---

## 19. Test authentication and security

These tests are for your own local test database and browser only.

### 19.1 Login, role separation and logout

| Test steps | Expected |
|---|---|
| Use the correct admin, faculty and student credentials in separate sessions | Each opens the correct dashboard. |
| Use a wrong password | Login is rejected; no dashboard access. |
| Log out and open a protected URL directly | Redirect to login or deny access. |
| Sign in as student, then visit `http://127.0.0.1:5000/admin/users` | Admin area is denied (for example, 403); student cannot view administrative records. |
| Sign in as faculty, then visit another role's protected page | Access is denied or redirected safely; no unauthorized data is shown. |
| Sign in as student and try an admin admission document link | Document is not available. |
| Deactivate a disposable account, then refresh its old logged-in session | Protected access is denied after session validation. |

Logout uses a POST form. The CSRF token protects state-changing forms against forged submissions. If a form is stale and gives a CSRF error, open a fresh page, sign in if needed, and retry normally; do not disable the protection.

### 19.2 Forgot Password

Use only an activated test account with a genuinely verified registered email address.

1. Log out and open **Forgot Password**.
2. Follow the form to identify the account using its requested details.
3. Click the displayed send/request OTP action.
4. Check the controlled inbox; enter the valid OTP.
5. Set a new matching password according to the form rules.
6. Sign in with the new password, and verify the old password no longer works.

**Expected:** Only eligible verified email accounts can complete the reset. OTP expiration/attempt limits apply. A display/sample email that is not verified must not receive a reset code. After a successful reset, earlier sessions should not continue to grant access.

### 19.3 Login rate limit

Run this last because all browser profiles on one laptop usually share the same local IP address. Do it only on your own local demo.

The updated app has a login POST rate limit of 10 attempts per minute per IP. Both successful and unsuccessful login POSTs count.

1. Wait until no recent login submissions are within the window.
2. Submit 10 invalid login attempts using the form.
3. Submit one additional login attempt within the same minute.
4. Check for HTTP 429 / Too Many Requests.
5. Wait for the window to reset before demonstrating a valid login.

**Expected:** The eleventh request is limited while the window is active. Visiting the login page without submitting does not consume that POST allowance. The owner still needs to confirm this latest change on their final local copy. The current development rate-limit store is in memory, so restarting the process resets it; that does not make it production-grade.

### 19.4 Optional automated authentication test

The project includes `tests/authentication_test.py`. Read its prompts and use only disposable demo accounts.

1. Start Flask in one terminal.
2. In a second terminal, activate the same project environment.
3. Run:

```powershell
python tests/authentication_test.py
```

Enter the requested test credentials. The script is for authentication/role checks, not complete verification of admissions, ML, database imports or SMTP. It may interact with the login rate limit; wait for the window if necessary. Back up the existing `phase2_authentication_results.csv` before running if you want to preserve earlier results. The script may replace that CSV. Use the latest observed results instead of treating the old report as proof of the current version.

---

## 20. Final QA checklist

Print this section or copy it into your own test notes. Check an item only after you have actually observed the expected result. Use PASS, FAIL, BLOCKED (missing dependency/data/permission), or NOT RUN. For failures, record the exact screen, steps and harmless error message. Redact personal information and credentials.

### 20.1 Environment and public pages

- [ ] Correct Python interpreter selected.
- [ ] Packages installed; pip check passes.
- [ ] Current database is present with required seed data.
- [ ] Database connection succeeds.
- [ ] Both saved ML models load.
- [ ] Flask starts and homepage opens.
- [ ] Logo, programme cards, footer, navigation and mobile sidebar layout display correctly.
- [ ] Public admission, track application, account request, activation and password reset pages open.
- [ ] Test email received, or SMTP tests explicitly marked BLOCKED.

### 20.2 Admissions and account lifecycle

- [ ] Admission form validation and explicit email verification.
- [ ] Required safe sample documents uploaded.
- [ ] Simulated payment; valid application submitted and reference provided.
- [ ] Admission notification badge increases.
- [ ] Admin can view application and sample documents.
- [ ] Admin confirms eligible paid admission and creates institutional membership/roll number.
- [ ] Rejection with reason works on disposable application.
- [ ] Application tracking requires proper verification.
- [ ] Valid access-code account request; invalid/duplicate request rejected.
- [ ] Account request notification count updates.
- [ ] Admin can approve or reject verified requests.
- [ ] Approval email contains activation instructions but **no activation OTP**.
- [ ] Explicit activation OTP send succeeds; invalid OTP fails.
- [ ] User chooses password and obtains unique username.
- [ ] New user can log in with correct role.
- [ ] Faculty invitation and activation complete with unique employee ID.

### 20.3 Admin features

- [ ] Admin dashboard statistics match sample data.
- [ ] User search/role filter works.
- [ ] Verified Members search/role/account status filters work.
- [ ] Add Student and Add Faculty work on disposable accounts.
- [ ] Edit user details and reject duplicate username.
- [ ] Inactive user cannot access portal; reactivation works.
- [ ] Delete modal cancel leaves data unchanged.
- [ ] Confirmed deletion removes a disposable account only.
- [ ] Subject allocation correctly updates faculty and student screens.
- [ ] Admission count excludes confirmed and rejected applications.
- [ ] Notification hides zero and refreshes on open admin pages.
- [ ] Term advancement and hold/resume tested safely on disposable data, or NOT RUN with reason.

### 20.4 Faculty features

- [ ] Faculty dashboard and current allocations display.
- [ ] Load students for correct class and period.
- [ ] Save/Finalize attendance; verify recorded student statuses.
- [ ] No duplicate final session or unauthorised subject entry.
- [ ] Recent attendance shows finalized record; View opens it.
- [ ] Save valid G1/G2/final marks; reject out-of-range values.
- [ ] Blank marks do not become zero unintentionally.
- [ ] Student Performance shows appropriate teaching data.
- [ ] Feedback Analysis displays all submitted feedback entries for the relevant subject, including repeated submissions by the same student, and the saved sentiment labels.
- [ ] Faculty profile correct and read-only.

### 20.5 Student features

- [ ] Sample and newly activated student dashboards display correct identity.
- [ ] My Subjects shows enrolled subjects/current allocation.
- [ ] Syllabus PDFs open by department and semester.
- [ ] My Attendance matches faculty's finalized entry.
- [ ] My Results matches faculty's saved marks.
- [ ] Academic Progress displays available data and handles N/A.
- [ ] Multiple feedback entries can be submitted for the same eligible subject in the same academic term.
- [ ] The feedback history preserves each entry with its own date/time and sentiment; repeated feedback does not inflate subject counts, attendance, marks or academic-risk inputs.
- [ ] My Profile correct and read-only.

### 20.6 ML and security

- [ ] Risk model produces assessment for complete eligible sample data.
- [ ] Missing risk inputs are handled without fabricating a score.
- [ ] Sentiment predicts on three example comments; misclassifications recorded.
- [ ] Student/faculty cannot access admin pages/documents.
- [ ] Invalid login rejected; logout clears protected access.
- [ ] Verified-email reset requires explicit OTP and new password works.
- [ ] Unverified email cannot reset password.
- [ ] Login rate-limit check passes on the updated copy.
- [ ] No secrets/real documents are included in the handover.

### 20.7 Example test report format

| Test ID | Feature | Expected | Actual result | Status |
|---|---|---|---|---|
| ADM-01 | Admission badge | Increases when new pending application appears | Fill after testing | NOT RUN |
| ACC-01 | Approve account | Approval email contains no OTP | Fill after testing | NOT RUN |
| FAC-01 | Attendance | Finalized session visible to enrolled student | Fill after testing | NOT RUN |
| STU-01 | Results | Saved marks match faculty entry | Fill after testing | NOT RUN |
| ML-01 | Sentiment | Compare human label with model output | Fill after testing | NOT RUN |
| SEC-01 | Role access | Student denied admin page | Fill after testing | NOT RUN |

Previous static/isolated QA of the older archive is not a full certificate for your installed system. Full end-to-end checks require the latest files, database, email service and user flows.

---

## 21. Understand the project files and database

You do not have to memorize every file. Use this section when a partner asks what each part does or if you need to find the correct code later.

### 21.1 Folder structure

```text
Smart_Polytechnic_System/
├── app.py                         Main Flask app, routes and logic
├── db.py                          Database connection
├── mail_service.py                Email delivery
├── ml_service.py                  Load models and predict
├── requirements.txt               Owner's installed package list
├── requirements-runtime.txt       Alternative portal dependency list
├── requirements-notebooks.txt     Optional training dependency list
├── README.md                       This guide
├── .env.example                   Configuration placeholders
├── .env                           Your PRIVATE local settings
├── .gitignore                     Excludes private/generated files as configured
├── database/
│   ├── schema.sql                 Current database table definitions
│   └── demo_setup.sql             Required safe schema + sample data for fresh setup
├── datasets/                      Model training datasets
├── models/
│   ├── academic_risk.joblib
│   ├── academic_risk_background.csv
│   ├── academic_risk_metadata.json
│   ├── sentiment_model.joblib
│   └── sentiment_metadata.json
├── notebooks/
│   ├── academic_risk.ipynb
│   └── feedback_analysis.ipynb
├── static/
│   ├── css/                       Page/dashboard styles and Tailwind
│   ├── images/                    Institute logo and image assets
│   ├── js/                        Login, admission and dashboard interaction
│   └── syllabus/                   Semester syllabus PDFs
├── templates/
│   ├── admin/                     Administration screens
│   ├── faculty/                   Faculty screens
│   ├── student/                   Student screens
│   ├── base.html                  Common dashboard layout/sidebar
│   ├── dashboard.html             Shared/active dashboard template as routed
│   ├── login.html                  Public home and sign-in
│   ├── admission.html              Application form
│   ├── admission_access.html       Track application verification
│   ├── request_account.html        Request portal access
│   ├── activate_account.html       Activation
│   └── forgot_password.html       Recover password
├── tests/
│   └── authentication_test.py      Authentication test script
├── phase2_authentication_results.csv
├── reset_admin_password.py          Authorized local admin password reset
├── generate_data.py                Older synthetic user data generator
├── generate_academic_data.py       Older synthetic academic data generator
├── migrate_user_accounts.py        Historical account migration utility
├── update_feedback_sentiment.py    Existing record sentiment update utility
└── update_student_names.py         Synthetic name update utility
```

This shows the relevant file layout. Some database files and companion requirements files are handover files to be supplied or added, not part of the original reviewed ZIP. The helper scripts are not part of a beginner's normal startup routine. They can change records; don't run them as a setup shortcut.

### 21.2 Important HTML templates

**Admin folder**

| File | Screen |
|---|---|
| `dashboard.html` | Admin overview |
| `users.html` | Registered users |
| `add_user.html` | Direct user creation |
| `edit_user.html` | Edit and account status management |
| `admissions.html` | Admission list and review |
| `account_requests.html` | Route's entry template for account requests |
| `registration_requests.html` | Account/registration requests interface after duplication cleanup |
| `verified_members.html` | Institutional membership directory |
| `faculty_onboarding.html` | Faculty invitations |
| `subject_allocation.html` | Term-based subject allocation |
| `academic_management.html` | Semester/term management |

The updated duplication cleanup uses one full account requests interface in `registration_requests.html`; `account_requests.html` can contain only this line if the current route still renders it:

```jinja2
{% extends "admin/registration_requests.html" %}
```

Do not make both templates extend each other. Do not delete `account_requests.html` just because the implementation is in another template. The Flask route may still depend on it. The Verified Members directory is separate and should not be deleted simply because it resembles another list.

**Faculty folder:** `dashboard.html`, `attendance.html`, `marks.html`, `performance.html`, `feedback.html`, `profile.html`.

**Student folder:** `dashboard.html`, `subjects.html`, `syllabus.html`, `attendance.html`, `results.html`, `progress.html`, `feedback.html`, `profile.html`.

If you edit a template and do not see it in the browser, check which template the actual Flask route renders. For example, there may be a common `templates/dashboard.html` in addition to role-specific dashboards. Do not delete one or copy entire pages unnecessarily.

### 21.3 Current database tables

The owner exported a schema showing these 22 tables. Use the actual current `schema.sql` as the source of column names and constraints.

| Table | Stores |
|---|---|
| `users` | Login accounts, username, hashed password, role, active/verification state |
| `departments` | CSE, EE and PT programme records and simulated fee |
| `students` | Student profile, roll number and academic profile information |
| `faculty` | Faculty profiles and employee IDs |
| `subjects` | Curriculum subjects by department/semester |
| `academic_terms` | Academic year, Odd/Even term, current flag and run |
| `annual_enrollments` | Student annual enrollment history |
| `student_subjects` | Student-subject enrollment for a term |
| `faculty_subject_allocations` | Term-specific teaching assignments |
| `class_sessions` | Subject, faculty, date, period and finalization state |
| `attendance` | Student presence/absence for class sessions |
| `marks` | G1, G2 and final marks per student, subject, term |
| `feedback` | Separate feedback submissions, sentiment, submission time and linked subject/faculty/term; multiple entries per student/subject/term are supported. |
| `admission_applications` | Admission details, status, payment state, reference |
| `admission_documents` | Uploaded application documents |
| `admission_email_verifications` | Admission email verification tracking |
| `verified_members` | Institutional identity and eligibility |
| `registration_requests` | Requests to activate portal accounts and review state |
| `member_access_codes` | Protected institutional access-code records |
| `email_otps` | Limited-life email verification and reset codes |
| `department_roll_sequences` | Student roll-number counters |
| `department_faculty_sequences` | Faculty employee-ID counters |

### 21.4 Why the database has several related tables

A student is not merely a username. The profile must connect to a login account, department, enrollment, subjects and term. A class session belongs to a subject and academic term; an attendance record belongs to an enrolled student and session. Marks and feedback must belong to a valid student-subject-term combination. Primary keys, foreign keys and unique constraints help preserve valid relationships and prevent unintended duplicates.

The updated feedback table uses a separate feedback_id primary key for each submission. The old unique index uq_feedback_student_subject_term was replaced by the non-unique index idx_feedback_student_subject_term on (student_id, subject_id, term_id). The existing foreign keys remain intact. The backend reads feedback history separately from academic enrollment history, so multiple comments cannot duplicate marks or attendance statistics. A fresh installation should use the regenerated schema/data exports, rather than applying old SQL migration scripts. The owner reported successfully testing multiple feedback submissions; the other QA checks still need to be observed on the final installation.

The account approval and activation stages are separate because a person can belong to the institution without yet having a usable portal account.

### 21.5 What each Python file does

- `app.py`: routing, session/role checks, form validation, business rules, admission/account workflows, academic management and calls to the database/ML/email services.
- `db.py`: reads database settings and opens a MySQL connection.
- `mail_service.py`: sends authorized SMTP messages.
- `ml_service.py`: loads the saved risk/sentiment models and prepares predictions.
- `reset_admin_password.py`: updates an existing admin password when the authorized maintainer needs it; use carefully on the intended database.
- `tests/authentication_test.py`: requests application pages and checks authentication behavior.

### 21.6 How to read a Flask route if asked

A route is the function linked to a URL. For example, the faculty attendance page uses a route such as `/faculty/attendance`. Flask checks the signed-in role, loads assigned subjects and enrolled students from MySQL, validates submitted attendance, stores it, and renders the corresponding faculty HTML template. That is the connection between frontend, backend and database.

---

## 22. Common errors and how to fix them

| Error or symptom | What to check |
|---|---|
| `python` or `py` is not recognized | Install Python, reopen terminal, check PATH and Python launcher. |
| PowerShell execution policy error | Use the process-only activation command in Section 5.2, or run the environment's Python executable directly. |
| `ModuleNotFoundError: No module named 'dotenv'` | Activate correct venv and install the requirements; the package name is `python-dotenv`. |
| Missing `flask_limiter`, Flask, mysql, sklearn or joblib | Install the current requirements in the correct environment. Check `python -m pip check`. |
| requirements.txt looks like NUL/strange characters | File was likely written in an unsuitable encoding by Windows PowerShell. Use the current valid UTF-8 manifest. Owner can regenerate from the intended venv using the command below. |
| `KeyError: 'SECRET_KEY'` or missing env variable | Create/fill the local `.env` next to app.py; restart from project root. |
| OTP secret hexadecimal error | Generate a private hex key using the exact secrets command in Section 7. |
| MySQL command not recognized | Install MySQL command-line client or use the Start menu client. |
| MySQL connection refused | Ensure the MySQL service runs on the configured host and port. |
| Access denied for database user | Check DB_USER, DB_PASSWORD, grants and correct DB_NAME. |
| Table/column does not exist | Old or incomplete schema. Do not patch randomly; request the current schema and reviewed fixture. |
| Login fails on an empty database | The schema alone did not create a user. Arrange the current safe seed data; a reset script cannot create a missing admin. |
| All subjects empty | Check current term, semester parity, enrollments and subject allocation. |
| Marks/attendance show N/A | Verify that records actually exist for that student/current term. N/A is not a crash. |
| Model cannot load / sklearn version warning | Verify saved artifacts and versions; use the working pinned environment. Do not substitute downloaded models. |
| Jupyter cannot select kernel | Install Python/Jupyter extensions, use the correct notebook interpreter and ipykernel. |
| Notebook can't find data | Check its working directory and relative dataset paths (Section 17). |
| Email not received | Check recipient spelling, SMTP credentials, app password, network, spam folder and terminal errors. Only click send when the OTP resend interval allows. |
| OTP arrived on approval instead of send button | Verify updated activation/account-review code. Report as a regression. |
| No OTP for sample email | A sample/unverified address may be deliberately ineligible; use a genuinely verified test account. |
| Sign-in works then immediately returns to login | For localhost HTTP, verify local cookie config and session keys; use consistent hostname and fresh session. |
| HTTP 429 | Login POST limit reached. Wait a minute and retry. |
| HTTP 400 / CSRF error | Open a fresh form/session; don't disable CSRF. |
| `TemplateNotFound` / blank screen | Check the latest full template folders and route names. |
| Account Requests recursive template error | Ensure account_requests extends the full registration_requests template in only one direction. |
| Old text still appears | Save changes, verify the actual rendered template, restart Flask and refresh browser. |
| Sidebar badge count appears wrong | Compare Pending+Approved admissions or Pending requests, not all applications. Allow refresh interval. |
| Port 5000 already in use | Stop the earlier Flask process before starting another; do not change app code unnecessarily. |
| HTTP 500 | Read the terminal traceback; capture the error without secrets and send it to the maintainer. |

### 22.1 Regenerate requirements.txt (maintainer only)

If you have a working venv and want to capture its complete installed package list, Windows PowerShell can save the output as UTF-8:

```powershell
python -m pip freeze | Set-Content -Encoding utf8 requirements.txt
python -m pip check
```

Check that the text file is readable and nonempty. Include Flask-Limiter if your latest app imports it. Share the updated manifest, not the whole virtual environment. Do not run this on an incomplete package environment and treat it as the canonical list.

### 22.2 Get useful help

Send the maintainer:

- What step you were doing and which role you used.
- The exact error text or a cropped screenshot.
- Your Python version and whether `(venv)` is visible.
- Whether MySQL is running and `pip check` passes.
- Which version of the project/database fixture you received.

Never send the actual .env, OTP, private access code, password, database dump with real records, or full screenshots exposing them.

---

## 23. Demonstration plan and handover

### 23.1 Fast demonstration for the three project partners

Follow the full testing guide first if time permits. For a practical walkthrough, show how a change in one role is visible in another.

**Part 1 — introduction:** Explain the project name, college, three roles, Flask/MySQL and the two ML models.

**Part 2 — onboarding:** Show new admission -> email verification -> sample document upload -> simulated payment -> admin approval -> verified membership -> account request -> admin approval -> explicit activation OTP -> chosen password -> student login. Explain why there are two admin decisions.

**Part 3 — admin:** Show Dashboard, User Management, Verified Members, Account Requests badges, Admission Management, Faculty Onboarding, Subject Allocation and Academic Management. Explain term advancement without pressing the final advance button on the main demo data.

**Part 4 — faculty:** Open assigned subject; record present/absent attendance and G1/G2/final marks for a disposable student. Show performance and feedback analysis.

**Part 5 — student:** Open the same student's dashboard, attendance, results, subjects, syllabus, academic progress, feedback and profile. Submit multiple constructive comments for the same eligible subject and show each independent entry in feedback history and faculty analysis. Explain that the student sees the academic records saved by faculty but cannot edit them.

**Part 6 — AI/ML:** Open the notebook output. Explain what the training models use, their recorded evaluation, risk levels and sentiment labels. State that they are decision-support tools and have limitations.

**Part 7 — verification:** Show that an unauthenticated visitor cannot open private dashboards, and that approval does not send activation OTP before the explicit request. Avoid showing secrets in the live demo.

If SMTP is unavailable, show existing sample accounts and previously prepared redacted screenshots, and state that the live email workflow is blocked. Do not claim it passed if you could not confirm it.

### 23.2 Very short explanation anyone in the group can give

"Our Smart Polytechnic Management and AI Decision Support System is a web-based academic management prototype. It supports administrators, faculty members and students. Administrators manage admissions, verify users and allocate subjects. Faculty record attendance and marks. Students can view their academic records, syllabus and submit feedback. Machine learning provides academic-risk indicators and sentiment classification to support decision-making. The system uses Python Flask, MySQL, HTML, CSS, JavaScript and scikit-learn."

### 23.3 Before sending the final ZIP

The maintainer should ensure:

- [ ] Latest app.py and all updated templates are included.
- [ ] Complete current requirements.txt is included and contains the newest dependency changes.
- [ ] Current schema.sql and a verified, synthetic-only demo_setup.sql are included.
- [ ] The database fixture imports successfully on an empty test database.
- [ ] Models, metadata, datasets/notebooks (for learning) and PDF syllabus files are included.
- [ ] README.md and optional companion requirements/.env example are included.
- [ ] Real .env and private credentials, personal documents, cache folders and venv are excluded.
- [ ] Test accounts and email ownership are arranged privately.
- [ ] The local app has been started and the key workflows tested from the exact files being handed over.

If the other laptop is missing internet access, install the software and Python packages ahead of time. Email-dependent workflows require working SMTP/internet even after installation.

---

## 24. Current limitations and future improvements

Be honest about these points when presenting:

1. **Academic prototype:** payments and illustrative records are synthetic; it is not an officially deployed institutional payment, admissions or results platform.
2. **Sentiment quality:** the current model can mistake negative comments for positive, and neutral sentiment has weaker evaluation. A larger, balanced, relevant feedback dataset and validated retraining are future improvements.
3. **Risk generalization:** the model was trained on a source dataset, not validated with real Nalbari Polytechnic cohorts. Its estimates should be reviewed by faculty.
4. **Fresh installation:** the current schema and all required synthetic rows must be validated together. Older generators and migration scripts are not a reliable full install of the evolved application.
5. **Production deployment:** hosting it publicly (including Vercel or another service) would require separate review of server/database hosting, HTTPS, secret handling, persistent/shared rate limiting, email, document storage, privacy, backup and operational security.
6. **Verification:** prior review included checks that passed, failed and were blocked. Some changes were made afterwards. No complete fresh-laptop end-to-end certification is claimed. Use the checklist to record the final state on the actual demonstration machines.

### Final reminder

You do not need to understand the entire Python code to operate the project. Start with the installation and check each screen one at a time. The most important idea is how the three roles work together:

**Admin manages and verifies -> Faculty records learning activities -> Students view records and give feedback.**

That is the core of the project.
