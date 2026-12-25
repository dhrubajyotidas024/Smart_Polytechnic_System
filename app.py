import hmac
import hashlib
import time
import unicodedata
from datetime import date

from mail_service import send_email

from io import BytesIO
from flask import send_file, jsonify


import secrets

from decimal import Decimal, InvalidOperation
from werkzeug.utils import secure_filename

import re

from functools import wraps
from mysql.connector.errors import IntegrityError

import os

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, abort
)

from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)

from db import get_db_connection
from ml_service import predict_academic_risk, predict_sentiment

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

csrf = CSRFProtect(app)

limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://"
)


# ==============================================
# VALIDATE EXISTING USER SESSIONS
# ==============================================

@app.before_request
def validate_logged_in_user():

    if "user_id" not in session or request.endpoint == "static":
        return

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT user_id, role, is_active, session_version
            FROM users
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        user = cursor.fetchone()

    finally:

        cursor.close()
        connection.close()

    if (
        user is None
        or not user["is_active"]
        or user["role"] != session.get("role")
        or user["session_version"] != session.get("session_version")
    ):

        session.clear()

        flash(
            "Your session is no longer valid. Please sign in again.",
            "error"
        )

        return redirect(url_for("login"))


# ==============================================
# ADMIN ACCESS PROTECTION
# ==============================================

def admin_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if "user_id" not in session:

            return redirect(url_for("login"))

        if session.get("role") != "admin":

            abort(403)

        return view(*args, **kwargs)

    return wrapped


# ==============================================
# HOME
# ==============================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for(
            "dashboard", role=session["role"]
        ))

    return redirect(url_for("login"))


# ==============================================
# LOGIN
# ==============================================

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():

    if "user_id" in session:
        return redirect(url_for(
            "dashboard", role=session["role"]
        ))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            cursor.execute(
                """
                SELECT user_id, username, password_hash, role, is_active, session_version
                FROM users
                WHERE username = %s
                """,
                (username,)
            )

            user = cursor.fetchone()

        finally:

            cursor.close()
            connection.close()

        if user and user["is_active"] and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["session_version"] = user["session_version"]

            return redirect(url_for(
                "dashboard", role=user["role"]
            ))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


# ==============================================
# ROLE-BASED DASHBOARDS
# ==============================================

@app.route("/<role>/dashboard")
def dashboard(role):

    # Check authentication

    if "user_id" not in session:

        return redirect(url_for("login"))


    # Validate role

    if role not in ["admin", "faculty", "student"]:

        abort(404)


    # Prevent unauthorized dashboard access

    if session["role"] != role:

        abort(403)


    # Admin Dashboard

    if role == "admin":

        connection = get_db_connection()

        cursor = connection.cursor(dictionary=True)

        try:

            # Overall institutional statistics

            cursor.execute(
                """
                SELECT

                    (SELECT COUNT(*) FROM students)
                        AS student_count,

                    (SELECT COUNT(*) FROM faculty)
                        AS faculty_count,

                    (SELECT COUNT(*) FROM departments)
                        AS department_count,

                    (SELECT COUNT(*) FROM subjects)
                        AS subject_count
                """
            )

            stats = cursor.fetchone()


            # Department-wise statistics

            cursor.execute(
                """
                SELECT

                    d.department_code,

                    d.department_name,

                    (
                        SELECT COUNT(*)
                        FROM students s
                        WHERE s.department_id = d.department_id
                    ) AS student_count,

                    (
                        SELECT COUNT(*)
                        FROM faculty f
                        WHERE f.department_id = d.department_id
                    ) AS faculty_count,

                    (
                        SELECT COUNT(*)
                        FROM subjects sub
                        WHERE sub.department_id = d.department_id
                    ) AS subject_count

                FROM departments d

                ORDER BY d.department_id
                """
            )

            departments = cursor.fetchall()


            # Feedback sentiment distribution

            cursor.execute(
                """
                SELECT sentiment, COUNT(*) AS total

                FROM feedback

                GROUP BY sentiment
                """
            )

            feedback_records = cursor.fetchall()

        finally:

            cursor.close()

            connection.close()


        # Include sentiment categories having zero records

        feedback_counts = {
            "Positive": 0,
            "Neutral": 0,
            "Negative": 0
        }

        for record in feedback_records:

            sentiment = (
                record["sentiment"] or "Not analysed"
            )

            feedback_counts[sentiment] = record["total"]


        feedback_total = sum(
            feedback_counts.values()
        )


        return render_template(
            "admin/dashboard.html",
            username=session["username"],
            role=role,
            stats=stats,
            departments=departments,
            feedback_counts=feedback_counts,
            feedback_total=feedback_total
        )


    # Student Dashboard

    if role == "student":

        return render_student_page("student/dashboard.html")


    # Faculty Dashboard

    return render_faculty_dashboard()


# ==============================================
# FACULTY ACADEMIC MODULE
# ==============================================

def get_faculty_profile(cursor):
    cursor.execute(
        """
        SELECT f.faculty_id, f.full_name, f.employee_id, f.designation,
               f.department_id, d.department_name, d.department_code,
               u.email, u.email_verified, u.demo_email
        FROM faculty f
        JOIN departments d ON d.department_id = f.department_id
        JOIN users u ON u.user_id = f.user_id
        WHERE f.user_id = %s
        """,
        (session["user_id"],)
    )
    profile = cursor.fetchone()
    if profile is None:
        abort(404)
    return profile


def get_faculty_current_subjects(cursor, profile, term):
    if term is None:
        return []

    # Restrict subjects to this faculty member and the institute's active
    # semester cycle. Count only current, active student enrollments.
    cursor.execute(
        """
        SELECT s.subject_id, s.subject_name,
               COALESCE(s.official_subject_code, s.subject_code) AS subject_code,
               s.semester, s.course_type, s.curriculum_scheme,
               (
                   SELECT COUNT(DISTINCT st.student_id)
                   FROM student_subjects e
                   JOIN students st ON st.student_id = e.student_id
                       AND st.department_id = s.department_id
                       AND st.semester = s.semester
                       AND st.academic_status = 'Active'
                   WHERE e.subject_id = s.subject_id AND e.term_id = %s
                     AND e.enrolled_on <= CURDATE()
                     AND (e.withdrawn_on IS NULL OR e.withdrawn_on > CURDATE())
               ) AS student_count,
               (
                   SELECT COUNT(*)
                   FROM class_sessions c
                   WHERE c.subject_id = s.subject_id AND c.term_id = %s
                     AND c.faculty_id = %s AND c.is_finalized = TRUE
                     AND c.class_date <= CURDATE()
               ) AS finalized_classes
        FROM subjects s
        JOIN faculty_subject_allocations a
            ON a.subject_id = s.subject_id AND a.term_id = %s
        WHERE a.faculty_id = %s
          AND s.department_id = %s
          AND MOD(s.semester, 2) = %s
          AND s.curriculum_scheme <> 'DEMO'
        ORDER BY s.semester, s.subject_name, s.subject_id
        """,
        (
            term["term_id"],
            term["term_id"],
            profile["faculty_id"],
            term["term_id"],
            profile["faculty_id"],
            profile["department_id"],
            1 if term["term_kind"] == "Odd" else 0
        )
    )
    return cursor.fetchall()


def render_faculty_dashboard():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
        subjects = get_faculty_current_subjects(cursor, profile, term)

        # Count unique students, not the sum of subject enrollments, since
        # the same student may attend multiple subjects taught by this faculty.
        student_count = 0
        if term:
            cursor.execute(
                """
                SELECT COUNT(DISTINCT st.student_id) AS student_count
                FROM student_subjects e
                JOIN students st ON st.student_id = e.student_id
                    AND st.academic_status = 'Active'
                JOIN subjects s ON s.subject_id = e.subject_id
                    AND s.department_id = st.department_id
                    AND s.semester = st.semester
                JOIN faculty_subject_allocations a
                    ON a.subject_id = s.subject_id AND a.term_id = e.term_id
                WHERE e.term_id = %s
                  AND a.faculty_id = %s
                  AND s.department_id = %s
                  AND MOD(s.semester, 2) = %s
                  AND s.curriculum_scheme <> 'DEMO'
                  AND e.enrolled_on <= CURDATE()
                  AND (e.withdrawn_on IS NULL OR e.withdrawn_on > CURDATE())
                """,
                (
                    term["term_id"], profile["faculty_id"],
                    profile["department_id"],
                    1 if term["term_kind"] == "Odd" else 0
                )
            )
            student_count = int(cursor.fetchone()["student_count"])

        stats = {
            "subject_count": len(subjects),
            "student_count": student_count,
            "batch_count": len({
                subject["semester"] for subject in subjects
                if subject["student_count"] > 0
            }),
            "finalized_classes": sum(
                int(subject["finalized_classes"]) for subject in subjects
            )
        }

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "faculty/dashboard.html",
        username=session["username"],
        full_name=profile["full_name"],
        role="faculty",
        profile=profile,
        term=term,
        subjects=subjects,
        stats=stats
    )


# ==============================================
# FACULTY ATTENDANCE MANAGEMENT
# ==============================================

ATTENDANCE_COURSE_TYPES = (
    "theory", "practical", "theory_practical", "audit", "activity"
)


def faculty_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "faculty":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def get_faculty_assigned_subject(cursor, profile, term, subject_id, lock=False):
    if term is None:
        return None

    query = """
        SELECT s.subject_id, s.subject_name,
               COALESCE(s.official_subject_code, s.subject_code) AS subject_code,
               s.department_id, s.semester, s.course_type, s.curriculum_scheme
        FROM subjects s
        JOIN faculty_subject_allocations a
            ON a.subject_id = s.subject_id AND a.term_id = %s
        WHERE s.subject_id = %s
          AND a.faculty_id = %s
          AND s.department_id = %s
          AND MOD(s.semester, 2) = %s
          AND s.curriculum_scheme <> 'DEMO'
    """
    if lock:
        query += " FOR UPDATE"

    cursor.execute(query, (
        term["term_id"], subject_id, profile["faculty_id"], profile["department_id"],
        1 if term["term_kind"] == "Odd" else 0
    ))
    return cursor.fetchone()


def get_faculty_subject_roster(cursor, subject, term, as_of_date, lock=False):
    # Enrollment is date-specific, so a newly registered student cannot be
    # included in a class held before their subject enrollment.
    query = """
        SELECT st.student_id, st.roll_number, st.full_name, e.enrolled_on
        FROM student_subjects e
        JOIN students st ON st.student_id = e.student_id
            AND st.department_id = %s
            AND st.semester = %s
            AND st.academic_status = 'Active'
        WHERE e.subject_id = %s AND e.term_id = %s
          AND e.enrolled_on <= %s
          AND (e.withdrawn_on IS NULL OR e.withdrawn_on > %s)
        ORDER BY st.roll_number, st.student_id
    """
    if lock:
        query += " FOR UPDATE"

    cursor.execute(query, (
        subject["department_id"], subject["semester"],
        subject["subject_id"], term["term_id"], as_of_date, as_of_date
    ))
    return cursor.fetchall()


def parse_attendance_slot(values):
    subject_id = values.get("subject_id", type=int)
    period_no = values.get("period_no", type=int)
    date_text = values.get("class_date", "").strip()

    if subject_id is None or subject_id <= 0:
        raise ValueError("Select a valid subject.")
    if period_no not in range(1, 13):
        raise ValueError("Select a valid class period (1–12).")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_text):
        raise ValueError("Select a valid class date.")

    try:
        class_date = date.fromisoformat(date_text)
    except ValueError:
        raise ValueError("Select a valid class date.") from None

    if class_date > date.today():
        raise ValueError("Attendance cannot be recorded for a future date.")

    return subject_id, class_date, period_no


def get_faculty_class_session(cursor, term_id, subject_id, class_date, period_no, lock=False):
    query = """
        SELECT session_id, faculty_id, is_finalized, is_demo
        FROM class_sessions
        WHERE term_id = %s AND subject_id = %s
          AND class_date = %s AND period_no = %s
    """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query, (term_id, subject_id, class_date, period_no))
    return cursor.fetchone()


def get_session_attendance_records(cursor, session_id, lock=False):
    query = """
        SELECT a.student_id, st.roll_number, st.full_name, a.status
        FROM attendance a
        JOIN students st ON st.student_id = a.student_id
        WHERE a.session_id = %s
        ORDER BY st.roll_number, st.student_id
    """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query, (session_id,))
    return cursor.fetchall()


@app.route("/faculty/attendance", methods=["GET", "POST"])
@faculty_required
def faculty_attendance():
    if request.method == "POST":
        return save_faculty_attendance()

    profile = None
    term = None
    selected_subject = None
    selected_subject_id = None
    class_date = date.today()
    period_no = 1
    roster = []
    class_record = None
    recorded = []
    readonly = False
    recent_sessions = []

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
        subjects = [
            subject for subject in get_faculty_current_subjects(cursor, profile, term)
            if subject["course_type"] in ATTENDANCE_COURSE_TYPES
        ]

        if term and request.args.get("subject_id"):
            try:
                selected_subject_id, class_date, period_no = parse_attendance_slot(request.args)
            except ValueError as error:
                flash(str(error), "error")
                return redirect(url_for("faculty_attendance"))

            selected_subject = get_faculty_assigned_subject(
                cursor, profile, term, selected_subject_id
            )
            if selected_subject is None:
                abort(404)
            if selected_subject["course_type"] not in ATTENDANCE_COURSE_TYPES:
                flash("Attendance is only available for scheduled teaching courses.", "error")
                return redirect(url_for("faculty_attendance"))

            class_record = get_faculty_class_session(
                cursor, term["term_id"], selected_subject_id, class_date, period_no
            )
            if class_record:
                recorded = get_session_attendance_records(
                    cursor, class_record["session_id"]
                )
                readonly = bool(
                    class_record["is_finalized"]
                    or class_record["is_demo"]
                    or class_record["faculty_id"] != profile["faculty_id"]
                )

            if not readonly:
                roster = get_faculty_subject_roster(
                    cursor, selected_subject, term, class_date
                )
                # If a pending session has attendance entries outside today's
                # eligible roster, preserve rather than silently overwrite them.
                if set(r["student_id"] for r in recorded) - set(r["student_id"] for r in roster):
                    readonly = True
                    flash("The pending session has historical records outside this roster. Contact the administrator.", "error")

        if term:
            cursor.execute("""
                SELECT c.class_date, c.period_no, c.subject_id,
                       c.is_finalized, c.is_demo, s.subject_name,
                       COALESCE(s.official_subject_code, s.subject_code) AS subject_code
                FROM class_sessions c
                JOIN subjects s ON s.subject_id = c.subject_id
                JOIN faculty_subject_allocations a
                    ON a.subject_id = s.subject_id AND a.term_id = c.term_id
                WHERE c.term_id = %s AND c.faculty_id = %s
                  AND a.faculty_id = %s AND s.department_id = %s
                  AND MOD(s.semester, 2) = %s
                  AND s.curriculum_scheme <> 'DEMO'
                  AND s.course_type IN ('theory', 'practical', 'theory_practical', 'audit', 'activity')
                  AND c.class_date <= CURDATE()
                ORDER BY c.class_date DESC, c.period_no DESC, c.session_id DESC
                LIMIT 20
            """, (
                term["term_id"], profile["faculty_id"], profile["faculty_id"],
                profile["department_id"], 1 if term["term_kind"] == "Odd" else 0
            ))
            recent_sessions = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    recorded_status = {row["student_id"]: row["status"] for row in recorded}

    return render_template(
        "faculty/attendance.html",
        username=session["username"],
        full_name=profile["full_name"],
        role="faculty",
        profile=profile,
        term=term,
        subjects=subjects,
        selected_subject=selected_subject,
        selected_subject_id=selected_subject_id,
        class_date=class_date.isoformat(),
        max_date=date.today().isoformat(),
        period_no=period_no,
        roster=roster,
        class_record=class_record,
        recorded=recorded,
        recorded_status=recorded_status,
        readonly=readonly,
        recent_sessions=recent_sessions
    )


def save_faculty_attendance():
    # This helper is reached through the role-protected POST route only.
    try:
        subject_id, class_date, period_no = parse_attendance_slot(request.form)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("faculty_attendance"))

    return_url = url_for(
        "faculty_attendance", subject_id=subject_id,
        class_date=class_date.isoformat(), period_no=period_no
    )

    submitted_term_id = request.form.get("term_id", type=int)
    if submitted_term_id is None or request.form.get("confirm_attendance") != "yes":
        flash("Review all attendance statuses and confirm the class before saving.", "error")
        return redirect(return_url)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.autocommit = False
        profile = get_faculty_profile(cursor)

        # Lock the active term so a semester promotion cannot interleave
        # with attendance creation or finalization.
        term = get_institute_current_term(cursor, lock=True)
        if term is None or term["term_id"] != submitted_term_id:
            raise ValueError("The academic term has changed. Reload the attendance page.")

        subject = get_faculty_assigned_subject(
            cursor, profile, term, subject_id, lock=True
        )
        if subject is None:
            abort(404)
        if subject["course_type"] not in ATTENDANCE_COURSE_TYPES:
            raise ValueError("Attendance is only available for scheduled teaching courses.")

        class_record = get_faculty_class_session(
            cursor, term["term_id"], subject_id, class_date, period_no, lock=True
        )
        if class_record and (
            class_record["is_finalized"]
            or class_record["is_demo"]
            or class_record["faculty_id"] != profile["faculty_id"]
        ):
            raise ValueError("This session is already finalized or protected and cannot be changed.")

        roster = get_faculty_subject_roster(
            cursor, subject, term, class_date, lock=True
        )
        if not roster:
            raise ValueError("No students were eligible for this class date.")

        expected_ids = {row["student_id"] for row in roster}
        expected_keys = {f"status_{student_id}" for student_id in expected_ids}
        submitted_keys = {key for key in request.form if key.startswith("status_")}

        if submitted_keys != expected_keys:
            raise ValueError("The roster changed or some students are unmarked. Reload and review the whole class.")

        attendance_rows = []
        for row in roster:
            statuses = request.form.getlist(f"status_{row['student_id']}")
            if len(statuses) != 1 or statuses[0] not in ("Present", "Absent"):
                raise ValueError("Select exactly one valid status for every student.")
            attendance_rows.append((row["student_id"], statuses[0]))

        # One faculty member cannot be teaching two classes at the same time.
        current_session_id = class_record["session_id"] if class_record else 0
        cursor.execute("""
            SELECT session_id FROM class_sessions
            WHERE term_id = %s AND faculty_id = %s
              AND class_date = %s AND period_no = %s AND session_id <> %s
            LIMIT 1
            FOR UPDATE
        """, (
            term["term_id"], profile["faculty_id"], class_date,
            period_no, current_session_id
        ))
        if cursor.fetchone():
            raise ValueError("You already have another recorded class in this period. Select a different period.")

        # Different faculty can conduct separate classes in one period,
        # but the same student cannot be recorded in two classes at once.
        placeholders = ", ".join(["%s"] * len(expected_ids))
        cursor.execute(
            """
            SELECT a.student_id
            FROM attendance a
            JOIN class_sessions c ON c.session_id = a.session_id
            WHERE c.term_id = %s AND c.class_date = %s
              AND c.period_no = %s AND c.session_id <> %s
              AND a.student_id IN (""" + placeholders + """)
            LIMIT 1
            FOR UPDATE
            """,
            (
                term["term_id"], class_date, period_no, current_session_id,
                *sorted(expected_ids)
            )
        )
        if cursor.fetchone():
            raise ValueError("A student is already recorded in another class in this period. Select a different period.")

        if class_record:
            session_id = class_record["session_id"]
            previous_records = get_session_attendance_records(cursor, session_id, lock=True)
            existing_ids = {row["student_id"] for row in previous_records}
            if existing_ids - expected_ids:
                raise ValueError("Previous attendance includes students outside the current roster. Contact the administrator.")
        else:
            cursor.execute("""
                INSERT INTO class_sessions
                    (subject_id, term_id, faculty_id, class_date,
                     period_no, is_finalized, is_demo)
                VALUES (%s, %s, %s, %s, %s, FALSE, %s)
            """, (
                subject_id, term["term_id"], profile["faculty_id"],
                class_date, period_no, term["is_demo"]
            ))
            session_id = cursor.lastrowid
            existing_ids = set()

        for student_id, status in attendance_rows:
            if student_id in existing_ids:
                cursor.execute("""
                    UPDATE attendance SET status = %s
                    WHERE session_id = %s AND student_id = %s
                """, (status, session_id, student_id))
            else:
                cursor.execute("""
                    INSERT INTO attendance
                        (student_id, subject_id, attendance_date, status, term_id, session_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    student_id, subject_id, class_date, status, term["term_id"], session_id
                ))

        cursor.execute("""
            UPDATE class_sessions SET is_finalized = TRUE
            WHERE session_id = %s AND is_finalized = FALSE
        """, (session_id,))
        if cursor.rowcount != 1:
            raise ValueError("The attendance session could not be finalized.")

        connection.commit()
        present = sum(status == "Present" for _, status in attendance_rows)
        flash(
            f"Attendance finalized successfully: {present} present, "
            f"{len(attendance_rows) - present} absent.",
            "success"
        )

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
    except IntegrityError:
        connection.rollback()
        flash("Attendance could not be saved because the session or roster changed. Reload the page.", "error")
    except Exception as error:
        connection.rollback()
        # Preserve normal Flask HTTP responses for unauthorized subject IDs.
        if getattr(error, "code", None) == 404:
            raise
        app.logger.exception("Faculty attendance save failed")
        flash("Attendance could not be saved. No changes were committed.", "error")
    finally:
        cursor.close()
        connection.close()

    return redirect(return_url)


# ==============================================
# FACULTY MARKS MANAGEMENT
# ==============================================

MARKS_COURSE_TYPES = ("theory", "practical", "theory_practical")


def get_faculty_subject_marks(cursor, subject, term, lock=False):
    query = """
        SELECT student_id, G1, G2, final_marks, is_demo
        FROM marks
        WHERE subject_id = %s AND term_id = %s
    """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query, (subject["subject_id"], term["term_id"]))
    return {row["student_id"]: row for row in cursor.fetchall()}


def faculty_marks_revision(roster, marks):
    # Detect a changed roster or revised marks before replacing any values.
    snapshot = []
    for student in sorted(roster, key=lambda row: row["student_id"]):
        student_id = student["student_id"]
        existing = marks.get(student_id)
        snapshot.append((
            student_id,
            None if existing is None else (
                existing["G1"], existing["G2"],
                str(existing["final_marks"]), bool(existing["is_demo"])
            )
        ))
    return hashlib.sha256(repr(snapshot).encode("utf-8")).hexdigest()


def parse_faculty_mark(value, maximum, decimal=False):
    value = value.strip()
    if not value:
        return None
    pattern = r"[0-9]{1,3}(?:\.[0-9]{1,2})?" if decimal else r"[0-9]{1,2}"
    if not re.fullmatch(pattern, value):
        raise ValueError("Enter whole numbers for sessional marks and up to two decimal places for final marks.")
    result = Decimal(value) if decimal else int(value)
    if not 0 <= result <= maximum:
        raise ValueError(f"Marks must be between 0 and {maximum}.")
    return result


@app.route("/faculty/marks", methods=["GET", "POST"])
@faculty_required
def faculty_marks():
    if request.method == "POST":
        return save_faculty_marks()

    selected_subject = None
    roster = []
    marks = {}
    revision = None
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
        subjects = [
            subject for subject in get_faculty_current_subjects(cursor, profile, term)
            if subject["course_type"] in MARKS_COURSE_TYPES
        ]
        if term and request.args.get("subject_id"):
            subject_id = request.args.get("subject_id", type=int)
            selected_subject = get_faculty_assigned_subject(
                cursor, profile, term, subject_id
            )
            if selected_subject is None:
                abort(404)
            if selected_subject["course_type"] not in MARKS_COURSE_TYPES:
                flash("Marks are available for theory and practical teaching courses.", "error")
                return redirect(url_for("faculty_marks"))
            roster = get_faculty_subject_roster(
                cursor, selected_subject, term, date.today()
            )
            marks = get_faculty_subject_marks(cursor, selected_subject, term)
            revision = faculty_marks_revision(roster, marks)
    finally:
        cursor.close()
        connection.close()

    return render_template(
        "faculty/marks.html",
        username=session["username"], full_name=profile["full_name"],
        role="faculty", profile=profile, term=term, subjects=subjects,
        selected_subject=selected_subject, roster=roster, marks=marks,
        marks_revision=revision
    )


def save_faculty_marks():
    subject_id = request.form.get("subject_id", type=int)
    term_id = request.form.get("term_id", type=int)
    if subject_id is None or subject_id <= 0 or term_id is None:
        flash("Select a valid subject and academic term.", "error")
        return redirect(url_for("faculty_marks"))

    return_url = url_for("faculty_marks", subject_id=subject_id)
    if request.form.get("confirm_marks") != "yes":
        flash("Review the marks and confirm before saving.", "error")
        return redirect(return_url)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.autocommit = False
        profile = get_faculty_profile(cursor)
        # Coordinate marks updates with the institute-wide term transition.
        term = get_institute_current_term(cursor, lock=True)
        if term is None or term["term_id"] != term_id:
            raise ValueError("The academic term has changed. Reload the marks page.")
        subject = get_faculty_assigned_subject(
            cursor, profile, term, subject_id, lock=True
        )
        if subject is None:
            abort(404)
        if subject["course_type"] not in MARKS_COURSE_TYPES:
            raise ValueError("Marks are available for theory and practical teaching courses.")

        roster = get_faculty_subject_roster(
            cursor, subject, term, date.today(), lock=True
        )
        if not roster:
            raise ValueError("No eligible students are enrolled in this subject.")

        marks = get_faculty_subject_marks(cursor, subject, term, lock=True)
        if request.form.get("marks_revision") != faculty_marks_revision(roster, marks):
            raise ValueError("The marks or student roster changed. Reload and review before saving.")

        expected = {
            f"{prefix}_{student['student_id']}"
            for student in roster for prefix in ("g1", "g2", "final")
        }
        submitted = {
            key for key in request.form if key.startswith(("g1_", "g2_", "final_"))
        }
        if submitted != expected or any(len(request.form.getlist(key)) != 1 for key in expected):
            raise ValueError("The submitted student list or marks fields are invalid. Reload the page.")

        updates = []
        for student in roster:
            student_id = student["student_id"]
            previous = marks.get(student_id)
            previous_values = (
                (previous["G1"], previous["G2"], previous["final_marks"])
                if previous else (None, None, None)
            )
            try:
                new_values = (
                    parse_faculty_mark(request.form[f"g1_{student_id}"], 20),
                    parse_faculty_mark(request.form[f"g2_{student_id}"], 20),
                    parse_faculty_mark(request.form[f"final_{student_id}"], 100, decimal=True)
                )
            except ValueError as error:
                raise ValueError(f"{student['roll_number']}: {error}") from None
            if previous_values == new_values:
                continue
            if any(old is not None and new is None for old, new in zip(previous_values, new_values)):
                if request.form.get("confirm_clear") != "yes":
                    raise ValueError("A recorded mark was cleared. Confirm removal of previously recorded marks before saving.")
            updates.append((student_id, previous, new_values))

        for student_id, previous, values in updates:
            demo = bool(term["is_demo"] or (previous and previous["is_demo"]))
            if previous is not None:
                cursor.execute("""
                    UPDATE marks SET G1 = %s, G2 = %s, final_marks = %s, is_demo = %s
                    WHERE student_id = %s AND subject_id = %s AND term_id = %s
                """, (*values, demo, student_id, subject_id, term_id))
            else:
                cursor.execute("""
                    INSERT INTO marks
                        (student_id, subject_id, term_id, G1, G2, final_marks, is_demo)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (student_id, subject_id, term_id, *values, demo))

        connection.commit()
        if updates:
            flash(f"Marks saved successfully for {len(updates)} student(s). Student results have been updated.", "success")
        else:
            flash("No marks were changed.", "success")
    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
    except IntegrityError:
        connection.rollback()
        flash("Marks could not be saved because the records changed. Reload the page.", "error")
    except Exception as error:
        connection.rollback()
        if getattr(error, "code", None) == 404:
            raise
        app.logger.exception("Faculty marks save failed")
        flash("Marks could not be saved. No changes were committed.", "error")
    finally:
        cursor.close()
        connection.close()

    return redirect(return_url)


# ==============================================
# FACULTY STUDENT PERFORMANCE AND AI ANALYSIS
# ==============================================

def get_faculty_subject_performance(cursor, subject, term):
    # One row per eligible current-term student. Use the same finalized,
    # enrollment-date-aware attendance rules as the student portal.
    cursor.execute("""
        SELECT st.student_id, st.roll_number, st.full_name,
               st.previous_failures, st.studytime,
               m.G1, m.G2, m.final_marks, m.is_demo AS marks_is_demo,
               COALESCE(a.total_classes, 0) AS total_classes,
               COALESCE(a.present_classes, 0) AS present_classes,
               COALESCE(a.attendance_is_demo, FALSE) AS attendance_is_demo
        FROM student_subjects e
        JOIN students st ON st.student_id = e.student_id
            AND st.department_id = %s
            AND st.semester = %s
            AND st.academic_status = 'Active'
        LEFT JOIN marks m ON m.student_id = e.student_id
                         AND m.subject_id = e.subject_id
                         AND m.term_id = e.term_id
        LEFT JOIN (
            SELECT ar.student_id, COUNT(*) AS total_classes,
                   SUM(CASE WHEN ar.status = 'Present' THEN 1 ELSE 0 END)
                       AS present_classes,
                   MAX(c.is_demo) AS attendance_is_demo
            FROM attendance ar
            JOIN class_sessions c ON c.session_id = ar.session_id
                                 AND c.subject_id = ar.subject_id
                                 AND c.term_id = ar.term_id
                                 AND c.class_date = ar.attendance_date
            JOIN student_subjects se ON se.student_id = ar.student_id
                                    AND se.subject_id = ar.subject_id
                                    AND se.term_id = ar.term_id
            WHERE ar.subject_id = %s AND ar.term_id = %s
              AND c.is_finalized = TRUE
              AND c.class_date <= CURDATE()
              AND c.class_date >= se.enrolled_on
              AND (se.withdrawn_on IS NULL OR c.class_date < se.withdrawn_on)
            GROUP BY ar.student_id
        ) a ON a.student_id = e.student_id
        WHERE e.subject_id = %s AND e.term_id = %s
          AND e.enrolled_on <= CURDATE()
          AND (e.withdrawn_on IS NULL OR e.withdrawn_on > CURDATE())
        ORDER BY st.roll_number, st.student_id
    """, (
        subject["department_id"], subject["semester"],
        subject["subject_id"], term["term_id"],
        subject["subject_id"], term["term_id"]
    ))
    return cursor.fetchall()


def build_faculty_performance(rows, subject, term):
    counts = {"Low": 0, "Medium": 0, "High": 0}
    total_classes = 0
    present_classes = 0
    results = []

    for source in rows:
        row = dict(source)
        row["total_classes"] = int(row["total_classes"])
        row["present_classes"] = int(row["present_classes"])
        total_classes += row["total_classes"]
        present_classes += row["present_classes"]
        row["attendance_percentage"] = (
            round(100 * row["present_classes"] / row["total_classes"], 2)
            if row["total_classes"] else None
        )
        for field in ("G1", "G2", "final_marks"):
            row[field] = float(row[field]) if row[field] is not None else None

        row["has_demo_data"] = bool(
            term["is_demo"] or row["attendance_is_demo"] or row["marks_is_demo"]
        )
        # Do not compare students on an invented semester-wide risk score.
        # Only the selected course's G1/G2 are supplied to the existing model.
        risk_subject = {
            **subject,
            "G1": row["G1"], "G2": row["G2"],
            "final_marks": row["final_marks"],
            "term_is_demo": term["is_demo"],
            "marks_is_demo": row["marks_is_demo"]
        }
        risk, status = predict_academic_risk(row, [risk_subject])
        row["risk_level"] = risk["risk_level"] if risk else None
        row["risk_score"] = risk["risk_score"] if risk else None
        row["risk_retrospective"] = risk["highest_retrospective"] if risk else False
        row["risk_status"] = status
        if row["risk_level"] in counts:
            counts[row["risk_level"]] += 1

        # These private model inputs are not displayed on the faculty page.
        row.pop("previous_failures", None)
        row.pop("studytime", None)
        results.append(row)

    final_marks = [row["final_marks"] for row in results if row["final_marks"] is not None]
    assessed_count = sum(counts.values())
    stats = {
        "student_count": len(results),
        "attendance_percentage": (
            round(100 * present_classes / total_classes, 2) if total_classes else None
        ),
        "average_final_marks": (
            round(sum(final_marks) / len(final_marks), 2) if final_marks else None
        ),
        "graded_count": len(final_marks),
        "risk_counts": counts,
        "assessed_count": assessed_count,
        "not_assessed_count": len(results) - assessed_count,
        "has_demo_data": any(row["has_demo_data"] for row in results)
    }
    return results, stats


@app.route("/faculty/performance")
@faculty_required
def faculty_performance():
    selected_subject = None
    rows = []
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
        subjects = get_faculty_current_subjects(cursor, profile, term)
        if term and request.args.get("subject_id"):
            subject_id = request.args.get("subject_id", type=int)
            if subject_id is None or subject_id <= 0:
                abort(404)
            selected_subject = get_faculty_assigned_subject(
                cursor, profile, term, subject_id
            )
            if selected_subject is None:
                abort(404)
            rows = get_faculty_subject_performance(cursor, selected_subject, term)
    finally:
        cursor.close()
        connection.close()

    # Close the database connection before calling the ML model.
    results, stats = (
        build_faculty_performance(rows, selected_subject, term)
        if selected_subject else ([], None)
    )
    return render_template(
        "faculty/performance.html",
        username=session["username"],
        full_name=profile["full_name"],
        role="faculty",
        profile=profile,
        term=term,
        subjects=subjects,
        selected_subject=selected_subject,
        results=results,
        stats=stats
    )


# ==============================================
# FACULTY FEEDBACK AND SENTIMENT ANALYSIS
# ==============================================

@app.route("/faculty/feedback")
@faculty_required
def faculty_feedback():
    selected_subject = None
    rows = []
    selected_sentiment = request.args.get("sentiment", "all")
    sentiment_categories = ("Positive", "Neutral", "Negative", "Not analysed")
    if selected_sentiment not in ("all", *sentiment_categories):
        abort(400)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
        subjects = [
            subject for subject in get_faculty_current_subjects(cursor, profile, term)
            if subject["course_type"] in MARKS_COURSE_TYPES
        ]

        if term and request.args.get("subject_id"):
            subject_id = request.args.get("subject_id", type=int)
            if subject_id is None or subject_id <= 0:
                abort(404)
            selected_subject = get_faculty_assigned_subject(
                cursor, profile, term, subject_id
            )
            if (
                selected_subject is None
                or selected_subject["course_type"] not in MARKS_COURSE_TYPES
            ):
                abort(404)

        if term:
            # Use both the faculty recorded at submission and current
            # subject ownership. Do not expose student IDs, names, roll
            # numbers, email addresses or exact submission timestamps.
            query = """
                SELECT s.subject_id, s.subject_name,
                       COALESCE(s.official_subject_code, s.subject_code) AS subject_code,
                       s.semester, fb.comment, fb.sentiment, fb.is_demo
                FROM feedback fb
                JOIN subjects s ON s.subject_id = fb.subject_id
                JOIN faculty_subject_allocations a
                    ON a.subject_id = s.subject_id AND a.term_id = fb.term_id
                WHERE fb.term_id = %s
                  AND fb.faculty_id = %s AND a.faculty_id = %s
                  AND s.department_id = %s
                  AND MOD(s.semester, 2) = %s
                  AND s.curriculum_scheme <> 'DEMO'
                  AND s.course_type IN ('theory', 'practical', 'theory_practical')
            """
            parameters = [
                term["term_id"], profile["faculty_id"], profile["faculty_id"],
                profile["department_id"], 1 if term["term_kind"] == "Odd" else 0
            ]
            if selected_subject:
                query += " AND s.subject_id = %s"
                parameters.append(selected_subject["subject_id"])
            query += " ORDER BY fb.submitted_at DESC, fb.feedback_id DESC"
            cursor.execute(query, tuple(parameters))
            rows = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    # Sentiment was saved when the feedback was submitted. Missing
    # sentiment stays unanalysed rather than being called neutral.
    counts = {category: 0 for category in sentiment_categories}
    for row in rows:
        if row["sentiment"] not in sentiment_categories:
            row["sentiment"] = "Not analysed"
        counts[row["sentiment"]] += 1

    total = len(rows)
    visible_feedback = [
        row for row in rows
        if selected_sentiment == "all" or row["sentiment"] == selected_sentiment
    ]
    return render_template(
        "faculty/feedback.html",
        username=session["username"],
        full_name=profile["full_name"],
        role="faculty",
        profile=profile,
        term=term,
        subjects=subjects,
        selected_subject=selected_subject,
        selected_sentiment=selected_sentiment,
        feedback_counts=counts,
        feedback_total=total,
        feedback_records=visible_feedback,
        has_demo_data=any(row["is_demo"] for row in rows)
    )


# ==============================================
# FACULTY PROFILE
# ==============================================

@app.route("/faculty/profile")
@faculty_required
def faculty_profile():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # The current faculty account is always taken from the session.
        profile = get_faculty_profile(cursor)
        term = get_institute_current_term(cursor)
    finally:
        cursor.close()
        connection.close()

    return render_template(
        "faculty/profile.html",
        username=session["username"],
        full_name=profile["full_name"],
        role="faculty",
        profile=profile,
        term=term
    )


# ==============================================
# STUDENT ACADEMIC MODULE
# ==============================================

def student_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "student":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def get_current_academic_term(cursor, semester, lock=False):
    # Only the institute-wide active cycle can supply current enrollments.
    query = """
        SELECT term_id, academic_year, term_kind, is_demo
        FROM academic_terms
        WHERE is_current = TRUE AND term_kind = %s
        ORDER BY is_demo ASC, academic_year DESC, term_id DESC
        LIMIT 1
        """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query, ("Odd" if semester % 2 else "Even",))
    return cursor.fetchone()


def enroll_current_compulsory_subjects(cursor, student_id):
    # Called inside the existing account-creation transaction.
    # Never create attendance, marks or feedback for a new student.
    cursor.execute(
        """
        SELECT semester, academic_status FROM students WHERE student_id = %s
        """,
        (student_id,)
    )
    student = cursor.fetchone()

    if student is None or student["academic_status"] != "Active":
        return

    term = get_current_academic_term(cursor, student["semester"], lock=True)
    if term is None:
        return

    cursor.execute(
        """
        INSERT INTO student_subjects
            (student_id, subject_id, term_id, enrolled_on)
        SELECT st.student_id, s.subject_id, %s, CURDATE()
        FROM students st
        JOIN subjects s ON s.department_id = st.department_id
                       AND s.semester = st.semester
        JOIN departments d ON d.department_id = st.department_id
        LEFT JOIN student_subjects e ON e.student_id = st.student_id
                                    AND e.subject_id = s.subject_id
                                    AND e.term_id = %s
        WHERE st.student_id = %s
          AND st.academic_status = 'Active'
          AND s.curriculum_scheme = CASE
                WHEN st.semester <= 2
                  OR (d.department_code = 'CSE' AND st.semester <= 5)
                THEN 'NEP_2020'
                ELSE 'SCTE_2018'
              END
          AND s.elective_group IS NULL
          AND e.student_id IS NULL
        """,
        (term["term_id"], term["term_id"], student_id)
    )


def get_student_profile(cursor):
    cursor.execute(
        """
        SELECT st.student_id, st.full_name, st.roll_number,
               st.department_id, st.semester,
               st.previous_failures, st.studytime, st.academic_status,
               d.department_code, d.department_name,
               u.email, u.email_verified, u.demo_email
        FROM students st
        JOIN departments d ON d.department_id = st.department_id
        JOIN users u ON u.user_id = st.user_id
        WHERE st.user_id = %s
        """,
        (session["user_id"],)
    )
    profile = cursor.fetchone()

    if profile is None:
        abort(404)

    return profile


def get_student_academic_data(cursor):
    profile = get_student_profile(cursor)
    student_id = profile["student_id"]
    term = (
        get_current_academic_term(cursor, profile["semester"])
        if profile["academic_status"] == "Active" else None
    )

    # Read all of this student's actual enrollments, preserving past terms.
    # The joins use the full enrollment key, not only the subject ID.
    cursor.execute(
        """
        SELECT s.subject_id, s.subject_name,
               s.subject_code AS internal_subject_code,
               COALESCE(s.official_subject_code, s.subject_code) AS subject_code,
               s.department_id, s.semester, s.course_type,
               s.curriculum_scheme, s.elective_group, s.elective_option,
               e.term_id, e.enrolled_on, e.withdrawn_on,
               t.academic_year, t.term_kind, t.is_demo AS term_is_demo,
               (e.enrolled_on <= CURDATE() AND
                (e.withdrawn_on IS NULL OR e.withdrawn_on > CURDATE()))
                   AS enrollment_active,
               a.faculty_id, f.full_name AS faculty_name,
               COALESCE(fu.is_active AND fu.role = 'faculty', FALSE)
                   AS faculty_active,
               m.G1, m.G2, m.final_marks, m.is_demo AS marks_is_demo
        FROM student_subjects e
        JOIN subjects s ON s.subject_id = e.subject_id
        JOIN academic_terms t ON t.term_id = e.term_id
        LEFT JOIN faculty_subject_allocations a
            ON a.subject_id = e.subject_id AND a.term_id = e.term_id
        LEFT JOIN faculty f ON f.faculty_id = a.faculty_id
        LEFT JOIN users fu ON fu.user_id = f.user_id
        LEFT JOIN marks m ON m.student_id = e.student_id
                         AND m.subject_id = e.subject_id
                         AND m.term_id = e.term_id
        WHERE e.student_id = %s
        ORDER BY t.academic_year DESC, t.term_id DESC,
                 s.semester, s.subject_code
        """,
        (student_id,)
    )
    history = cursor.fetchall()

    # Feedback is a one-to-many relationship. Keep it separate from
    # enrollment history so multiple comments cannot duplicate subjects,
    # attendance totals, marks, charts or academic risk inputs.
    cursor.execute(
        """
        SELECT fb.feedback_id, fb.subject_id, fb.term_id,
               s.subject_name, s.semester, t.academic_year,
               fb.comment AS feedback_comment, fb.sentiment,
               fb.submitted_at, fb.is_demo AS feedback_is_demo
        FROM feedback fb
        JOIN subjects s ON s.subject_id = fb.subject_id
        JOIN academic_terms t ON t.term_id = fb.term_id
        WHERE fb.student_id = %s
        ORDER BY fb.submitted_at DESC, fb.feedback_id DESC
        """,
        (student_id,)
    )
    feedback_history = cursor.fetchall()

    feedback_by_enrollment = {}
    for feedback_record in feedback_history:
        key = (feedback_record["subject_id"], feedback_record["term_id"])
        summary = feedback_by_enrollment.setdefault(
            key, {"count": 0, "has_demo_data": False}
        )
        summary["count"] += 1
        summary["has_demo_data"] = (
            summary["has_demo_data"] or bool(feedback_record["feedback_is_demo"])
        )

    # Count recorded, finalized attendance only. Unmarked sessions must
    # not be treated as absences, especially for newly admitted students.
    cursor.execute(
        """
        SELECT a.subject_id, a.term_id,
               COUNT(*) AS total_classes,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END)
                   AS present_classes,
               MAX(c.is_demo) AS attendance_is_demo
        FROM attendance a
        JOIN class_sessions c ON c.session_id = a.session_id
                             AND c.subject_id = a.subject_id
                             AND c.term_id = a.term_id
                             AND c.class_date = a.attendance_date
        JOIN student_subjects e ON e.student_id = a.student_id
                               AND e.subject_id = a.subject_id
                               AND e.term_id = a.term_id
        WHERE a.student_id = %s
          AND c.is_finalized = TRUE
          AND c.class_date <= CURDATE()
          AND c.class_date >= e.enrolled_on
          AND (e.withdrawn_on IS NULL OR c.class_date < e.withdrawn_on)
        GROUP BY a.subject_id, a.term_id
        """,
        (student_id,)
    )
    attendance = {
        (row["subject_id"], row["term_id"]): row
        for row in cursor.fetchall()
    }

    subjects = []
    for row in history:
        record = attendance.get((row["subject_id"], row["term_id"]), {})
        row["total_classes"] = int(record.get("total_classes") or 0)
        row["present_classes"] = int(record.get("present_classes") or 0)
        row["absent_classes"] = row["total_classes"] - row["present_classes"]
        row["attendance_percentage"] = (
            round(100 * row["present_classes"] / row["total_classes"], 2)
            if row["total_classes"] else None
        )
        row["attendance_is_demo"] = bool(record.get("attendance_is_demo"))
        feedback_summary = feedback_by_enrollment.get(
            (row["subject_id"], row["term_id"]), {}
        )
        row["feedback_count"] = feedback_summary.get("count", 0)
        row["feedback_is_demo"] = bool(feedback_summary.get("has_demo_data"))
        row["has_demo_data"] = bool(
            row["attendance_is_demo"] or row["marks_is_demo"]
            or row["feedback_is_demo"]
        )

        # Convert Decimal values for chart serialization, preserving NULL.
        for key in ("G1", "G2", "final_marks"):
            row[key] = float(row[key]) if row[key] is not None else None

        if (
            term is not None
            and row["term_id"] == term["term_id"]
            and row["department_id"] == profile["department_id"]
            and row["semester"] == profile["semester"]
            and row["enrollment_active"]
        ):
            subjects.append(row)

    total_classes = sum(row["total_classes"] for row in subjects)
    present_classes = sum(row["present_classes"] for row in subjects)

    def average(field):
        values = [row[field] for row in subjects if row[field] is not None]
        return round(sum(values) / len(values), 2) if values else None

    stats = {
        "subject_count": len(subjects),
        "total_classes": total_classes,
        "present_classes": present_classes,
        "absent_classes": total_classes - present_classes,
        "attendance_percentage": (
            round(100 * present_classes / total_classes, 2)
            if total_classes else None
        ),
        "average_G1": average("G1"),
        "average_G2": average("G2"),
        "average_marks": average("final_marks"),
        "graded_subjects": sum(row["final_marks"] is not None for row in subjects),
        "feedback_count": sum(row["feedback_count"] for row in subjects),
        "has_demo_data": any(row["has_demo_data"] for row in subjects)
    }

    progress_data = {
        "labels": [row["subject_name"] for row in subjects],
        "attendance": [row["attendance_percentage"] for row in subjects],
        "G1": [row["G1"] for row in subjects],
        "G2": [row["G2"] for row in subjects],
        "marks": [row["final_marks"] for row in subjects]
    }

    return {
        "profile": profile,
        "term": term,
        "subjects": subjects,
        "history": history,
        "feedback_history": feedback_history,
        "stats": stats,
        "progress_data": progress_data,
        "risk_prediction": None,
        "risk_status": "Not evaluated",
        "feedback_subjects": [
            row for row in subjects
            if row["faculty_active"]
            and row["course_type"] in ("theory", "practical", "theory_practical")
        ]
    }


def render_student_page(template):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        data = get_student_academic_data(cursor)
    finally:
        cursor.close()
        connection.close()

    # Keep the existing feedback template's history variable compatible
    # while leaving academic history at one row per enrollment.
    if template == "student/feedback.html":
        data["history"] = data["feedback_history"]

    # Infer only on the two pages that show academic risk.
    # Database connections are closed before model inference.
    if template in ("student/dashboard.html", "student/progress.html"):
        data["risk_prediction"], data["risk_status"] = predict_academic_risk(
            data["profile"], data["subjects"]
        )

    return render_template(
        template,
        username=session["username"],
        full_name=data["profile"]["full_name"],
        role="student",
        **data
    )


@app.route("/student/subjects")
@student_required
def student_subjects():
    return render_student_page("student/subjects.html")


@app.route("/student/attendance")
@student_required
def student_attendance():
    return render_student_page("student/attendance.html")


@app.route("/student/results")
@student_required
def student_results():
    return render_student_page("student/results.html")


@app.route("/student/progress")
@student_required
def student_progress():
    return render_student_page("student/progress.html")


@app.route("/student/profile")
@student_required
def student_profile():
    return render_student_page("student/profile.html")


@app.route("/student/feedback", methods=["GET", "POST"])
@student_required
def student_feedback():
    if request.method == "GET":
        return render_student_page("student/feedback.html")

    subject_id = request.form.get("subject_id", type=int)
    comment = request.form.get("comment", "").strip()

    if subject_id is None or not 10 <= len(comment) <= 1000:
        flash("Select a subject and enter feedback of 10 to 1000 characters.", "error")
        return redirect(url_for("student_feedback"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        profile = get_student_profile(cursor)
        if profile["academic_status"] != "Active":
            flash("Feedback is only available to academically active students.", "error")
            return redirect(url_for("student_feedback"))
        term = get_current_academic_term(cursor, profile["semester"], lock=True)
        if term is None:
            flash("No current academic term is available.", "error")
            return redirect(url_for("student_feedback"))

        # Validate ownership, current enrollment and faculty assignment
        # on the server. Never trust a student ID or faculty ID from the form.
        # Save feedback even if the sentiment model is unavailable.
        sentiment = predict_sentiment(comment)

        cursor.execute(
            """
            INSERT INTO feedback
                (student_id, subject_id, comment, sentiment,
                 term_id, faculty_id, is_demo)
            SELECT e.student_id, e.subject_id, %s, %s,
                   e.term_id, a.faculty_id, FALSE
            FROM student_subjects e
            JOIN students st ON st.student_id = e.student_id
            JOIN subjects s ON s.subject_id = e.subject_id
                           AND s.department_id = st.department_id
                           AND s.semester = st.semester
            JOIN faculty_subject_allocations a
                ON a.subject_id = e.subject_id AND a.term_id = e.term_id
            JOIN faculty f ON f.faculty_id = a.faculty_id
            JOIN users fu ON fu.user_id = f.user_id
                         AND fu.is_active = TRUE AND fu.role = 'faculty'
            JOIN academic_terms t ON t.term_id = e.term_id
                                AND t.is_current = TRUE
            WHERE st.user_id = %s AND e.subject_id = %s AND e.term_id = %s
              AND st.academic_status = 'Active'
              AND e.enrolled_on <= CURDATE()
              AND (e.withdrawn_on IS NULL OR e.withdrawn_on > CURDATE())
              AND s.curriculum_scheme <> 'DEMO'
              AND s.course_type IN ('theory', 'practical', 'theory_practical')
            """,
            (comment, sentiment, session["user_id"], subject_id, term["term_id"])
        )

        if cursor.rowcount != 1:
            connection.rollback()
            flash("Feedback is unavailable for this subject.", "error")
        else:
            connection.commit()
            if sentiment is None:
                flash("Feedback saved. Sentiment analysis is currently unavailable.", "success")
            else:
                flash("Your feedback has been submitted successfully.", "success")

    except IntegrityError:
        connection.rollback()
        flash("Feedback could not be saved.", "error")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("student_feedback"))


# ==============================================
# STUDENT SYLLABUS
# ==============================================

@app.route("/student/syllabus", methods=["GET"])
def student_syllabus():

    if "user_id" not in session:

        return redirect(url_for("login"))

    if session.get("role") != "student":

        abort(403)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                s.full_name,
                s.semester,
                d.department_code,
                d.department_name
            FROM students s
            JOIN departments d
                ON s.department_id = d.department_id
            WHERE s.user_id = %s
            """,
            (session["user_id"],)
        )

        profile = cursor.fetchone()

    finally:

        cursor.close()
        connection.close()

    if profile is None:

        abort(404)

    department_code = profile["department_code"]
    current_semester = profile["semester"]

    if department_code not in ("CSE", "EE", "PT"):

        abort(404)

    if current_semester not in range(1, 7):

        abort(404)

    # Default to the student's own semester.

    semester_value = request.args.get(
        "semester", str(current_semester)
    )

    if semester_value not in ("1", "2", "3", "4", "5", "6"):

        abort(400)

    selected_semester = int(semester_value)

    # Match the existing PDF filenames and curriculum versions.

    if selected_semester <= 2:

        syllabus_suffix = "NEP"
        curriculum_label = "NEP - Common First Year"

    elif department_code == "CSE" and selected_semester <= 5:

        syllabus_suffix = "NEP_Draft"
        curriculum_label = "NEP 2020 (Draft)"

    else:

        syllabus_suffix = "2018"
        curriculum_label = "SCTE 2018 (Older Curriculum)"

    syllabus_filename = (
        f"{department_code}_Semester_"
        f"{selected_semester:02d}_{syllabus_suffix}.pdf"
    )

    syllabus_path = (
        f"syllabus/{department_code}/{syllabus_filename}"
    )

    syllabus_available = os.path.isfile(
        os.path.join(app.static_folder, syllabus_path)
    )

    syllabus_url = (
        url_for("static", filename=syllabus_path)
        if syllabus_available else None
    )

    return render_template(
        "student/syllabus.html",
        username=session["username"],
        role="student",
        full_name=profile["full_name"],
        department_code=department_code,
        department_name=profile["department_name"],
        current_semester=current_semester,
        selected_semester=selected_semester,
        available_semesters=range(1, 7),
        curriculum_label=curriculum_label,
        syllabus_filename=syllabus_filename,
        syllabus_available=syllabus_available,
        syllabus_url=syllabus_url
    )


# ==============================================
# ADMIN ACADEMIC MANAGEMENT
# ==============================================

def next_academic_cycle(term):
    """Return the next teaching cycle without modifying the database."""
    if term["term_kind"] == "Odd":
        return term["academic_year"], "Even"

    match = re.fullmatch(r"(\d{4})-(\d{2}|\d{4})", term["academic_year"])
    if not match:
        raise ValueError("The current academic year has an invalid format.")

    start_year = int(match.group(1))
    expected_end = str(start_year + 1)
    if match.group(2) not in (expected_end, expected_end[-2:]):
        raise ValueError("The current academic year is inconsistent.")

    next_year = start_year + 1
    return f"{next_year}-{str(next_year + 1)[-2:]}", "Odd"


def get_institute_current_term(cursor, lock=False):
    query = """
        SELECT term_id, academic_year, term_kind, is_demo, term_run
        FROM academic_terms
        WHERE is_current = TRUE
    """
    if lock:
        query += " FOR UPDATE"
    cursor.execute(query)
    terms = cursor.fetchall()
    if len(terms) > 1:
        raise ValueError("More than one academic term is active. Check the database.")
    return terms[0] if terms else None


def get_promotion_candidates(cursor, term, lock=False):
    # Academic status is separate from the ability to sign in.
    # Archived demonstration accounts and held/completed students are excluded.
    query = """
        SELECT st.student_id, st.user_id, st.full_name, st.roll_number,
               st.department_id, st.semester, d.department_code,
               (SELECT COUNT(*)
                FROM student_subjects e
                WHERE e.student_id = st.student_id AND e.term_id = %s
                  AND e.withdrawn_on IS NULL) AS enrolled_subject_count
        FROM students st
        JOIN departments d ON d.department_id = st.department_id
        WHERE st.academic_status = 'Active'
          AND MOD(st.semester, 2) = %s
        ORDER BY d.department_code, st.semester, st.roll_number, st.student_id
    """
    if lock:
        query += " FOR UPDATE"

    cursor.execute(
        query,
        (term["term_id"], 1 if term["term_kind"] == "Odd" else 0)
    )
    return cursor.fetchall()


@app.route("/admin/academics")
@admin_required
def manage_academics():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        current_term = get_institute_current_term(cursor)
        students = get_promotion_candidates(cursor, current_term) if current_term else []

        cursor.execute("""
            SELECT department_id, department_code, department_name
            FROM departments ORDER BY department_code
        """)
        departments = cursor.fetchall()

        batch_counts = {}
        for student in students:
            key = (student["department_id"], student["semester"])
            batch_counts[key] = batch_counts.get(key, 0) + 1

        semesters = (
            [1, 3, 5] if current_term["term_kind"] == "Odd" else [2, 4, 6]
        ) if current_term else []
        batches = [
            {
                "department_id": department["department_id"],
                "department_code": department["department_code"],
                "department_name": department["department_name"],
                "semester": semester,
                "student_count": batch_counts.get((department["department_id"], semester), 0)
            }
            for department in departments
            for semester in semesters
        ]

        cursor.execute("""
            SELECT academic_status, COUNT(*) AS student_count
            FROM students GROUP BY academic_status
        """)
        status_counts = {
            "Active": 0, "On Hold": 0, "Completed": 0, "Demo Archive": 0
        }
        for row in cursor.fetchall():
            status_counts[row["academic_status"]] = int(row["student_count"])

        cursor.execute("""
            SELECT st.student_id, st.full_name, st.roll_number, st.semester,
                   d.department_code
            FROM students st
            JOIN departments d ON d.department_id = st.department_id
            WHERE st.academic_status = 'On Hold'
            ORDER BY d.department_code, st.semester, st.roll_number
        """)
        held_students = cursor.fetchall()

        cursor.execute("""
            SELECT term_id, academic_year, term_kind, is_demo, is_current, term_run
            FROM academic_terms ORDER BY term_id DESC
        """)
        terms = cursor.fetchall()

        next_year, next_kind = next_academic_cycle(current_term) if current_term else (None, None)

        return render_template(
            "admin/academic_management.html",
            username=session["username"],
            role="admin",
            current_term=current_term,
            next_year=next_year,
            next_kind=next_kind,
            batches=batches,
            students=students,
            held_students=held_students,
            terms=terms,
            status_counts=status_counts,
            stats={
                "total_students": sum(status_counts.values()),
                "current_students": len(students),
                "active_batches": sum(row["student_count"] > 0 for row in batches),
                "waiting_students": status_counts["Active"] - len(students),
                "held_students": status_counts["On Hold"],
                "completed_students": status_counts["Completed"],
                "archived_students": status_counts["Demo Archive"]
            }
        )

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/subject-allocation")
@admin_required
def manage_subject_allocations():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        current_term = get_institute_current_term(cursor)

        cursor.execute("""
            SELECT term_id, academic_year, term_kind, is_demo, is_current, term_run
            FROM academic_terms ORDER BY term_id DESC
        """)
        terms = cursor.fetchall()
        selected_term_id = request.args.get("term_id", type=int)
        if selected_term_id is None:
            selected_term_id = current_term["term_id"] if current_term else None

        selected_term = next(
            (term for term in terms if term["term_id"] == selected_term_id),
            None
        )
        if selected_term_id is not None and selected_term is None:
            abort(404)

        cursor.execute("""
            SELECT department_id, department_code, department_name
            FROM departments ORDER BY department_code
        """)
        departments = cursor.fetchall()

        department_filter = request.args.get("department_id", 0, type=int)
        semester_filter = request.args.get("semester", 0, type=int)

        if department_filter not in {0, *(d["department_id"] for d in departments)}:
            abort(400)

        semesters = (
            [1, 3, 5] if selected_term["term_kind"] == "Odd" else [2, 4, 6]
        ) if selected_term else []

        if semester_filter not in [0, *semesters]:
            abort(400)

        cursor.execute("""
            SELECT f.faculty_id, f.full_name, f.employee_id, f.department_id
            FROM faculty f
            JOIN users u ON u.user_id = f.user_id
            WHERE u.role = 'faculty' AND u.is_active = TRUE
            ORDER BY f.full_name, f.faculty_id
        """)
        faculty_by_department = {}
        for faculty in cursor.fetchall():
            faculty_by_department.setdefault(faculty["department_id"], []).append(faculty)

        subjects = []
        if selected_term:
            query = """
                SELECT s.subject_id, s.department_id, d.department_code,
                       s.subject_name,
                       COALESCE(s.official_subject_code, s.subject_code) AS subject_code,
                       s.semester, s.course_type, a.faculty_id,
                       f.full_name AS faculty_name, f.employee_id,
                       COALESCE(u.is_active AND u.role = 'faculty', FALSE) AS faculty_active
                FROM subjects s
                JOIN departments d ON d.department_id = s.department_id
                LEFT JOIN faculty_subject_allocations a
                    ON a.subject_id = s.subject_id AND a.term_id = %s
                LEFT JOIN faculty f ON f.faculty_id = a.faculty_id
                LEFT JOIN users u ON u.user_id = f.user_id
                WHERE s.curriculum_scheme <> 'DEMO'
                  AND MOD(s.semester, 2) = %s
            """
            parameters = [
                selected_term["term_id"],
                1 if selected_term["term_kind"] == "Odd" else 0
            ]
            if department_filter:
                query += " AND s.department_id = %s"
                parameters.append(department_filter)
            if semester_filter:
                query += " AND s.semester = %s"
                parameters.append(semester_filter)

            query += " ORDER BY d.department_code, s.semester, s.subject_name, s.subject_id"
            cursor.execute(query, tuple(parameters))
            subjects = cursor.fetchall()

        editable = bool(
            selected_term and current_term
            and selected_term["term_id"] == current_term["term_id"]
        )

        return render_template(
            "admin/subject_allocation.html",
            username=session["username"],
            role="admin",
            terms=terms,
            current_term=current_term,
            selected_term=selected_term,
            departments=departments,
            semesters=semesters,
            department_filter=department_filter,
            semester_filter=semester_filter,
            faculty_by_department=faculty_by_department,
            subjects=subjects,
            editable=editable,
            stats={
                "total_subjects": len(subjects),
                "assigned_subjects": sum(row["faculty_id"] is not None for row in subjects),
                "unassigned_subjects": sum(row["faculty_id"] is None for row in subjects)
            }
        )

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/subject-allocation/assign", methods=["POST"])
@admin_required
def assign_subject_faculty():
    term_id = request.form.get("term_id", type=int)
    subject_id = request.form.get("subject_id", type=int)
    faculty_id = request.form.get("faculty_id", type=int)
    expected_faculty_id = request.form.get("expected_faculty_id", type=int)

    return_url = url_for(
        "manage_subject_allocations",
        term_id=term_id if term_id and term_id > 0 else None,
        department_id=request.form.get("department_id", 0, type=int),
        semester=request.form.get("semester", 0, type=int)
    )

    if (
        term_id is None or term_id <= 0 or subject_id is None or subject_id <= 0
        or faculty_id is None or faculty_id < 0
        or expected_faculty_id is None or expected_faculty_id < 0
    ):
        flash("Select a valid subject, term and faculty member.", "error")
        return redirect(return_url)

    # Zero is the explicit form value for an unassigned subject.
    faculty_id = faculty_id or None
    expected_faculty_id = expected_faculty_id or None

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.autocommit = False

        # All attendance, marks, feedback and term-transition writes lock the
        # active term first. Serialize assignment changes with those writes.
        term = get_institute_current_term(cursor, lock=True)
        if term is None or term["term_id"] != term_id:
            raise ValueError("Only the current academic term can be changed. Reload the allocation page.")

        cursor.execute("""
            SELECT subject_id, subject_name, department_id, semester
            FROM subjects
            WHERE subject_id = %s AND curriculum_scheme <> 'DEMO'
              AND MOD(semester, 2) = %s
            FOR UPDATE
        """, (subject_id, 1 if term["term_kind"] == "Odd" else 0))
        subject = cursor.fetchone()

        if subject is None:
            raise ValueError("The subject does not belong to the current semester cycle.")

        cursor.execute("""
            SELECT faculty_id
            FROM faculty_subject_allocations
            WHERE term_id = %s AND subject_id = %s
            FOR UPDATE
        """, (term_id, subject_id))
        allocation = cursor.fetchone()
        previous_faculty_id = allocation["faculty_id"] if allocation else None

        if previous_faculty_id != expected_faculty_id:
            raise ValueError("The allocation has changed. Reload and review before saving.")

        if faculty_id == previous_faculty_id:
            connection.rollback()
            flash("No changes were made to the subject allocation.", "success")
            return redirect(return_url)

        if faculty_id is not None:
            cursor.execute("""
                SELECT f.faculty_id, f.full_name
                FROM faculty f
                JOIN users u ON u.user_id = f.user_id
                WHERE f.faculty_id = %s AND f.department_id = %s
                  AND u.is_active = TRUE AND u.role = 'faculty'
                FOR UPDATE
            """, (faculty_id, subject["department_id"]))
            selected_faculty = cursor.fetchone()
            if selected_faculty is None:
                raise ValueError("Select an active faculty member from the subject's department.")

        if previous_faculty_id is not None and request.form.get("confirm_reallocation") != "yes":
            raise ValueError("Confirm reassignment or removal of the existing faculty member.")

        # Do not strand unfinished classes under a different instructor.
        # Completed classes, marks and feedback remain exactly as recorded.
        cursor.execute("""
            SELECT session_id FROM class_sessions
            WHERE term_id = %s AND subject_id = %s AND is_finalized = FALSE
            LIMIT 1 FOR UPDATE
        """, (term_id, subject_id))
        if cursor.fetchone():
            raise ValueError("Finalize outstanding attendance sessions before changing this allocation.")

        if allocation is None:
            cursor.execute("""
                INSERT INTO faculty_subject_allocations
                    (term_id, subject_id, faculty_id, assigned_by)
                VALUES (%s, %s, %s, %s)
            """, (term_id, subject_id, faculty_id, session["user_id"]))
        else:
            cursor.execute("""
                UPDATE faculty_subject_allocations
                SET faculty_id = %s, assigned_by = %s
                WHERE term_id = %s AND subject_id = %s
            """, (faculty_id, session["user_id"], term_id, subject_id))

        connection.commit()

        if faculty_id is None:
            flash(f"{subject['subject_name']} is now unassigned for this term.", "success")
        else:
            flash(
                f"{subject['subject_name']} assigned to {selected_faculty['full_name']} successfully.",
                "success"
            )

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
    except IntegrityError:
        connection.rollback()
        flash("The subject allocation conflicts with another change. Reload and try again.", "error")
    except Exception:
        connection.rollback()
        app.logger.exception("Subject allocation failed")
        flash("Subject allocation failed. No changes were committed.", "error")
    finally:
        cursor.close()
        connection.close()

    return redirect(return_url)


@app.route("/admin/academics/advance", methods=["POST"])
@admin_required
def advance_academic_term():
    # An administrator must review every current student and explicitly
    # select the students eligible for promotion/completion. ML scores are
    # not used as an eligibility rule.
    expected_term_id = request.form.get("term_id", type=int)
    if (
        expected_term_id is None
        or request.form.get("review_confirmed") != "yes"
        or request.form.get("confirmation", "").strip() != "ADVANCE"
    ):
        flash("Review eligibility and type ADVANCE to confirm the term transition.", "error")
        return redirect(url_for("manage_academics"))

    try:
        reviewed_ids = {int(value) for value in request.form.getlist("reviewed_student_ids")}
        eligible_ids = {int(value) for value in request.form.getlist("eligible_student_ids")}
    except (TypeError, ValueError):
        flash("The selected student list is invalid. Please reload the page.", "error")
        return redirect(url_for("manage_academics"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.autocommit = False

        current_term = get_institute_current_term(cursor, lock=True)
        if current_term is None or current_term["term_id"] != expected_term_id:
            raise ValueError("The current term has changed. Reload the academic management page.")

        next_year, next_kind = next_academic_cycle(current_term)
        candidates = get_promotion_candidates(cursor, current_term, lock=True)
        candidate_ids = {row["student_id"] for row in candidates}

        # Reject stale lists or forged student IDs; never promote arbitrary IDs.
        if reviewed_ids != candidate_ids or not eligible_ids.issubset(candidate_ids):
            raise ValueError("The student list has changed. Reload and review all eligible students.")

        if candidates and not eligible_ids:
            raise ValueError("Select at least one eligible student before advancing the term.")

        cursor.execute("""
            SELECT COUNT(*) AS unfinished
            FROM class_sessions
            WHERE term_id = %s AND is_finalized = FALSE
        """, (current_term["term_id"],))
        if cursor.fetchone()["unfinished"]:
            raise ValueError("Finalize outstanding attendance sessions before closing this term.")

        # Create a new clean run; do not reactivate an older demo term containing
        # other students' historical attendance, marks, or feedback.
        cursor.execute("""
            SELECT COALESCE(MAX(term_run), 0) + 1 AS next_run
            FROM academic_terms
            WHERE academic_year = %s AND term_kind = %s AND is_demo = %s
        """, (next_year, next_kind, current_term["is_demo"]))
        next_run = cursor.fetchone()["next_run"]

        promoted = completed = held = 0

        for student in candidates:
            student_id = student["student_id"]
            semester = student["semester"]

            if student_id not in eligible_ids:
                cursor.execute("""
                    UPDATE students SET academic_status = 'On Hold'
                    WHERE student_id = %s
                """, (student_id,))
                held += 1
            elif semester == 6:
                cursor.execute("""
                    UPDATE students SET academic_status = 'Completed'
                    WHERE student_id = %s
                """, (student_id,))
                completed += 1
            else:
                next_semester = semester + 1
                cursor.execute("""
                    UPDATE students SET semester = %s
                    WHERE student_id = %s
                """, (next_semester, student_id))
                cursor.execute("""
                    UPDATE verified_members SET semester = %s
                    WHERE user_id = %s AND role = 'student'
                """, (next_semester, student["user_id"]))
                promoted += 1

        cursor.execute("""
            UPDATE academic_terms SET is_current = FALSE
            WHERE term_id = %s AND is_current = TRUE
        """, (current_term["term_id"],))
        if cursor.rowcount != 1:
            raise ValueError("Unable to close the current term. Please reload the page.")

        cursor.execute("""
            INSERT INTO academic_terms
                (academic_year, term_kind, is_demo, is_current, term_run)
            VALUES (%s, %s, %s, TRUE, %s)
        """, (next_year, next_kind, current_term["is_demo"], next_run))
        next_term_id = cursor.lastrowid

        # Also enroll legitimately registered students awaiting their semester
        # cycle. The archived synthetic even-semester cohort stays historical.
        cursor.execute("""
            SELECT student_id FROM students
            WHERE academic_status = 'Active' AND MOD(semester, 2) = %s
            ORDER BY student_id
            FOR UPDATE
        """, (1 if next_kind == "Odd" else 0,))
        incoming_students = cursor.fetchall()
        for student in incoming_students:
            enroll_current_compulsory_subjects(cursor, student["student_id"])

        # No marks/attendance/feedback are copied or invented for the new term.
        cursor.execute("""
            SELECT COUNT(*) AS enrolled_subjects
            FROM student_subjects WHERE term_id = %s
        """, (next_term_id,))
        enrolled_subjects = int(cursor.fetchone()["enrolled_subjects"])

        connection.commit()
        flash(
            f"{next_year} {next_kind} Semester started. "
            f"{promoted} promoted, {completed} completed, {held} on hold. "
            f"{enrolled_subjects} compulsory subject enrollments created.",
            "success"
        )

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
    except Exception:
        connection.rollback()
        app.logger.exception("Academic term transition failed")
        flash("The term transition failed. No changes were committed.", "error")
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("manage_academics"))


@app.route("/admin/academics/resume/<int:student_id>", methods=["POST"])
@admin_required
def resume_academic_student(student_id):
    if request.form.get("confirmed") != "yes":
        flash("Confirm the student's eligibility before resuming enrollment.", "error")
        return redirect(url_for("manage_academics"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.autocommit = False
        current_term = get_institute_current_term(cursor, lock=True)
        cursor.execute("""
            SELECT semester, academic_status FROM students
            WHERE student_id = %s FOR UPDATE
        """, (student_id,))
        student = cursor.fetchone()

        if student is None or student["academic_status"] != "On Hold":
            raise ValueError("Only students on hold can resume through this action.")

        if (
            current_term is None
            or current_term["term_kind"] != ("Odd" if student["semester"] % 2 else "Even")
        ):
            raise ValueError("The student's semester does not match the current academic cycle.")

        cursor.execute("""
            UPDATE students SET academic_status = 'Active'
            WHERE student_id = %s
        """, (student_id,))
        enroll_current_compulsory_subjects(cursor, student_id)
        connection.commit()
        flash("Student enrollment resumed in the current semester.", "success")

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
    except Exception:
        connection.rollback()
        app.logger.exception("Resuming student enrollment failed")
        flash("Unable to resume student enrollment. No changes were committed.", "error")
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("manage_academics"))


# ==============================================
# ADMIN USER MANAGEMENT
# ==============================================

@app.route("/admin/users")
@admin_required
def manage_users():

    search = request.args.get("search", "").strip()

    role_filter = request.args.get("role", "all")


    if role_filter not in ["all", "faculty", "student"]:

        role_filter = "all"


    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        query = """
            SELECT

                u.user_id,
                u.username,
                u.role,
                u.email,
                u.email_verified,
                u.demo_email,
                u.is_active,

                v.full_name,
                v.institution_id,

                d.department_code

            FROM users u

            LEFT JOIN verified_members v
                ON u.user_id = v.user_id

            LEFT JOIN departments d
                ON v.department_id = d.department_id

            WHERE u.role IN ('faculty', 'student')
        """

        parameters = []


        # Filter users according to role

        if role_filter != "all":

            query += " AND u.role = %s"

            parameters.append(role_filter)


        # Search by name, username or institutional ID

        if search:

            query += """
                AND (
                    v.full_name LIKE %s
                    OR u.username LIKE %s
                    OR v.institution_id LIKE %s
                )
            """

            keyword = f"%{search}%"

            parameters.extend([
                keyword,
                keyword,
                keyword
            ])


        query += " ORDER BY u.user_id"

        cursor.execute(query, tuple(parameters))

        accounts = cursor.fetchall()

    finally:

        cursor.close()

        connection.close()


    return render_template(

        "admin/users.html",

        username=session["username"],

        role="admin",

        accounts=accounts,

        search=search,

        role_filter=role_filter

    )


# ==============================================
# ADD STUDENT OR FACULTY ACCOUNT
# ==============================================

def allocate_student_roll_number(cursor, department_id):
    """Reserve a permanent roll number inside the caller's transaction."""
    # Lock in a consistent order: department first, then its counter.
    cursor.execute(
        "SELECT department_code FROM departments WHERE department_id = %s FOR UPDATE",
        (department_id,)
    )
    department = cursor.fetchone()
    if department is None:
        raise ValueError("The selected department does not exist.")

    code = department["department_code"]
    if not re.fullmatch(r"[A-Z0-9]{1,10}", code):
        raise ValueError("The department code is not valid for student roll numbers.")

    cursor.execute(
        "SELECT last_number FROM department_roll_sequences "
        "WHERE department_id = %s FOR UPDATE",
        (department_id,)
    )
    sequence = cursor.fetchone()
    if sequence is None:
        raise ValueError(
            "Student roll numbering is not initialized for this department. "
            "Contact the administrator."
        )

    last_number = int(sequence["last_number"])
    if last_number < 0 or last_number >= 4294967295:
        raise ValueError("No more roll numbers are available for this department.")

    next_number = last_number + 1
    cursor.execute(
        "UPDATE department_roll_sequences SET last_number = %s "
        "WHERE department_id = %s AND last_number = %s",
        (next_number, department_id, last_number)
    )
    if cursor.rowcount != 1:
        raise ValueError("The student roll number could not be reserved. Please retry.")

    # Minimum three digits; do not truncate when the sequence reaches 1000.
    return f"NP-{code}-{next_number:03d}"


def allocate_faculty_employee_id(cursor, department_id):
    """Reserve a faculty employee ID inside the caller's transaction."""
    # Match the student allocator's lock order: department, then counter.
    cursor.execute(
        "SELECT department_code FROM departments WHERE department_id = %s FOR UPDATE",
        (department_id,)
    )
    department = cursor.fetchone()
    if department is None:
        raise ValueError("The selected department does not exist.")

    code = department["department_code"]
    if not re.fullmatch(r"[A-Z0-9]{1,10}", code):
        raise ValueError("The department code is not valid for faculty employee IDs.")

    cursor.execute(
        "SELECT last_number FROM department_faculty_sequences "
        "WHERE department_id = %s FOR UPDATE",
        (department_id,)
    )
    sequence = cursor.fetchone()
    if sequence is None:
        raise ValueError(
            "Faculty employee ID numbering is not initialized for this department. "
            "Contact the administrator."
        )

    last_number = int(sequence["last_number"])
    if last_number < 0 or last_number >= 4294967295:
        raise ValueError("No more faculty employee IDs are available for this department.")

    next_number = last_number + 1
    employee_id = f"NP-FAC-{code}-{next_number:03d}"

    # Do not issue an ID that is already active or reserved, even if a
    # counter has been incorrectly changed outside the application.
    cursor.execute(
        "SELECT faculty_id FROM faculty WHERE employee_id = %s FOR UPDATE",
        (employee_id,)
    )
    if cursor.fetchone():
        raise ValueError("Faculty employee ID counter conflicts with an existing profile. Contact the administrator.")

    cursor.execute(
        "SELECT member_id FROM verified_members "
        "WHERE role = 'faculty' AND institution_id = %s FOR UPDATE",
        (employee_id,)
    )
    if cursor.fetchone():
        raise ValueError("Faculty employee ID counter conflicts with a reserved membership. Contact the administrator.")

    cursor.execute(
        "UPDATE department_faculty_sequences SET last_number = %s "
        "WHERE department_id = %s AND last_number = %s",
        (next_number, department_id, last_number)
    )
    if cursor.rowcount != 1:
        raise ValueError("The faculty employee ID could not be reserved. Please retry.")

    # Minimum three digits; larger sequence numbers are never truncated.
    return employee_id


@app.route("/admin/users/add/<role>", methods=["GET", "POST"])
@admin_required
def add_user(role):

    if role not in ["student", "faculty"]:

        abort(404)


    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    departments = []

    try:

        # Retrieve departments for the dropdown

        cursor.execute(
            """
            SELECT department_id, department_name
            FROM departments
            ORDER BY department_name
            """
        )

        departments = cursor.fetchall()


        if request.method == "POST":

            full_name = request.form.get(
                "full_name", ""
            ).strip()

            new_username = request.form.get(
                "username", ""
            ).strip().lower()

            email = request.form.get(
                "email", ""
            ).strip().lower() or None

            department_id = request.form.get(
                "department_id", type=int
            )

            password = request.form.get("password", "")

            confirm_password = request.form.get(
                "confirm_password", ""
            )

            semester = None

            designation = None


            # Validate selected department

            valid_department_ids = {

                department["department_id"]

                for department in departments

            }


            # Validate form inputs

            error = None

            if not full_name or len(full_name) > 100:

                error = "Enter a valid full name."

            elif not re.fullmatch(
                r"[a-z0-9][a-z0-9._-]{2,99}",
                new_username
            ):

                error = "Enter a valid username."

            elif department_id not in valid_department_ids:

                error = "Select a valid department."

            elif email and (
                len(email) > 254
                or not re.fullmatch(
                    r"[^@\s]+@[^@\s]+\.[^@\s]+",
                    email
                )
            ):

                error = "Enter a valid email address."

            elif not 12 <= len(password) <= 128:

                error = "Password must contain 12 to 128 characters."

            elif password != confirm_password:

                error = "Passwords do not match."


            # Validate role-specific information

            if role == "student":

                semester = request.form.get(
                    "semester", type=int
                )

                if semester not in range(1, 7):

                    error = error or "Select a valid semester."

            else:

                designation = request.form.get(
                    "designation", ""
                ).strip()

                if not designation or len(designation) > 100:

                    error = error or "Enter a valid designation."


            # Confirm institutional membership

            if request.form.get(
                "membership_confirmed"
            ) != "yes":

                error = error or "Confirm institutional membership."


            if error:

                flash(error, "error")

            else:

                # Ensure all inserts belong to one transaction

                connection.autocommit = False

                # Both student roll numbers and faculty employee IDs
                # are allocated by the server inside this transaction.
                if role == "student":
                    institution_id = allocate_student_roll_number(cursor, department_id)
                else:
                    institution_id = allocate_faculty_employee_id(cursor, department_id)

                # Generate secure password hash

                password_hash = generate_password_hash(password)


                # Insert login account into users table

                cursor.execute(
                    """
                    INSERT INTO users (
                        username,
                        password_hash,
                        role,
                        email,
                        email_verified,
                        is_active
                    )

                    VALUES (
                        %s, %s, %s, %s,
                        FALSE, TRUE
                    )
                    """,
                    (
                        new_username,
                        password_hash,
                        role,
                        email
                    )
                )

                new_user_id = cursor.lastrowid


                # Create Student Profile

                if role == "student":

                    cursor.execute(
                        """
                        INSERT INTO students (

                            user_id,

                            roll_number,

                            full_name,

                            department_id,

                            semester

                        )

                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            new_user_id,
                            institution_id,
                            full_name,
                            department_id,
                            semester
                        )
                    )

                    enroll_current_compulsory_subjects(cursor, cursor.lastrowid)


                # Create Faculty Profile

                else:

                    cursor.execute(
                        """
                        INSERT INTO faculty (

                            user_id,

                            employee_id,

                            full_name,

                            department_id,

                            designation

                        )

                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            new_user_id,
                            institution_id,
                            full_name,
                            department_id,
                            designation
                        )
                    )


                # Add the user to the verified members register

                cursor.execute(
                    """
                    INSERT INTO verified_members (

                        role,

                        institution_id,

                        full_name,

                        department_id,

                        semester,

                        designation,

                        email,

                        user_id

                    )

                    VALUES (
                        %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    """,
                    (
                        role,
                        institution_id,
                        full_name,
                        department_id,
                        semester,
                        designation,
                        email,
                        new_user_id
                    )
                )


                # Save all database changes

                connection.commit()

                flash(
                    (
                        f"Student account created successfully. Roll No: {institution_id}"
                        if role == "student"
                        else f"Faculty account created successfully. Employee ID: {institution_id}"
                    ),
                    "success"
                )

                return redirect(
                    url_for("manage_users")
                )


    except ValueError as error:

        connection.rollback()
        flash(str(error), "error")


    except IntegrityError:

        connection.rollback()

        flash(
            "Unable to create account. Check for duplicate "
            "username, email or institutional ID.",
            "error"
        )


    except Exception:

        connection.rollback()

        app.logger.exception("Account creation failed")

        flash(
            "Account creation failed. Please try again.",
            "error"
        )


    finally:

        cursor.close()

        connection.close()


    return render_template(

        "admin/add_user.html",

        username=session["username"],

        role="admin",

        account_role=role,

        departments=departments

    )

# ==============================================
# EDIT STUDENT OR FACULTY ACCOUNT
# ==============================================

@app.route("/admin/users/edit/<int:user_id>", methods=["GET", "POST"])
@admin_required
def edit_user(user_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    account = None

    try:

        if request.method == "POST":
            connection.autocommit = False

        query = """
            SELECT u.user_id, u.username, u.role, u.email, u.is_active,
                   v.member_id, v.institution_id, d.department_name,
                   COALESCE(s.full_name, f.full_name) AS full_name,
                   s.semester, f.designation

            FROM users u

            JOIN verified_members v
                ON v.user_id = u.user_id AND v.role = u.role

            JOIN departments d
                ON d.department_id = v.department_id

            LEFT JOIN students s
                ON u.role = 'student' AND s.user_id = u.user_id

            LEFT JOIN faculty f
                ON u.role = 'faculty' AND f.user_id = u.user_id

            WHERE u.user_id = %s

              AND (
                  (u.role = 'student' AND s.student_id IS NOT NULL)
                  OR
                  (u.role = 'faculty' AND f.faculty_id IS NOT NULL)
              )
        """

        if request.method == "POST":
            query += " FOR UPDATE"

        cursor.execute(query, (user_id,))
        account = cursor.fetchone()

        if account is None:

            connection.rollback()

            flash("User not found or cannot be edited.", "error")

            return redirect(url_for("manage_users"))


        if request.method == "POST":

            full_name = request.form.get(
                "full_name", ""
            ).strip()

            new_username = request.form.get(
                "username", ""
            ).strip().lower()

            status = request.form.get(
                "is_active", ""
            )

            designation = request.form.get(
                "designation", ""
            ).strip()


            # Input validation

            if not full_name or len(full_name) > 100:

                raise ValueError("Enter a valid full name.")

            if not re.fullmatch(
                r"[a-z0-9][a-z0-9._-]{2,99}",
                new_username
            ):

                raise ValueError(
                    "Enter a valid username (3–100 characters)."
                )

            if status not in ("0", "1"):

                raise ValueError("Select a valid account status.")

            if account["role"] == "faculty" and (
                not designation or len(designation) > 100
            ):

                raise ValueError("Enter a valid designation.")


            is_active = int(status)


            # Prevent duplicate usernames

            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE username = %s
                  AND user_id <> %s
                """,
                (new_username, user_id)
            )

            if cursor.fetchone():

                raise ValueError("This username is already in use.")


            # Invalidate sessions if username or account status changes

            invalidate_sessions = int(
                new_username != account["username"]
                or is_active != int(account["is_active"])
            )


            # Update login account

            cursor.execute(
                """
                UPDATE users

                SET username = %s,
                    is_active = %s,
                    session_version = session_version + %s

                WHERE user_id = %s
                """,
                (
                    new_username,
                    is_active,
                    invalidate_sessions,
                    user_id
                )
            )


            # Update student information

            if account["role"] == "student":

                cursor.execute(
                    """
                    UPDATE students
                    SET full_name = %s
                    WHERE user_id = %s
                    """,
                    (full_name, user_id)
                )

                cursor.execute(
                    """
                    UPDATE verified_members
                    SET full_name = %s
                    WHERE member_id = %s
                    """,
                    (full_name, account["member_id"])
                )


            # Update faculty information

            else:

                cursor.execute(
                    """
                    UPDATE faculty

                    SET full_name = %s,
                        designation = %s

                    WHERE user_id = %s
                    """,
                    (full_name, designation, user_id)
                )

                cursor.execute(
                    """
                    UPDATE verified_members

                    SET full_name = %s,
                        designation = %s

                    WHERE member_id = %s
                    """,
                    (
                        full_name,
                        designation,
                        account["member_id"]
                    )
                )


            connection.commit()

            flash(
                "User information updated successfully.",
                "success"
            )

            return redirect(url_for("manage_users"))


    except ValueError as error:

        connection.rollback()

        flash(str(error), "error")

        return redirect(url_for("edit_user", user_id=user_id))


    except IntegrityError:

        connection.rollback()

        flash(
            "Unable to update user. Check for a duplicate username.",
            "error"
        )

        return redirect(url_for("edit_user", user_id=user_id))


    except Exception:

        connection.rollback()

        app.logger.exception("User update failed.")

        flash(
            "Unable to update user. Please try again.",
            "error"
        )

        return redirect(url_for("manage_users"))


    finally:

        cursor.close()
        connection.close()


    return render_template(
        "admin/edit_user.html",

        username=session["username"],
        role="admin",
        account=account
    )

@app.route("/admin/users/delete/<int:user_id>", methods=["POST"])
@admin_required
def delete_user(user_id):

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    try:

        connection.autocommit = False

        # Find the account and prevent admin deletion

        cursor.execute(
            """
            SELECT user_id, role
            FROM users
            WHERE user_id = %s
            AND role IN ('student', 'faculty')
            FOR UPDATE
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if user is None:

            connection.rollback()

            flash("User not found or cannot be deleted.", "error")

            return redirect(url_for("manage_users"))


        # Delete email OTP records

        cursor.execute(
            """
            DELETE FROM email_otps
            WHERE user_id = %s
            OR request_id IN (

                SELECT r.request_id

                FROM registration_requests r

                JOIN verified_members v
                    ON r.member_id = v.member_id

                WHERE v.user_id = %s

            )
            """,
            (user_id, user_id)
        )


        # Remove references to the user as an approver

        cursor.execute(
            """
            UPDATE registration_requests
            SET approved_by = NULL
            WHERE approved_by = %s
            """,
            (user_id,)
        )


        # Delete registration requests

        cursor.execute(
            """
            DELETE FROM registration_requests
            WHERE member_id IN (

                SELECT member_id
                FROM verified_members
                WHERE user_id = %s

            )
            """,
            (user_id,)
        )


        # Delete verified membership

        cursor.execute(
            """
            DELETE FROM verified_members
            WHERE user_id = %s
            """,
            (user_id,)
        )


        # Delete student-related records

        if user["role"] == "student":

            cursor.execute(
                """
                SELECT student_id
                FROM students
                WHERE user_id = %s
                """,
                (user_id,)
            )

            student = cursor.fetchone()

            if student:

                student_id = student["student_id"]

                for table in ["attendance", "marks", "feedback"]:

                    cursor.execute(
                        f"""
                        DELETE FROM {table}
                        WHERE student_id = %s
                        """,
                        (student_id,)
                    )

                cursor.execute(
                    """
                    DELETE FROM students
                    WHERE student_id = %s
                    """,
                    (student_id,)
                )


        # Delete faculty-related records

        elif user["role"] == "faculty":

            cursor.execute(
                """
                SELECT faculty_id
                FROM faculty
                WHERE user_id = %s
                """,
                (user_id,)
            )

            faculty = cursor.fetchone()

            if faculty:

                faculty_id = faculty["faculty_id"]

                # Unassign subjects instead of deleting them

                cursor.execute(
                    """
                    UPDATE subjects
                    SET faculty_id = NULL
                    WHERE faculty_id = %s
                    """,
                    (faculty_id,)
                )

                cursor.execute(
                    """
                    DELETE FROM faculty
                    WHERE faculty_id = %s
                    """,
                    (faculty_id,)
                )


        # Finally delete the login account

        cursor.execute(
            """
            DELETE FROM users
            WHERE user_id = %s
            AND role IN ('student', 'faculty')
            """,
            (user_id,)
        )

        connection.commit()

        flash(
            "User and associated personal records deleted successfully.",
            "success"
        )

    except Exception:

        connection.rollback()

        app.logger.exception("User deletion failed.")

        flash(
            "Unable to delete the user. No changes were saved.",
            "error"
        )

    finally:

        cursor.close()
        connection.close()

    return redirect(url_for("manage_users"))


# ==============================================
# ONLINE ADMISSION APPLICATION
# ==============================================

# ==============================================
# INLINE ADMISSION EMAIL VERIFICATION
# ==============================================

def valid_admission_email(email):
    return len(email) <= 254 and bool(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    )


def admission_form_otp_digest(email, challenge, otp):
    secret_key = bytes.fromhex(os.environ["OTP_SECRET"])
    message = f"admission-form:{email}:{challenge}:{otp}".encode()
    return hmac.new(secret_key, message, hashlib.sha256).hexdigest()


@app.route("/admission/email-verification", methods=["POST"])
def admission_email_verification():
    """Called by JavaScript without navigating away from the admission form."""
    email = request.form.get("email", "").strip().lower()
    action = request.form.get("action", "")

    if action not in ("send", "verify") or not valid_admission_email(email):
        return jsonify(ok=False, message="Enter a valid email and action."), 400

    if action == "send":
        last_sent = session.get("admission_form_last_sent", 0)
        if time.time() - last_sent < 60:
            return jsonify(ok=False, message="Wait 60 seconds before requesting another OTP."), 429

    challenge = session.get("admission_form_challenge", "")
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    generated_otp = None

    try:
        connection.autocommit = False

        # One verification record per email; row locking also protects
        # the resend cooldown and attempt counter against concurrent requests.
        if action == "send":
            cursor.execute(
                """
                INSERT INTO admission_email_verifications (email)
                VALUES (%s)
                ON DUPLICATE KEY UPDATE email = email
                """,
                (email,)
            )

        cursor.execute(
            """
            SELECT challenge, otp_digest, attempts,
                   (expires_at > UTC_TIMESTAMP()) AS otp_valid,
                   (sent_at > UTC_TIMESTAMP() - INTERVAL 60 SECOND)
                       AS recently_sent
            FROM admission_email_verifications
            WHERE email = %s
            FOR UPDATE
            """,
            (email,)
        )
        verification = cursor.fetchone()

        if action == "send":
            if verification["recently_sent"]:
                connection.rollback()
                return jsonify(ok=False, message="Wait 60 seconds before requesting another OTP."), 429

            challenge = secrets.token_hex(32)
            generated_otp = f"{secrets.randbelow(1000000):06d}"
            cursor.execute(
                """
                UPDATE admission_email_verifications
                SET challenge = %s, otp_digest = %s,
                    expires_at = UTC_TIMESTAMP() + INTERVAL 10 MINUTE,
                    sent_at = UTC_TIMESTAMP(), attempts = 0,
                    verified_at = NULL, consumed_at = NULL
                WHERE email = %s
                """,
                (
                    challenge,
                    admission_form_otp_digest(email, challenge, generated_otp),
                    email
                )
            )
            connection.commit()
            session["admission_form_challenge"] = challenge
            session["admission_form_last_sent"] = int(time.time())

        else:
            if (
                not verification
                or not challenge
                or verification["challenge"] != challenge
                or not verification["otp_digest"]
                or not verification["otp_valid"]
                or verification["attempts"] >= 5
            ):
                connection.rollback()
                return jsonify(ok=False, message="Invalid or expired OTP. Request a new code."), 400

            otp = request.form.get("otp", "").strip()
            if not re.fullmatch(r"[0-9]{6}", otp) or not hmac.compare_digest(
                verification["otp_digest"],
                admission_form_otp_digest(email, challenge, otp)
            ):
                cursor.execute(
                    """
                    UPDATE admission_email_verifications
                    SET attempts = attempts + 1
                    WHERE email = %s
                    """,
                    (email,)
                )
                connection.commit()
                return jsonify(ok=False, message="Incorrect OTP. Try again or request a new code."), 400

            cursor.execute(
                """
                UPDATE admission_email_verifications
                SET verified_at = UTC_TIMESTAMP(), otp_digest = NULL,
                    expires_at = NULL
                WHERE email = %s
                """,
                (email,)
            )
            connection.commit()

    except Exception:
        connection.rollback()
        app.logger.exception("Admission form verification failed.")
        return jsonify(ok=False, message="Verification unavailable. Please try again."), 500

    finally:
        cursor.close()
        connection.close()

    if action == "send":
        try:
            send_email(
                email,
                "Smart Polytechnic - Admission Email Verification",
                f"Your admission verification OTP is: {generated_otp}\n\n"
                "Valid for 10 minutes. Do not share this code.\n"
                "Smart Polytechnic - Academic Project Demonstration"
            )
        except Exception:
            app.logger.exception("Admission form OTP email failed.")
            return jsonify(ok=False, message="Email delivery failed. Retry after 60 seconds."), 503

        return jsonify(ok=True, message="Verification OTP sent. It expires in 10 minutes.")

    return jsonify(ok=True, message="Email verified. Complete your application within 30 minutes.")


# ==============================================
# ONLINE ADMISSION FORM AND DEMO PAYMENT
# ==============================================

@app.route("/admission", methods=["GET", "POST"])
def apply_admission():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    acknowledgement = None

    try:
        cursor.execute(
            """
            SELECT department_id, department_name, annual_demo_fee
            FROM departments
            ORDER BY department_name
            """
        )
        departments = cursor.fetchall()

        if request.method == "POST":
            try:
                def field(name, max_length, label, required=False):
                    value = request.form.get(name, "").strip()
                    if (required and not value) or len(value) > max_length:
                        raise ValueError(f"Enter a valid {label}.")
                    return value or None

                def choice(name, options, label):
                    value = request.form.get(name, "")
                    if value not in options:
                        raise ValueError(f"Select a valid {label}.")
                    return value

                def year(name, label, required=False):
                    value = field(name, 4, label, required)
                    if value is None:
                        return None
                    if not re.fullmatch(r"[0-9]{4}", value) or not 1900 <= int(value) <= date.today().year:
                        raise ValueError(f"Enter a valid {label}.")
                    return int(value)

                def percentage(name, label, required=False):
                    raw = field(name, 12, label, required)
                    if raw is None:
                        return None
                    try:
                        value = Decimal(raw)
                    except InvalidOperation:
                        raise ValueError(f"Enter a valid {label}.")
                    if (
                        not value.is_finite() or not 0 <= value <= 100
                        or value.as_tuple().exponent < -2
                    ):
                        raise ValueError(f"{label} must be between 0 and 100 with up to two decimals.")
                    return value

                def address_fields(prefix):
                    pin = field(f"{prefix}_pin_code", 6, f"{prefix} PIN code", True)
                    if not re.fullmatch(r"[0-9]{6}", pin):
                        raise ValueError(f"Enter a six-digit {prefix} PIN code.")
                    return {
                        f"{prefix}_address": field(f"{prefix}_address", 500, f"{prefix} address", True),
                        f"{prefix}_state": field(f"{prefix}_state", 100, f"{prefix} state", True),
                        f"{prefix}_district": field(f"{prefix}_district", 100, f"{prefix} district", True),
                        f"{prefix}_pin_code": pin
                    }

                details = {
                    "full_name": field("full_name", 100, "full name", True),
                    "date_of_birth": None,
                    "gender": choice("gender", ("male", "female", "other", "prefer_not_to_disclose"), "gender"),
                    "father_name": field("father_name", 100, "father's name", True),
                    "mother_name": field("mother_name", 100, "mother's name", True),
                    "guardian_name": field("guardian_name", 100, "guardian's name"),
                    "nationality": field("nationality", 100, "nationality", True),
                    "email": field("email", 254, "email address", True).lower(),
                    "alternate_email": field("alternate_email", 254, "alternate email address"),
                    "phone": field("phone", 16, "mobile number", True),
                    "alternate_phone": field("alternate_phone", 16, "alternate mobile number"),
                    "department_id": request.form.get("department_id", type=int),
                    "previous_institute": field("previous_institute", 150, "previous institute", True),
                    "class_10_board": field("class_10_board", 100, "Class 10 board", True),
                    "class_10_passing_year": year("class_10_passing_year", "Class 10 passing year", True),
                    "class_10_roll_number": field("class_10_roll_number", 50, "Class 10 roll number", True),
                    "class_10_percentage": percentage("class_10_percentage", "Class 10 percentage", True),
                    "class_12_board": field("class_12_board", 100, "Class 12 board"),
                    "class_12_passing_year": year("class_12_passing_year", "Class 12 passing year"),
                    "class_12_percentage": percentage("class_12_percentage", "Class 12 percentage"),
                    "additional_qualification": field("additional_qualification", 300, "additional qualification"),
                    "category": choice("category", (
                        "general", "obc", "mobc", "sc", "st_p", "st_h", "ews", "prefer_not_to_disclose"
                    ), "category"),
                    "pwd_status": choice("pwd_status", ("yes", "no", "prefer_not_to_disclose"), "PwD status"),
                    "disability_type": None,
                    "assistance_required": None
                }

                dob = field("date_of_birth", 10, "date of birth", True)
                try:
                    details["date_of_birth"] = date.fromisoformat(dob)
                except ValueError:
                    raise ValueError("Enter a valid date of birth.")
                if not date(1900, 1, 1) <= details["date_of_birth"] < date.today():
                    raise ValueError("Enter a valid date of birth.")

                if not valid_admission_email(details["email"]):
                    raise ValueError("Enter a valid email address.")

                if details["alternate_email"]:
                    details["alternate_email"] = details["alternate_email"].lower()
                    if not valid_admission_email(details["alternate_email"]):
                        raise ValueError("Enter a valid alternate email address.")
                    if details["alternate_email"] == details["email"]:
                        raise ValueError("Alternate email must be different from primary email.")

                for phone in (details["phone"], details["alternate_phone"]):
                    if phone and not re.fullmatch(r"\+?[0-9]{7,15}", phone):
                        raise ValueError("Enter a valid mobile number.")
                if details["alternate_phone"] == details["phone"]:
                    raise ValueError("Alternate mobile number must be different.")

                details.update(address_fields("permanent"))
                details["same_address"] = int(request.form.get("same_address") == "yes")
                if details["same_address"]:
                    for key in ("address", "state", "district", "pin_code"):
                        details[f"present_{key}"] = details[f"permanent_{key}"]
                else:
                    details.update(address_fields("present"))

                has_class_12 = any(details[k] is not None for k in (
                    "class_12_board", "class_12_passing_year", "class_12_percentage"
                ))
                if has_class_12 and any(details[k] is None for k in (
                    "class_12_board", "class_12_passing_year", "class_12_percentage"
                )):
                    raise ValueError("Complete all Class 12 details if applicable.")
                if has_class_12 and details["class_12_passing_year"] < details["class_10_passing_year"]:
                    raise ValueError("Class 12 passing year cannot precede Class 10.")

                if details["pwd_status"] == "yes":
                    details["disability_type"] = field("disability_type", 100, "disability type", True)
                    details["assistance_required"] = field("assistance_required", 500, "special assistance")
                category_certificate_required = details["category"] not in ("general", "prefer_not_to_disclose")

                department = next(
                    (d for d in departments if d["department_id"] == details["department_id"]),
                    None
                )
                if department is None:
                    raise ValueError("Select a valid diploma programme.")

                if request.form.get("declaration") != "yes":
                    raise ValueError("Accept the academic demonstration declaration.")
                if request.form.get("payment_confirmed") != "yes":
                    raise ValueError("Confirm the simulated admission fee payment.")

                # Validate every document; data is never served inline.
                documents = []
                document_fields = [
                    ("photograph", "photograph", "Photograph", True, "image"),
                    ("signature", "signature", "Signature", True, "image"),
                    ("government_id_document", "government_id", "Sample government ID", True, "pdf"),
                    ("class_10_document", "class_10_marksheet", "Class 10 marksheet", True, "pdf"),
                    ("class_10_certificate", "class_10_certificate", "Class 10 passing certificate", True, "pdf"),
                    ("class_12_document", "class_12_marksheet", "Class 12 marksheet", has_class_12, "pdf"),
                    ("class_12_certificate", "class_12_certificate", "Class 12 passing certificate", has_class_12, "pdf"),
                    ("category_certificate", "category_certificate", "Category certificate", category_certificate_required, "pdf"),
                    ("disability_certificate", "disability_certificate", "Sample disability certificate", details["pwd_status"] == "yes", "pdf"),
                    ("additional_qualification_document", "additional_qualification", "Additional qualification certificate", False, "pdf"),
                    ("previous_diploma_document", "previous_diploma", "Previous diploma certificate", False, "pdf")
                ]

                for name, document_type, label, required, format_type in document_fields:
                    document = request.files.get(name)
                    if not document or not document.filename:
                        if required:
                            raise ValueError(f"Upload {label}.")
                        continue
                    if document_type in ("class_12_marksheet", "class_12_certificate") and not has_class_12:
                        raise ValueError("Enter Class 12 details before uploading Class 12 documents.")
                    if document_type == "category_certificate" and not category_certificate_required:
                        continue
                    if document_type == "disability_certificate" and details["pwd_status"] != "yes":
                        continue
                    filename = secure_filename(document.filename)
                    if not filename or len(filename) > 255:
                        raise ValueError(f"Invalid filename for {label}.")
                    file_data = document.read(2 * 1024 * 1024 + 1)
                    if not file_data or len(file_data) > 2 * 1024 * 1024:
                        raise ValueError(f"{label} must be non-empty and no larger than 2 MB.")
                    extension = os.path.splitext(filename)[1].lower()
                    if format_type == "pdf" and extension == ".pdf" and file_data.startswith(b"%PDF-"):
                        mime_type = "application/pdf"
                    elif format_type == "image" and extension in (".jpg", ".jpeg") and file_data.startswith(b"\xff\xd8\xff"):
                        mime_type = "image/jpeg"
                    elif format_type == "image" and extension == ".png" and file_data.startswith(b"\x89PNG\r\n\x1a\n"):
                        mime_type = "image/png"
                    else:
                        raise ValueError(f"Invalid file type for {label}. Use the accepted file format.")
                    documents.append((document_type, filename, mime_type, file_data))

                # Recheck the email verification on the server, not a hidden
                # client-side "verified" flag. It can be consumed only once.
                connection.autocommit = False
                cursor.execute(
                    """
                    SELECT challenge, verified_at, consumed_at,
                           (verified_at > UTC_TIMESTAMP() - INTERVAL 30 MINUTE)
                               AS verification_valid
                    FROM admission_email_verifications
                    WHERE email = %s
                    FOR UPDATE
                    """,
                    (details["email"],)
                )
                verification = cursor.fetchone()
                if (
                    not verification
                    or not session.get("admission_form_challenge")
                    or verification["challenge"] != session.get("admission_form_challenge")
                    or not verification["verification_valid"]
                    or verification["consumed_at"] is not None
                ):
                    raise ValueError("Verify your primary email before submitting.")

                # Refresh and lock the server-controlled fee at submission.
                cursor.execute(
                    "SELECT annual_demo_fee FROM departments WHERE department_id = %s FOR UPDATE",
                    (details["department_id"],)
                )
                priced_department = cursor.fetchone()
                fee = priced_department["annual_demo_fee"] if priced_department else None
                if fee is None or fee <= 0:
                    raise ValueError("Admission fee has not been configured for this programme.")

                cursor.execute("SELECT user_id FROM users WHERE email = %s", (details["email"],))
                if cursor.fetchone():
                    raise ValueError("An account already exists for this email. Use the login portal.")
                cursor.execute("SELECT member_id FROM verified_members WHERE email = %s", (details["email"],))
                if cursor.fetchone():
                    raise ValueError("A verified membership already exists for this email.")
                cursor.execute(
                    """
                    SELECT application_id
                    FROM admission_applications
                    WHERE email = %s AND application_status IN ('pending', 'approved', 'confirmed')
                    LIMIT 1
                    """,
                    (details["email"],)
                )
                if cursor.fetchone():
                    raise ValueError("You already have an application. Use Track Application.")

                application_reference = secrets.token_hex(16)
                payment_reference = f"DEMO-{secrets.token_hex(12).upper()}"
                details.update({
                    "application_reference": application_reference,
                    "email_verified_at": verification["verified_at"],
                    "application_status": "pending",
                    "demo_fee_amount": fee,
                    "payment_status": "paid",
                    "payment_reference": payment_reference
                })

                # Column names are fixed by the backend dictionary above.
                # All applicant-provided values are parameterized.
                columns = ", ".join(details.keys())
                placeholders = ", ".join(["%s"] * len(details))
                cursor.execute(
                    f"INSERT INTO admission_applications ({columns}, paid_at) "
                    f"VALUES ({placeholders}, UTC_TIMESTAMP())",
                    tuple(details.values())
                )
                application_id = cursor.lastrowid

                for document_type, filename, mime_type, file_data in documents:
                    cursor.execute(
                        """
                        INSERT INTO admission_documents
                            (application_id, document_type, file_name, mime_type, file_data)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (application_id, document_type, filename, mime_type, file_data)
                    )

                cursor.execute(
                    "UPDATE admission_email_verifications SET consumed_at = UTC_TIMESTAMP() WHERE email = %s",
                    (details["email"],)
                )
                connection.commit()

                session.pop("admission_form_challenge", None)
                session["admission_reference"] = application_reference
                session["admission_application_id"] = application_id
                session["admission_authenticated_at"] = int(time.time())

                acknowledgement = (
                    details["email"],
                    f"Dear {details['full_name']},\n\n"
                    f"Application reference: {application_reference}\n"
                    f"Programme: {department['department_name']}\n"
                    f"Annual demonstration fee: INR {fee}\n"
                    f"Payment reference: {payment_reference}\n"
                    "Payment status: Paid (simulation).\n"
                    "Application status: Pending administrator review.\n\n"
                    "Use Track Application to check your status.\n"
                    "Academic demonstration only; no real money has been processed."
                )

            except ValueError as error:
                connection.rollback()
                flash(str(error), "error")
            except Exception:
                connection.rollback()
                app.logger.exception("Admission application failed.")
                flash("Unable to submit application. Please try again.", "error")

    finally:
        cursor.close()
        connection.close()

    if acknowledgement:
        recipient, body = acknowledgement
        try:
            send_email(recipient, "Smart Polytechnic - Application Submitted", body)
        except Exception:
            app.logger.exception("Admission acknowledgement email failed.")
            flash("Application saved, but the acknowledgement email could not be sent. Save your reference.", "error")

        flash("Application and simulated payment completed. Awaiting administrator review.", "success")
        return redirect(url_for("admission_status"))

    return render_template("admission.html", departments=departments)


# ==============================================
# ADMIN NOTIFICATION COUNTS
# ==============================================

@app.route("/admin/notification-counts")
@admin_required
def admin_notification_counts():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # Count unfinished admissions and pending account requests.
        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM admission_applications
                 WHERE application_status IN ('pending', 'approved')) AS pending_admissions,
                (SELECT COUNT(*) FROM registration_requests
                 WHERE status = 'pending') AS pending_account_requests
        """)
        counts = cursor.fetchone()

        response = jsonify(
            pending_admissions=int(counts["pending_admissions"]),
            pending_account_requests=int(counts["pending_account_requests"])
        )
        response.headers["Cache-Control"] = "no-store, private"

        return response

    finally:
        cursor.close()
        connection.close()


# ==============================================
# ADMIN ADMISSION MANAGEMENT
# ==============================================

@app.route("/admin/admissions")
@admin_required
def manage_admissions():

    status_filter = request.args.get(
        "status", "all"
    )

    application_id = request.args.get(
        "application_id", type=int
    )

    if status_filter not in [
        "all", "pending", "approved",
        "rejected", "confirmed"
    ]:

        status_filter = "all"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    selected_application = None
    documents = []

    try:

        # Retrieve admission applications

        query = """
            SELECT

                a.application_id,
                a.full_name,
                a.email,
                a.application_status,
                a.payment_status,
                a.email_verified_at,
                a.submitted_at,
                d.department_name

            FROM admission_applications a

            JOIN departments d
                ON a.department_id = d.department_id
        """

        parameters = []

        if status_filter != "all":

            query += " WHERE a.application_status = %s"

            parameters.append(status_filter)

        query += " ORDER BY a.application_id DESC"

        cursor.execute(query, tuple(parameters))

        applications = cursor.fetchall()


        # Retrieve selected applicant details

        if application_id:

            cursor.execute(
                """
                SELECT

                    a.application_id,
                    a.application_reference,
                    a.full_name,
                    a.email,
                    a.phone,
                    a.date_of_birth,
                    a.gender,
                    a.father_name,
                    a.mother_name,
                    a.guardian_name,
                    a.nationality,
                    a.alternate_phone,
                    a.alternate_email,
                    a.permanent_address,
                    a.permanent_state,
                    a.permanent_district,
                    a.permanent_pin_code,
                    a.present_address,
                    a.present_state,
                    a.present_district,
                    a.present_pin_code,
                    a.same_address,
                    a.class_10_board,
                    a.class_10_passing_year,
                    a.class_10_roll_number,
                    a.class_12_board,
                    a.class_12_passing_year,
                    a.additional_qualification,
                    a.category,
                    a.pwd_status,
                    a.disability_type,
                    a.assistance_required,
                    a.payment_reference,
                    a.paid_at,
                    a.previous_institute,
                    a.class_10_percentage,
                    a.class_12_percentage,
                    a.application_status,
                    a.payment_status,
                    a.email_verified_at,
                    a.demo_fee_amount,
                    a.remarks,
                    a.admission_number,
                    d.department_name

                FROM admission_applications a

                JOIN departments d
                    ON a.department_id = d.department_id

                WHERE a.application_id = %s
                """,
                (application_id,)
            )

            selected_application = cursor.fetchone()

            if selected_application is None:

                abort(404)


            # Retrieve document information

            cursor.execute(
                """
                SELECT
                    document_id,
                    document_type,
                    file_name
                FROM admission_documents
                WHERE application_id = %s
                """,
                (application_id,)
            )

            documents = cursor.fetchall()

    finally:

        cursor.close()
        connection.close()

    return render_template(

        "admin/admissions.html",

        username=session["username"],

        role="admin",

        applications=applications,

        status_filter=status_filter,

        selected_application=selected_application,

        documents=documents

    )


# ==============================================
# DOWNLOAD ADMISSION DOCUMENT
# ==============================================

@app.route("/admin/admissions/document/<int:document_id>")
@admin_required
def download_admission_document(document_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                file_name,
                mime_type,
                file_data
            FROM admission_documents
            WHERE document_id = %s
            """,
            (document_id,)
        )

        document = cursor.fetchone()

    finally:

        cursor.close()
        connection.close()

    if document is None:

        abort(404)

    response = send_file(

        BytesIO(document["file_data"]),

        mimetype=document["mime_type"] if document["mime_type"] in (
            "application/pdf", "image/jpeg", "image/png"
        ) else "application/octet-stream",

        as_attachment=True,

        download_name=document["file_name"],

        max_age=0

    )

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    return response


# ==============================================
# ADMISSION APPROVAL / REJECTION
# ==============================================

@app.route(
    "/admin/admissions/review/<int:application_id>",
    methods=["POST"]
)
@admin_required
def review_admission(application_id):

    decision = request.form.get("decision", "")
    remarks = request.form.get("remarks", "").strip()
    if decision not in ["approve", "reject"]:
        abort(400)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    notification = None
    message = None

    try:
        connection.autocommit = False

        cursor.execute(
            """
            SELECT a.application_id, a.full_name, a.email,
                   a.application_reference, a.department_id,
                   a.application_status, a.email_verified_at,
                   a.payment_status, a.demo_fee_amount,
                   a.payment_reference, a.paid_at, a.member_id,
                   d.annual_demo_fee
            FROM admission_applications a
            JOIN departments d ON a.department_id = d.department_id
            WHERE a.application_id = %s
            FOR UPDATE
            """,
            (application_id,)
        )
        application = cursor.fetchone()

        if application is None:
            raise ValueError("Application not found.")
        if application["application_status"] != "pending":
            raise ValueError("This application has already been reviewed.")
        if len(remarks) > 1000:
            raise ValueError("Remarks cannot exceed 1000 characters.")

        if decision == "approve":
            if application["email_verified_at"] is None:
                raise ValueError("Applicant email must be verified first.")
            if request.form.get("documents_verified") != "yes":
                raise ValueError("Confirm document and eligibility review.")

            if application["payment_status"] == "paid":
                # New workflow: payment already submitted. Confirm admission
                # and membership atomically, using the saved payment amount.
                admission_number, member_id = confirm_paid_admission(cursor, application)
                access_code = issue_member_access_code(cursor, member_id)
                notification = (
                    application["email"],
                    "Smart Polytechnic - Admission Confirmed",
                    admission_confirmation_body(application, admission_number, access_code)
                )
                message = "Admission confirmed. Student membership created."

            elif application["payment_status"] == "unpaid":
                # Legacy applications can still pay via the tracking portal.
                fee = application["annual_demo_fee"]
                if fee is None or fee <= 0:
                    raise ValueError("Admission fee is not configured for this department.")
                cursor.execute(
                    """
                    UPDATE admission_applications
                    SET application_status = 'approved', demo_fee_amount = %s
                    WHERE application_id = %s
                    """,
                    (fee, application_id)
                )
                notification = (
                    application["email"],
                    "Smart Polytechnic - Application Approved",
                    f"Application reference: {application['application_reference']}\n"
                    "Your earlier application is approved. Open Track Application "
                    "to complete the simulated payment. No real payment is processed."
                )
                message = "Application approved. Awaiting simulated fee payment."
            else:
                raise ValueError("This payment is not eligible for approval.")

        else:
            if not remarks:
                raise ValueError("Provide a reason for rejection.")
            reversed_payment = application["payment_status"] == "paid"
            cursor.execute(
                """
                UPDATE admission_applications
                SET application_status = 'rejected',
                    payment_status = CASE
                        WHEN payment_status = 'paid' THEN 'reversed'
                        ELSE payment_status
                    END
                WHERE application_id = %s
                """,
                (application_id,)
            )
            notification = (
                application["email"],
                "Smart Polytechnic - Application Decision",
                f"Application reference: {application['application_reference']}\n"
                f"Your application has been rejected.\nReason: {remarks}\n"
                + ("Your simulated payment was reversed.\n" if reversed_payment else "")
                + "Academic demonstration only. No real money is processed."
            )
            message = "Application rejected successfully."
            if reversed_payment:
                message += " Simulated payment reversed."

        cursor.execute(
            """
            UPDATE admission_applications
            SET reviewed_by = %s, reviewed_at = CURRENT_TIMESTAMP, remarks = %s
            WHERE application_id = %s
            """,
            (session["user_id"], remarks or None, application_id)
        )
        connection.commit()

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
        notification = None
        message = None

    except IntegrityError:
        connection.rollback()
        flash("A membership or enrollment already exists. Review the existing records.", "error")
        notification = None
        message = None

    except Exception:
        connection.rollback()
        app.logger.exception("Admission review failed.")
        flash("Unable to review application.", "error")
        notification = None
        message = None

    finally:
        cursor.close()
        connection.close()

    if message:
        flash(message, "success")
    if notification:
        try:
            send_email(*notification)
            flash("Applicant notification sent by email.", "success")
        except Exception:
            app.logger.exception("Admission decision email failed.")
            flash("Decision saved, but email delivery failed. The applicant can track the decision and resend an unused access code if confirmed.", "error")

    return redirect(url_for("manage_admissions", application_id=application_id))


# ==============================================
# ADMISSION OTP SECURITY
# ==============================================

def admission_otp_digest(application_id, email, otp):

    secret_key = bytes.fromhex(
        os.environ["OTP_SECRET"]
    )

    message = (
        f"admission:{application_id}:{email}:{otp}"
    ).encode()

    return hmac.new(
        secret_key,
        message,
        hashlib.sha256
    ).hexdigest()


# ==============================================
# ADMISSION EMAIL VERIFICATION
# ==============================================

@app.route("/admission/access", methods=["GET", "POST"])
def admission_access():

    reference = session.get("admission_reference", "")
    email = ""

    if request.method == "POST":

        reference = request.form.get(
            "reference", ""
        ).strip().lower()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        action = request.form.get("action", "")

        otp = request.form.get(
            "otp", ""
        ).strip()

        session.pop("admission_application_id", None)
        session.pop("admission_authenticated_at", None)

        if action not in ["send", "verify"]:

            abort(400)

        if (
            not re.fullmatch(r"[a-f0-9]{32}", reference)
            or len(email) > 254
            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email
            )
        ):

            flash(
                "Enter valid application details.",
                "error"
            )

        else:

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            email_payload = None
            verified_application_id = None

            try:

                connection.autocommit = False

                cursor.execute(
                    """
                    SELECT

                        application_id,
                        email,
                        email_otp_digest,
                        email_otp_attempts,

                        (
                            email_otp_expires_at > UTC_TIMESTAMP()
                        ) AS otp_valid,

                        (
                            email_otp_sent_at >
                            UTC_TIMESTAMP() - INTERVAL 60 SECOND
                        ) AS recently_sent

                    FROM admission_applications

                    WHERE application_reference = %s
                    AND email = %s

                    FOR UPDATE
                    """,
                    (reference, email)
                )

                application = cursor.fetchone()


                # Generate and store OTP

                if application and action == "send":

                    if not application["recently_sent"]:

                        generated_otp = (
                            f"{secrets.randbelow(1000000):06d}"
                        )

                        digest = admission_otp_digest(
                            application["application_id"],
                            application["email"],
                            generated_otp
                        )

                        cursor.execute(
                            """
                            UPDATE admission_applications

                            SET email_otp_digest = %s,

                                email_otp_expires_at =
                                    UTC_TIMESTAMP()
                                    + INTERVAL 10 MINUTE,

                                email_otp_attempts = 0,

                                email_otp_sent_at =
                                    UTC_TIMESTAMP()

                            WHERE application_id = %s
                            """,
                            (
                                digest,
                                application["application_id"]
                            )
                        )

                        connection.commit()

                        email_payload = (
                            application["email"],
                            generated_otp
                        )


                # Verify submitted OTP

                elif application and action == "verify":

                    if (
                        application["email_otp_digest"]
                        and application["otp_valid"]
                        and application["email_otp_attempts"] < 5
                    ):

                        submitted_digest = (
                            admission_otp_digest(
                                application["application_id"],
                                application["email"],
                                otp
                            )
                        )

                        if (
                            re.fullmatch(r"[0-9]{6}", otp)
                            and hmac.compare_digest(
                                application["email_otp_digest"],
                                submitted_digest
                            )
                        ):

                            cursor.execute(
                                """
                                UPDATE admission_applications

                                SET email_verified_at = COALESCE(
                                        email_verified_at,
                                        UTC_TIMESTAMP()
                                    ),

                                    email_otp_digest = NULL,

                                    email_otp_expires_at = NULL,

                                    email_otp_attempts = 0

                                WHERE application_id = %s
                                """,
                                (
                                    application["application_id"],
                                )
                            )

                            connection.commit()

                            verified_application_id = (
                                application["application_id"]
                            )

                        else:

                            cursor.execute(
                                """
                                UPDATE admission_applications

                                SET email_otp_attempts =
                                    email_otp_attempts + 1

                                WHERE application_id = %s
                                """,
                                (
                                    application["application_id"],
                                )
                            )

                            connection.commit()

                connection.rollback()

            except Exception:

                connection.rollback()

                app.logger.exception(
                    "Admission OTP operation failed."
                )

                flash(
                    "Verification service unavailable. Try again.",
                    "error"
                )

                return redirect(
                    url_for("admission_access")
                )

            finally:

                cursor.close()
                connection.close()


            # Send email after database changes are saved

            if action == "send":

                session["admission_reference"] = reference

                if email_payload:

                    recipient, generated_otp = email_payload

                    try:

                        send_email(
                            recipient,

                            "Smart Polytechnic - Admission Verification",

                            f"""Dear Applicant,

Your admission email verification OTP is:

{generated_otp}

This code is valid for 10 minutes.

Do not share this code with anyone.

Smart Polytechnic
Academic Project Demonstration
"""
                        )

                    except Exception:

                        app.logger.exception(
                            "Admission OTP email delivery failed."
                        )

                        flash(
                            "Email delivery failed. "
                            "Please retry after 60 seconds.",
                            "error"
                        )

                        return redirect(
                            url_for("admission_access")
                        )

                flash(
                    "If the application details are correct, "
                    "a verification code will be sent. "
                    "Please wait 60 seconds before requesting another.",
                    "success"
                )


            # Establish verified applicant session

            elif action == "verify":

                if verified_application_id is not None:

                    session["admission_application_id"] = (
                        verified_application_id
                    )

                    session["admission_authenticated_at"] = int(
                        time.time()
                    )

                    flash(
                        "Email verified successfully.",
                        "success"
                    )

                    return redirect(
                        url_for("admission_status")
                    )

                flash(
                    "Invalid or expired OTP. "
                    "Request a new code if necessary.",
                    "error"
                )

    return render_template(
        "admission_access.html",
        reference=reference,
        email=email,
        application=None
    )


# ==============================================
# APPLICANT STATUS PORTAL
# ==============================================

@app.route("/admission/status")
def admission_status():

    application_id = session.get(
        "admission_application_id"
    )

    authenticated_at = session.get(
        "admission_authenticated_at", 0
    )

    if (
        not application_id
        or time.time() - authenticated_at > 1800
    ):

        session.pop(
            "admission_application_id", None
        )

        session.pop(
            "admission_authenticated_at", None
        )

        return redirect(
            url_for("admission_access")
        )

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT

                a.full_name,
                a.application_reference,
                a.application_status,
                a.payment_status,
                a.payment_reference,
                a.paid_at,
                a.remarks,
                a.demo_fee_amount,
                a.admission_number,
                d.annual_demo_fee,
                d.department_name
                

            FROM admission_applications a

            JOIN departments d
                ON a.department_id = d.department_id

            WHERE a.application_id = %s
            AND a.email_verified_at IS NOT NULL
            """,
            (application_id,)
        )

        application = cursor.fetchone()

    finally:

        cursor.close()
        connection.close()

    if application is None:

        session.pop(
            "admission_application_id", None
        )

        session.pop(
            "admission_authenticated_at", None
        )

        return redirect(
            url_for("admission_access")
        )

    return render_template(
        "admission_access.html",
        application=application
    )
    
    
# ==============================================
# MEMBER ACCESS CODE SECURITY
# ==============================================

def member_access_code_digest(access_code):

    secret_key = bytes.fromhex(
        os.environ["OTP_SECRET"]
    )

    message = f"member-access:{access_code}".encode()

    return hmac.new(
        secret_key,
        message,
        hashlib.sha256
    ).hexdigest()


# ==============================================
# CONFIRM MEMBERSHIP AFTER APPROVAL AND PAYMENT
# ==============================================

def confirm_paid_admission(cursor, application):
    """Call within the same transaction that locks the application."""
    fee = application["demo_fee_amount"]
    if (
        application["payment_status"] != "paid"
        or fee is None or fee <= 0
        or not application["payment_reference"]
        or application["paid_at"] is None
        or application["member_id"] is not None
        or application["application_status"] not in ("pending", "approved")
    ):
        raise ValueError("Application is not eligible for admission confirmation.")

    cursor.execute(
        "SELECT user_id FROM users WHERE email = %s",
        (application["email"],)
    )
    if cursor.fetchone():
        raise ValueError("An account already exists for this email.")

    # Reserve the permanent institutional ID on admission confirmation.
    # Account activation later uses this same verified membership ID.
    admission_number = allocate_student_roll_number(cursor, application["department_id"])

    cursor.execute(
        """
        INSERT INTO verified_members
            (role, institution_id, full_name, department_id, semester, email, user_id)
        VALUES ('student', %s, %s, %s, 1, %s, NULL)
        """,
        (
            admission_number, application["full_name"],
            application["department_id"], application["email"]
        )
    )
    member_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO annual_enrollments
            (member_id, study_year, fee_amount, payment_status, payment_reference, paid_at)
        VALUES (%s, 1, %s, 'paid', %s, %s)
        """,
        (member_id, fee, application["payment_reference"], application["paid_at"])
    )
    cursor.execute(
        """
        UPDATE admission_applications
        SET application_status = 'confirmed',
            admission_number = %s, member_id = %s
        WHERE application_id = %s
        """,
        (admission_number, member_id, application["application_id"])
    )
    return admission_number, member_id


def issue_member_access_code(cursor, member_id):
    cursor.execute(
        """
        SELECT code_id, used_at,
               (issued_at > CURRENT_TIMESTAMP - INTERVAL 60 SECOND) AS recently_issued
        FROM member_access_codes
        WHERE member_id = %s
        FOR UPDATE
        """,
        (member_id,)
    )
    existing_code = cursor.fetchone()

    if existing_code:
        if existing_code["used_at"]:
            raise ValueError("The registration access code has already been used.")
        if existing_code["recently_issued"]:
            raise ValueError("Wait 60 seconds before requesting another code.")

    access_code = "NP-" + secrets.token_urlsafe(24)
    digest = member_access_code_digest(access_code)

    if existing_code:
        cursor.execute(
            """
            UPDATE member_access_codes
            SET code_digest = %s, issued_at = CURRENT_TIMESTAMP,
                expires_at = UTC_TIMESTAMP() + INTERVAL 7 DAY
            WHERE member_id = %s
            """,
            (digest, member_id)
        )
    else:
        cursor.execute(
            """
            INSERT INTO member_access_codes (member_id, code_digest, expires_at)
            VALUES (%s, %s, UTC_TIMESTAMP() + INTERVAL 7 DAY)
            """,
            (member_id, digest)
        )
    return access_code


def admission_confirmation_body(application, admission_number, access_code):
    return (
        f"Dear {application['full_name']},\n\n"
        "Your admission has been confirmed successfully.\n"
        f"Admission Number: {admission_number}\n"
        f"First-Year Demonstration Fee: INR {application['demo_fee_amount']}\n"
        "Payment Status: Paid (Simulation)\n\n"
        f"Your unique admission access code is: {access_code}\n\n"
        "Use this code to request your academic portal account.\n"
        "This code is valid for 7 days. Do not share it with anyone.\n\n"
        "Smart Polytechnic - Academic Project Demonstration\n"
        "No real payment has been processed."
    )


# ==============================================
# LEGACY SIMULATED PAYMENT AND ACCESS CODE RESEND
# ==============================================

@app.route("/admission/payment", methods=["POST"])
def admission_payment():

    application_id = session.get("admission_application_id")
    authenticated_at = session.get("admission_authenticated_at", 0)

    if not application_id or time.time() - authenticated_at > 1800:
        flash("Please verify your email again.", "error")
        return redirect(url_for("admission_access"))

    action = request.form.get("action", "")
    if action not in ["pay", "resend"]:
        abort(400)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.autocommit = False
        cursor.execute(
            """
            SELECT application_id, full_name, email, department_id,
                   application_status, payment_status, demo_fee_amount,
                   admission_number, member_id, payment_reference, paid_at
            FROM admission_applications
            WHERE application_id = %s AND email_verified_at IS NOT NULL
            FOR UPDATE
            """,
            (application_id,)
        )
        application = cursor.fetchone()

        if application is None:
            raise ValueError("Admission application not found.")

        if action == "pay":
            # Only previously approved, unpaid legacy applications use this
            # route. New applications pay in the admission form itself.
            if (
                application["application_status"] != "approved"
                or application["payment_status"] != "unpaid"
            ):
                raise ValueError("This application is not eligible for payment.")
            fee = application["demo_fee_amount"]
            if fee is None or fee <= 0:
                raise ValueError("Admission fee has not been configured.")

            payment_reference = f"DEMO-{secrets.token_hex(12).upper()}"
            cursor.execute(
                """
                UPDATE admission_applications
                SET payment_status = 'paid', payment_reference = %s,
                    paid_at = UTC_TIMESTAMP()
                WHERE application_id = %s
                """,
                (payment_reference, application_id)
            )
            cursor.execute(
                "SELECT paid_at FROM admission_applications WHERE application_id = %s",
                (application_id,)
            )
            application["paid_at"] = cursor.fetchone()["paid_at"]
            application["payment_reference"] = payment_reference
            application["payment_status"] = "paid"
            admission_number, member_id = confirm_paid_admission(cursor, application)

        else:
            if (
                application["application_status"] != "confirmed"
                or application["payment_status"] != "paid"
                or not application["member_id"]
            ):
                raise ValueError("Admission has not been confirmed.")

            member_id = application["member_id"]
            admission_number = application["admission_number"]
            cursor.execute(
                "SELECT user_id, email FROM verified_members WHERE member_id = %s FOR UPDATE",
                (member_id,)
            )
            member = cursor.fetchone()

            if (
                member is None or member["user_id"] is not None
                or member["email"] != application["email"]
            ):
                raise ValueError("Access code cannot be reissued.")

        access_code = issue_member_access_code(cursor, member_id)
        connection.commit()

    except IntegrityError:
        connection.rollback()
        flash("A membership or payment record already exists.", "error")
        return redirect(url_for("admission_status"))

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")
        return redirect(url_for("admission_status"))

    except Exception:
        connection.rollback()
        app.logger.exception("Admission payment or access code resend failed.")
        flash("Unable to complete admission or resend code.", "error")
        return redirect(url_for("admission_status"))

    finally:
        cursor.close()
        connection.close()

    try:
        send_email(
            application["email"],
            "Smart Polytechnic - Admission Confirmed",
            admission_confirmation_body(application, admission_number, access_code)
        )
        flash("Admission access code sent to your registered email.", "success")

    except Exception:
        app.logger.exception("Admission confirmation email failed.")
        flash("Admission is confirmed, but email delivery failed. Use Resend Access Code after 60 seconds.", "error")

    return redirect(url_for("admission_status"))


# ==============================================
# ACCOUNT REQUEST AND ACTIVATION
# ==============================================

def account_otp_digest(purpose, identifier, email, otp):
    secret_key = bytes.fromhex(os.environ["OTP_SECRET"])
    message = f"account-otp:{purpose}:{identifier}:{email.strip().lower()}:{otp}".encode()
    return hmac.new(secret_key, message, hashlib.sha256).hexdigest()


def latest_activation_otp(cursor, request_id):
    cursor.execute(
        """
        SELECT otp_id, email, otp_digest, attempts, consumed_at,
               (expires_at > UTC_TIMESTAMP()) AS otp_valid,
               (created_at > CURRENT_TIMESTAMP - INTERVAL 60 SECOND)
                   AS recently_sent
        FROM email_otps
        WHERE request_id = %s AND purpose = 'activate_account'
        ORDER BY otp_id DESC
        LIMIT 1
        FOR UPDATE
        """,
        (request_id,)
    )
    return cursor.fetchone()


def issue_activation_otp(cursor, request_id, email):
    """Caller must lock the registration request in the same transaction."""
    previous = latest_activation_otp(cursor, request_id)

    if previous and previous["recently_sent"]:
        raise ValueError("Wait 60 seconds before requesting another activation OTP.")

    cursor.execute(
        """
        UPDATE email_otps
        SET consumed_at = UTC_TIMESTAMP()
        WHERE request_id = %s AND purpose = 'activate_account'
            AND consumed_at IS NULL
        """,
        (request_id,)
    )

    otp = f"{secrets.randbelow(1000000):06d}"

    cursor.execute(
        """
        INSERT INTO email_otps
            (user_id, request_id, email, purpose, otp_digest, expires_at)
        VALUES (
            NULL, %s, %s, 'activate_account', %s,
            UTC_TIMESTAMP() + INTERVAL 10 MINUTE
        )
        """,
        (request_id, email, account_otp_digest("activate_account", request_id, email, otp))
    )

    return otp


def activation_email_body(full_name, institution_id, otp):
    return (
        f"Dear {full_name},\n\n"
        "You requested an OTP to activate your academic portal account.\n"
        f"Institutional ID: {institution_id}\n\n"
        f"Account activation OTP: {otp}\n\n"
        "Open Activate Account on the portal. Enter your institutional ID, "
        "registered email, OTP and a password of your own choice.\n"
        "Your unique name-based username will be provided after activation.\n"
        "The OTP expires in 10 minutes. Do not share it with anyone.\n\n"
        "Smart Polytechnic - Academic Project Demonstration"
    )


def generate_member_username(cursor, full_name, member_id):
    # Use the first and last name, with a stable fallback for non-Latin names.
    ascii_name = unicodedata.normalize("NFKD", full_name).encode(
        "ascii", "ignore"
    ).decode("ascii").lower()

    parts = re.findall(r"[a-z0-9]+", ascii_name)
    if len(parts) >= 2:
        base = f"{parts[0]}.{parts[-1]}"
    elif parts:
        base = parts[0]
    else:
        base = f"member.{member_id}"

    base = base[:80].rstrip(".")
    if len(base) < 3:
        base = f"{base}.{member_id}"

    # The users.username UNIQUE constraint remains authoritative.
    for suffix in range(1000):
        candidate = base if suffix == 0 else f"{base}.{suffix + 1}"
        cursor.execute(
            "SELECT user_id FROM users WHERE username = %s",
            (candidate,)
        )
        if cursor.fetchone() is None:
            return candidate

    raise ValueError("Unable to assign a unique username. Please contact the administrator.")


@app.route("/request-account", methods=["GET", "POST"])
def request_account():

    if "user_id" in session:
        return redirect(url_for("dashboard", role=session["role"]))

    if request.method == "POST":

        institution_id = request.form.get("institution_id", "").strip().upper()
        email = request.form.get("email", "").strip().lower()
        access_code = request.form.get("access_code", "").strip()

        if (
            not institution_id or len(institution_id) > 30
            or not valid_admission_email(email)
            or not re.fullmatch(r"NP-[A-Za-z0-9_-]{32}", access_code)
        ):
            flash("Enter a valid institutional ID, registered email and access code.", "error")
            return render_template("request_account.html")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        notification = None
        request_saved = False

        try:
            connection.autocommit = False

            cursor.execute(
                """
                SELECT v.member_id, v.role, v.full_name,
                       v.institution_id, v.email, v.user_id,
                       c.code_id, c.code_digest, c.used_at,
                       (c.expires_at > UTC_TIMESTAMP()) AS code_valid
                FROM verified_members v
                JOIN member_access_codes c ON c.member_id = v.member_id
                WHERE v.institution_id = %s AND v.email = %s
                FOR UPDATE
                """,
                (institution_id, email)
            )

            member = cursor.fetchone()

            if (
                member is None
                or member["user_id"] is not None
                or member["role"] not in ("student", "faculty")
                or not member["code_valid"]
                or not hmac.compare_digest(
                    member["code_digest"], member_access_code_digest(access_code)
                )
            ):
                raise ValueError("Invalid or expired account access details. Check your registered email.")

            cursor.execute(
                """
                SELECT request_id, status
                FROM registration_requests
                WHERE member_id = %s
                FOR UPDATE
                """,
                (member["member_id"],)
            )
            existing_request = cursor.fetchone()

            if existing_request:
                raise ValueError(
                    "An account request already exists. Check your email or "
                    "contact the administrator if you need assistance."
                )

            if member["used_at"] is not None:
                raise ValueError("This access code has already been used.")

            cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                raise ValueError("An account already exists. Use the login page.")

            # The private emailed access code proves possession of the email
            # stored in the verified membership record. A fresh OTP is
            # required later to activate the login account.
            cursor.execute(
                """
                INSERT INTO registration_requests
                    (member_id, requested_email, email_verified_at, status)
                VALUES (%s, %s, UTC_TIMESTAMP(), 'pending')
                """,
                (member["member_id"], member["email"])
            )

            cursor.execute(
                """
                UPDATE member_access_codes
                SET used_at = UTC_TIMESTAMP()
                WHERE code_id = %s AND used_at IS NULL
                """,
                (member["code_id"],)
            )

            connection.commit()
            request_saved = True

            notification = (
                member["email"],
                "Smart Polytechnic - Account Request Received",
                f"Dear {member['full_name']},\n\n"
                f"Institutional ID: {member['institution_id']}\n"
                "Your academic portal account request is awaiting administrator approval.\n"
                "After approval, request an activation OTP from the Activate Account page.\n\n"
                "Smart Polytechnic - Academic Project Demonstration"
            )

        except ValueError as error:
            connection.rollback()
            flash(str(error), "error")

        except IntegrityError:
            connection.rollback()
            flash("An account request already exists or conflicts with an existing record.", "error")

        except Exception:
            connection.rollback()
            app.logger.exception("Account request failed.")
            flash("Unable to submit account request. Please try again.", "error")

        finally:
            cursor.close()
            connection.close()

        if request_saved:
            flash("Account request submitted. Wait for the administrator's approval email.", "success")

            if notification:
                try:
                    send_email(*notification)
                except Exception:
                    app.logger.exception("Account request acknowledgement email failed.")
                    flash("Your request is saved, but the acknowledgement email could not be sent.", "error")

            return redirect(url_for("request_account"))

    return render_template("request_account.html")


# ==============================================
# ADMIN VERIFIED MEMBERS
# ==============================================

@app.route("/admin/verified-members")
@admin_required
def manage_verified_members():

    search = request.args.get("search", "").strip()[:100]

    role_filter = request.args.get("role", "all")

    account_filter = request.args.get("account", "all")


    if role_filter not in ("all", "student", "faculty"):

        role_filter = "all"


    if account_filter not in (
        "all", "active", "inactive", "not_activated"
    ):

        account_filter = "all"


    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)


    try:

        query = """
            SELECT

                v.member_id,
                v.full_name,
                v.institution_id,
                v.role AS member_role,
                v.email,
                v.semester,
                v.designation,
                d.department_code,
                u.user_id,
                u.username,
                u.is_active,
                r.status AS request_status

            FROM verified_members v

            JOIN departments d
                ON d.department_id = v.department_id

            LEFT JOIN users u
                ON u.user_id = v.user_id

            LEFT JOIN registration_requests r
                ON r.member_id = v.member_id

            WHERE v.role IN ('student', 'faculty')
        """

        parameters = []


        # Filter by member role

        if role_filter != "all":

            query += " AND v.role = %s"

            parameters.append(role_filter)


        # Filter by account status

        if account_filter == "active":

            query += """
                AND u.user_id IS NOT NULL
                AND u.is_active = TRUE
            """

        elif account_filter == "inactive":

            query += """
                AND u.user_id IS NOT NULL
                AND u.is_active = FALSE
            """

        elif account_filter == "not_activated":

            query += " AND u.user_id IS NULL"


        # Search institutional members

        if search:

            query += """
                AND (
                    v.full_name LIKE %s
                    OR v.institution_id LIKE %s
                    OR u.username LIKE %s
                )
            """

            keyword = f"%{search}%"

            parameters.extend([
                keyword,
                keyword,
                keyword
            ])


        query += """
            ORDER BY (u.user_id IS NULL) DESC,
                     v.role,
                     d.department_code,
                     v.institution_id
        """

        cursor.execute(
            query,
            tuple(parameters)
        )

        members = cursor.fetchall()


    finally:

        cursor.close()

        connection.close()


    return render_template(

        "admin/verified_members.html",

        username=session["username"],
        role="admin",
        members=members,
        search=search,
        role_filter=role_filter,
        account_filter=account_filter

    )

@app.route("/admin/account-requests")
@admin_required
def manage_account_requests():

    status_filter = request.args.get("status", "pending")

    if status_filter not in ("all", "pending", "approved", "rejected", "activated"):
        status_filter = "pending"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT r.request_id, r.requested_email, r.status,
                   r.email_verified_at, r.requested_at, r.decided_at,
                   v.full_name, v.role AS member_role, v.institution_id,
                   v.user_id, d.department_name, u.username AS activated_username
            FROM registration_requests r
            JOIN verified_members v ON v.member_id = r.member_id
            JOIN departments d ON d.department_id = v.department_id
            LEFT JOIN users u ON u.user_id = v.user_id
        """
        params = []

        if status_filter != "all":
            query += " WHERE r.status = %s"
            params.append(status_filter)

        query += " ORDER BY r.request_id DESC"
        cursor.execute(query, tuple(params))
        account_requests = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "admin/account_requests.html",
        username=session["username"],
        role="admin",
        account_requests=account_requests,
        status_filter=status_filter
    )


@app.route("/admin/account-requests/review/<int:request_id>", methods=["POST"])
@admin_required
def review_account_request(request_id):

    decision = request.form.get("decision", "")
    if decision not in ("approve", "reject"):
        abort(400)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    notification = None
    message = None

    try:
        connection.autocommit = False

        cursor.execute(
            """
            SELECT r.request_id, r.status, r.requested_email,
                   r.email_verified_at, v.email AS member_email,
                   v.full_name, v.institution_id, v.user_id,
                   v.role AS member_role
            FROM registration_requests r
            JOIN verified_members v ON r.member_id = v.member_id
            WHERE r.request_id = %s
            FOR UPDATE
            """,
            (request_id,)
        )
        registration = cursor.fetchone()

        if registration is None:
            raise ValueError("Account request not found.")

        # Pending requests can be approved/rejected. Only an administrator
        # may reconsider a rejected request, without asking for another code.
        if not (
            registration["status"] == "pending"
            or (registration["status"] == "rejected" and decision == "approve")
        ):
            raise ValueError("This account request has already been reviewed.")

        if registration["user_id"] is not None:
            raise ValueError("A login account already exists for this member.")

        if decision == "approve":

            if (
                registration["email_verified_at"] is None
                or not registration["member_email"]
                or registration["requested_email"].lower() != registration["member_email"].lower()
                or registration["member_role"] not in ("student", "faculty")
            ):
                raise ValueError("Verified membership and email are required.")

            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (registration["member_email"],)
            )
            if cursor.fetchone():
                raise ValueError("An account already exists for this email.")

            cursor.execute(
                """
                UPDATE registration_requests
                SET status = 'approved', approved_by = %s,
                    decided_at = CURRENT_TIMESTAMP
                WHERE request_id = %s
                """,
                (session["user_id"], request_id)
            )

            notification = (
                registration["member_email"],
                "Smart Polytechnic - Account Request Approved",
                f"Dear {registration['full_name']},\n\n"
                "Your academic portal account request has been approved.\n"
                f"Institutional ID: {registration['institution_id']}\n\n"
                "Open Activate Account on the portal and enter your institutional ID "
                "and registered email. Click Send / Resend Activation OTP "
                "to receive your verification code.\n"
                "Verify the OTP and create a password of your own choice.\n"
                "Your unique name-based username will be provided after activation.\n\n"
                "Smart Polytechnic - Academic Project Demonstration"
            )

            message = "Account request approved. The applicant can activate their account."

        else:

            cursor.execute(
                """
                UPDATE registration_requests
                SET status = 'rejected', approved_by = %s,
                    decided_at = CURRENT_TIMESTAMP
                WHERE request_id = %s
                """,
                (session["user_id"], request_id)
            )

            cursor.execute(
                """
                UPDATE email_otps
                SET consumed_at = UTC_TIMESTAMP()
                WHERE request_id = %s AND purpose = 'activate_account'
                    AND consumed_at IS NULL
                """,
                (request_id,)
            )

            notification = (
                registration["requested_email"],
                "Smart Polytechnic - Account Request Decision",
                f"Dear {registration['full_name']},\n\n"
                "Your academic portal account request has been declined. "
                "Please contact the administrator if the decision needs review."
            )

            message = "Account request rejected."

        connection.commit()

    except ValueError as error:
        connection.rollback()
        notification = None
        message = None
        flash(str(error), "error")

    except Exception:
        connection.rollback()
        notification = None
        message = None
        app.logger.exception("Account request review failed.")
        flash("Unable to review account request.", "error")

    finally:
        cursor.close()
        connection.close()

    if message:
        flash(message, "success")

    if notification:
        try:
            send_email(*notification)
            flash("Applicant notified by email.", "success")
        except Exception:
            app.logger.exception("Account request decision email failed.")
            flash("Decision saved, but email delivery failed. If approved, the applicant can request an activation OTP from the Activate Account page.", "error")

    return redirect(url_for("manage_account_requests", status="all"))


def find_activation_request(cursor, institution_id, email):
    cursor.execute(
        """
        SELECT r.request_id, r.status, r.requested_email, r.email_verified_at,
               v.member_id, v.role AS member_role, v.institution_id,
               v.full_name, v.department_id, v.semester, v.designation,
               v.email, v.user_id
        FROM registration_requests r
        JOIN verified_members v ON v.member_id = r.member_id
        WHERE v.institution_id = %s AND v.email = %s AND r.requested_email = %s
        FOR UPDATE
        """,
        (institution_id, email, email)
    )
    return cursor.fetchone()


def eligible_for_activation(registration):
    return (
        registration is not None
        and registration["status"] == "approved"
        and registration["email_verified_at"] is not None
        and registration["user_id"] is None
        and registration["member_role"] in ("student", "faculty")
    )


@app.route("/activate-account", methods=["GET", "POST"])
def activate_account():

    if "user_id" in session:
        return redirect(url_for("dashboard", role=session["role"]))

    if request.method == "POST":

        action = request.form.get("action", "")
        institution_id = request.form.get("institution_id", "").strip().upper()
        email = request.form.get("email", "").strip().lower()

        if action not in ("send", "verify", "activate"):
            abort(400)

        def render_activation(otp_verified=False):
            return render_template(
                "activate_account.html",
                institution_id=institution_id,
                email=email,
                otp_verified=otp_verified
            )

        if action in ("send", "verify"):
            session.pop("activation_grant", None)

        if not institution_id or len(institution_id) > 30 or not valid_admission_email(email):
            session.pop("activation_grant", None)
            flash("Enter a valid institutional ID and registered email address.", "error")
            return render_activation()

        if action == "verify":

            otp = request.form.get("otp", "").strip()

            if not re.fullmatch(r"[0-9]{6}", otp):
                flash("Enter the six-digit activation OTP.", "error")
                return render_activation()

        elif action == "activate":

            grant = session.get("activation_grant")

            if (
                not isinstance(grant, dict)
                or grant.get("institution_id") != institution_id
                or grant.get("email") != email
            ):
                session.pop("activation_grant", None)
                flash("Verify your activation OTP first.", "error")
                return render_activation()

            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

        else:
            if time.time() - session.get("activation_last_sent", 0) < 60:
                flash("Wait 60 seconds before requesting another activation OTP.", "error")
                return render_activation()
            session["activation_last_sent"] = int(time.time())

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        notification = None
        created_username = None

        try:
            connection.autocommit = False

            registration = find_activation_request(cursor, institution_id, email)

            if action == "send":

                if eligible_for_activation(registration):
                    try:
                        otp = issue_activation_otp(
                            cursor, registration["request_id"], registration["email"]
                        )
                    except ValueError:
                        # Preserve the existing code during the resend cooldown.
                        connection.rollback()
                    else:
                        connection.commit()

                        notification = (
                            registration["email"],
                            "Smart Polytechnic - Account Activation OTP",
                            activation_email_body(
                                registration["full_name"], registration["institution_id"], otp
                            )
                        )
                else:
                    connection.rollback()

                flash(
                    "If your details match an approved, unactivated request, "
                    "an activation OTP will be sent. Please wait 60 seconds before retrying.",
                    "success"
                )

            else:

                if not eligible_for_activation(registration):
                    raise ValueError("Invalid or expired activation details. Check approval and request a new OTP if needed.")

                request_id = registration["request_id"]
                otp_record = latest_activation_otp(cursor, request_id)

                if (
                    otp_record is None
                    or otp_record["email"].lower() != email
                    or otp_record["consumed_at"] is not None
                    or not otp_record["otp_valid"]
                    or otp_record["attempts"] >= 5
                ):
                    raise ValueError("Invalid or expired activation OTP. Request a new code.")

                # Bind verification to the approved request, member and latest OTP.
                expected_grant = {
                    "request_id": request_id,
                    "member_id": registration["member_id"],
                    "institution_id": institution_id,
                    "email": email,
                    "otp_id": otp_record["otp_id"]
                }

                if action == "verify":

                    submitted_digest = account_otp_digest(
                        "activate_account", request_id, email, otp
                    )

                    if not hmac.compare_digest(otp_record["otp_digest"], submitted_digest):
                        cursor.execute(
                            "UPDATE email_otps SET attempts = attempts + 1 WHERE otp_id = %s",
                            (otp_record["otp_id"],)
                        )
                        connection.commit()
                        flash("Incorrect OTP. Request a new code after five failed attempts.", "error")
                        return render_activation()

                    connection.commit()
                    session["activation_grant"] = expected_grant
                    flash("OTP verified successfully. You may now create your password.", "success")
                    return render_activation(otp_verified=True)

                # The locked request and latest OTP must still match at activation.
                if grant != expected_grant:
                    raise ValueError("OTP verification is no longer valid. Verify your OTP again.")

                if not 12 <= len(password) <= 128:
                    connection.rollback()
                    flash("Password must contain 12 to 128 characters.", "error")
                    return render_activation(otp_verified=True)

                if password != confirm_password:
                    connection.rollback()
                    flash("Passwords do not match.", "error")
                    return render_activation(otp_verified=True)

                cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
                if cursor.fetchone():
                    raise ValueError("An account already exists for this email. Use the login page.")

                username = generate_member_username(
                    cursor, registration["full_name"], registration["member_id"]
                )

                cursor.execute(
                    """
                    INSERT INTO users
                        (username, password_hash, role, email, email_verified, is_active)
                    VALUES (%s, %s, %s, %s, TRUE, TRUE)
                    """,
                    (
                        username, generate_password_hash(password),
                        registration["member_role"], registration["email"]
                    )
                )
                user_id = cursor.lastrowid

                # The role, name, department, ID and semester come only
                # from the verified institutional membership record.
                if registration["member_role"] == "student":

                    if registration["semester"] not in range(1, 7):
                        raise ValueError("Student semester is invalid. Contact the administrator.")

                    cursor.execute(
                        """
                        INSERT INTO students
                            (user_id, roll_number, full_name, department_id, semester)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            user_id, registration["institution_id"], registration["full_name"],
                            registration["department_id"], registration["semester"]
                        )
                    )

                    enroll_current_compulsory_subjects(cursor, cursor.lastrowid)

                else:

                    cursor.execute(
                        """
                        INSERT INTO faculty
                            (user_id, employee_id, full_name, department_id, designation)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            user_id, registration["institution_id"], registration["full_name"],
                            registration["department_id"], registration["designation"]
                        )
                    )

                cursor.execute(
                    """
                    UPDATE verified_members SET user_id = %s
                    WHERE member_id = %s AND user_id IS NULL
                    """,
                    (user_id, registration["member_id"])
                )

                cursor.execute(
                    "UPDATE registration_requests SET status = 'activated' WHERE request_id = %s",
                    (request_id,)
                )

                cursor.execute(
                    """
                    UPDATE email_otps
                    SET consumed_at = UTC_TIMESTAMP()
                    WHERE request_id = %s AND purpose = 'activate_account'
                        AND consumed_at IS NULL
                    """,
                    (request_id,)
                )

                connection.commit()
                created_username = username

                notification = (
                    registration["email"],
                    "Smart Polytechnic - Academic Account Activated",
                    f"Dear {registration['full_name']},\n\n"
                    "Your academic portal account has been activated.\n"
                    f"Username: {username}\n"
                    f"Role: {registration['member_role'].capitalize()}\n\n"
                    "Sign in using this username and the permanent password you created.\n"
                    "Your password is not included in this email.\n\n"
                    "Smart Polytechnic - Academic Project Demonstration"
                )

        except ValueError as error:
            connection.rollback()
            notification = None
            session.pop("activation_grant", None)
            flash(str(error), "error")

        except IntegrityError:
            connection.rollback()
            notification = None
            session.pop("activation_grant", None)
            flash("Account creation conflicts with an existing record. Please try again or contact the administrator.", "error")

        except Exception:
            connection.rollback()
            notification = None
            session.pop("activation_grant", None)
            app.logger.exception("Account activation operation failed.")
            flash("Account activation is unavailable. Please try again.", "error")

        finally:
            cursor.close()
            connection.close()

        if created_username:
            # End the admission tracking session and start a normal login.
            session.clear()
            flash(
                f"Account activated successfully! Your username is {created_username}. "
                "Sign in with the password you created.",
                "success"
            )

        if notification:
            try:
                send_email(*notification)
            except Exception:
                app.logger.exception("Account activation email delivery failed.")
                if created_username:
                    flash("Your account is ready, but the email failed. Save the username displayed above.", "error")
                else:
                    flash("Email delivery failed. Please retry after 60 seconds.", "error")

        if created_username:
            return redirect(url_for("login"))

        return render_activation()

    session.pop("activation_grant", None)

    return render_template(
        "activate_account.html",
        institution_id="",
        email="",
        otp_verified=False
    )


# ==============================================
# ADMIN FACULTY ONBOARDING
# ==============================================

def faculty_invitation_body(full_name, institution_id, access_code):
    return (
        f"Dear {full_name},\n\n"
        "Your faculty membership has been registered by the portal administrator.\n"
        f"Institutional / Employee ID: {institution_id}\n\n"
        f"Your unique account access code is:\n{access_code}\n\n"
        "Open Request Account Access on the academic portal and enter "
        "your employee ID, this registered email address and the access code.\n"
        "After administrator approval, open Activate Account to request an activation OTP "
        "and create your own permanent password.\n\n"
        "The access code is valid for 7 days and can be used once. "
        "Do not share it with anyone.\n\n"
        "Smart Polytechnic - Academic Project Demonstration"
    )


@app.route("/admin/faculty-onboarding")
@admin_required
def faculty_onboarding():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT department_id, department_name
            FROM departments
            ORDER BY department_name
            """
        )
        departments = cursor.fetchall()

        # Show invited faculty, including accounts activated through
        # this onboarding process. Existing manually created accounts
        # remain in User Management.
        cursor.execute(
            """
            SELECT v.member_id, v.full_name, v.institution_id,
                   v.email, v.designation, v.user_id,
                   d.department_name, r.status AS request_status,
                   c.issued_at, c.expires_at, c.used_at,
                   (c.expires_at > UTC_TIMESTAMP()) AS code_valid,
                   u.username
            FROM verified_members v
            JOIN departments d ON d.department_id = v.department_id
            LEFT JOIN member_access_codes c ON c.member_id = v.member_id
            LEFT JOIN registration_requests r ON r.member_id = v.member_id
            LEFT JOIN users u ON u.user_id = v.user_id
            WHERE v.role = 'faculty'
                AND (v.user_id IS NULL OR c.code_id IS NOT NULL)
            ORDER BY v.member_id DESC
            """
        )
        invitations = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "admin/faculty_onboarding.html",
        username=session["username"],
        role="admin",
        departments=departments,
        invitations=invitations
    )


@app.route("/admin/faculty-onboarding/invite", methods=["POST"])
@admin_required
def invite_faculty():

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    designation = request.form.get("designation", "").strip()
    department_id = request.form.get("department_id", type=int)

    error = None

    if not full_name or len(full_name) > 100:
        error = "Enter a valid full name."
    elif not valid_admission_email(email):
        error = "Enter a valid registered email address."
    elif not designation or len(designation) > 100:
        error = "Enter a valid designation."
    elif not department_id or department_id <= 0:
        error = "Select a valid department."
    elif request.form.get("membership_confirmed") != "yes":
        error = "Confirm faculty membership and the correct registered email."

    if error:
        flash(error, "error")
        return redirect(url_for("faculty_onboarding"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    notification = None
    invited = False

    try:
        connection.autocommit = False

        cursor.execute(
            "SELECT department_id FROM departments WHERE department_id = %s",
            (department_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Select a valid department.")

        cursor.execute(
            "SELECT user_id FROM users WHERE email = %s",
            (email,)
        )
        if cursor.fetchone():
            raise ValueError("A login account already exists for this email.")

        cursor.execute(
            """
            SELECT member_id FROM verified_members
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )
        if cursor.fetchone():
            raise ValueError(
                "A verified membership already exists for this email. "
                "Check the invitation list or User Management."
            )

        # Reserve the ID now; activation must use this same membership ID.
        institution_id = allocate_faculty_employee_id(cursor, department_id)

        # Create a verified membership only. The login account and
        # faculty profile will be created after the approved OTP activation.
        cursor.execute(
            """
            INSERT INTO verified_members (
                role, institution_id, full_name, department_id,
                semester, designation, email, user_id
            )
            VALUES ('faculty', %s, %s, %s, NULL, %s, %s, NULL)
            """,
            (institution_id, full_name, department_id, designation, email)
        )

        member_id = cursor.lastrowid

        access_code = issue_member_access_code(cursor, member_id)

        connection.commit()

        invited = True
        notification = (
            email,
            "Smart Polytechnic - Faculty Account Invitation",
            faculty_invitation_body(full_name, institution_id, access_code)
        )

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")

    except IntegrityError:
        connection.rollback()
        flash("An employee ID or email is already registered. Check for duplicate records.", "error")

    except Exception:
        connection.rollback()
        app.logger.exception("Faculty onboarding failed.")
        flash("Unable to create faculty invitation.", "error")

    finally:
        cursor.close()
        connection.close()

    if invited:
        flash(
            f"Verified faculty membership created successfully. Employee ID: {institution_id}",
            "success"
        )

        if notification:
            try:
                send_email(*notification)
                flash("The faculty account access code has been sent by email.", "success")
            except Exception:
                app.logger.exception("Faculty invitation email delivery failed.")
                flash(
                    "Faculty membership is saved, but email delivery failed. "
                    "Use Resend Access Code after 60 seconds.",
                    "error"
                )

    return redirect(url_for("faculty_onboarding"))


@app.route("/admin/faculty-onboarding/resend/<int:member_id>", methods=["POST"])
@admin_required
def resend_faculty_invitation(member_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    notification = None

    try:
        connection.autocommit = False

        cursor.execute(
            """
            SELECT member_id, full_name, institution_id, email, user_id, role
            FROM verified_members
            WHERE member_id = %s AND role = 'faculty'
            FOR UPDATE
            """,
            (member_id,)
        )
        member = cursor.fetchone()

        if (
            member is None
            or member["user_id"] is not None
            or not member["email"]
            or not valid_admission_email(member["email"])
        ):
            raise ValueError("This faculty membership is not eligible for another invitation.")

        cursor.execute(
            """
            SELECT request_id, status FROM registration_requests
            WHERE member_id = %s
            FOR UPDATE
            """,
            (member_id,)
        )
        if cursor.fetchone():
            raise ValueError("An account request already exists. Review it under Account Requests.")

        # Reuse the same access-code helper as student admission.
        # It rejects used codes and enforces the resend cooldown.
        access_code = issue_member_access_code(cursor, member_id)

        connection.commit()

        notification = (
            member["email"],
            "Smart Polytechnic - Faculty Account Invitation",
            faculty_invitation_body(
                member["full_name"], member["institution_id"], access_code
            )
        )

    except ValueError as error:
        connection.rollback()
        flash(str(error), "error")

    except Exception:
        connection.rollback()
        app.logger.exception("Faculty invitation resend failed.")
        flash("Unable to resend faculty access code.", "error")

    finally:
        cursor.close()
        connection.close()

    if notification:
        try:
            send_email(*notification)
            flash("A new access code has been sent to the registered faculty email.", "success")
        except Exception:
            app.logger.exception("Faculty invitation resend email failed.")
            flash("A new code was saved, but email delivery failed. Retry after 60 seconds.", "error")

    return redirect(url_for("faculty_onboarding"))


# ==============================================
# FORGOT PASSWORD AND EMAIL OTP RESET
# ==============================================

def latest_password_reset_otp(cursor, user_id):

    cursor.execute(
        """
        SELECT otp_id, email, otp_digest, attempts, consumed_at,
               (expires_at > UTC_TIMESTAMP()) AS otp_valid,
               (created_at > CURRENT_TIMESTAMP - INTERVAL 60 SECOND)
                   AS recently_sent
        FROM email_otps
        WHERE user_id = %s AND purpose = 'reset_password'
        ORDER BY otp_id DESC
        LIMIT 1
        FOR UPDATE
        """,
        (user_id,)
    )

    return cursor.fetchone()


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if "user_id" in session:
        return redirect(url_for("dashboard", role=session["role"]))

    if request.method == "GET":
        session.pop("password_reset_grant", None)
        return render_template("forgot_password.html", email="", otp_verified=False)

    action = request.form.get("action", "")
    email = request.form.get("email", "").strip().lower()

    if action not in ("send", "verify", "reset"):
        abort(400)

    def render_recovery(otp_verified=False):
        return render_template(
            "forgot_password.html",
            email=email,
            otp_verified=otp_verified
        )

    if action in ("send", "verify"):
        session.pop("password_reset_grant", None)

    if not valid_admission_email(email):
        session.pop("password_reset_grant", None)
        flash("Enter a valid registered email address.", "error")
        return render_recovery()

    if action == "send":

        if time.time() - session.get("password_reset_last_sent", 0) < 60:
            flash("Please wait 60 seconds before requesting another OTP.", "error")
            return render_recovery()

        session["password_reset_last_sent"] = int(time.time())

    elif action == "verify":

        otp = request.form.get("otp", "").strip()

        if not re.fullmatch(r"[0-9]{6}", otp):
            flash("Enter the six-digit password reset OTP.", "error")
            return render_recovery()

    else:

        grant = session.get("password_reset_grant")

        if not isinstance(grant, dict) or grant.get("email") != email:
            session.pop("password_reset_grant", None)
            flash("Verify your password reset OTP first.", "error")
            return render_recovery()

        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    notification = None
    reset_completed = False

    try:

        connection.autocommit = False

        # Serialize OTP issuance and consumption for each account.
        cursor.execute(
            """
            SELECT user_id, username, email, email_verified, is_active,
                   session_version
            FROM users
            WHERE email = %s
            FOR UPDATE
            """,
            (email,)
        )

        user = cursor.fetchone()

        eligible = (
            user is not None
            and user["is_active"]
            and user["email_verified"]
            and user["email"].strip().lower() == email
        )

        if action == "send":

            if eligible:

                user_id = user["user_id"]
                previous = latest_password_reset_otp(cursor, user_id)

                if previous and previous["recently_sent"]:

                    connection.rollback()

                else:

                    # Only the newest reset OTP can be used.
                    cursor.execute(
                        """
                        UPDATE email_otps
                        SET consumed_at = UTC_TIMESTAMP()
                        WHERE user_id = %s AND purpose = 'reset_password'
                            AND consumed_at IS NULL
                        """,
                        (user_id,)
                    )

                    otp = f"{secrets.randbelow(1000000):06d}"

                    cursor.execute(
                        """
                        INSERT INTO email_otps
                            (user_id, request_id, email, purpose, otp_digest, expires_at)
                        VALUES (
                            %s, NULL, %s, 'reset_password', %s,
                            UTC_TIMESTAMP() + INTERVAL 10 MINUTE
                        )
                        """,
                        (
                            user_id, user["email"],
                            account_otp_digest("reset_password", user_id, email, otp)
                        )
                    )

                    connection.commit()

                    notification = (
                        user["email"],
                        "Smart Polytechnic - Password Reset OTP",
                        "A password reset was requested for your academic portal account.\n\n"
                        f"Password reset OTP: {otp}\n\n"
                        "Enter this code on the Forgot Password page and choose a new password.\n"
                        "The OTP expires after 10 minutes. Do not share it with anyone.\n"
                        "If you did not request this reset, you may ignore this email.\n\n"
                        "Smart Polytechnic - Academic Project Demonstration"
                    )

            else:

                connection.rollback()

            # Do not disclose whether an email belongs to an eligible account.
            flash(
                "If your email matches an active, verified account, "
                "a reset OTP will be sent. Check your inbox or spam folder. "
                "Wait 60 seconds before requesting another code.",
                "success"
            )

        else:

            invalid_message = (
                "Invalid or expired reset OTP. Check your registered email "
                "and request a new code if necessary."
            )

            if not eligible:
                connection.rollback()
                session.pop("password_reset_grant", None)
                flash(invalid_message, "error")
                return render_recovery()

            user_id = user["user_id"]
            otp_record = latest_password_reset_otp(cursor, user_id)

            if (
                otp_record is None
                or otp_record["email"].strip().lower() != email
                or otp_record["consumed_at"] is not None
                or not otp_record["otp_valid"]
                or otp_record["attempts"] >= 5
            ):
                connection.rollback()
                session.pop("password_reset_grant", None)
                flash(invalid_message, "error")
                return render_recovery()

            # Bind verification to this account and the latest unexpired OTP.
            expected_grant = {
                "user_id": user_id,
                "email": email,
                "otp_id": otp_record["otp_id"],
                "session_version": user["session_version"]
            }

            if action == "verify":

                submitted_digest = account_otp_digest(
                    "reset_password", user_id, email, otp
                )

                if not hmac.compare_digest(otp_record["otp_digest"], submitted_digest):

                    cursor.execute(
                        "UPDATE email_otps SET attempts = attempts + 1 WHERE otp_id = %s",
                        (otp_record["otp_id"],)
                    )

                    connection.commit()

                    flash(invalid_message, "error")

                    return render_recovery()

                connection.commit()

                session["password_reset_grant"] = expected_grant
                flash("OTP verified successfully. You may now set a new password.", "success")

                return render_recovery(otp_verified=True)

            # Recheck verification under the account lock before changing the password.
            # A new OTP, expiry, consumption or session version change invalidates it.
            if grant != expected_grant:
                connection.rollback()
                session.pop("password_reset_grant", None)
                flash("OTP verification is no longer valid. Verify your OTP again.", "error")
                return render_recovery()

            if not 12 <= len(password) <= 128:
                connection.rollback()
                flash("Password must contain 12 to 128 characters.", "error")
                return render_recovery(otp_verified=True)

            if password != confirm_password:
                connection.rollback()
                flash("Passwords do not match.", "error")
                return render_recovery(otp_verified=True)

            # Update the password and invalidate all earlier login sessions.
            cursor.execute(
                """
                UPDATE users
                SET password_hash = %s,
                    session_version = session_version + 1
                WHERE user_id = %s
                """,
                (generate_password_hash(password), user_id)
            )

            cursor.execute(
                """
                UPDATE email_otps
                SET consumed_at = UTC_TIMESTAMP()
                WHERE user_id = %s AND purpose = 'reset_password'
                    AND consumed_at IS NULL
                """,
                (user_id,)
            )

            connection.commit()

            reset_completed = True

            notification = (
                user["email"],
                "Smart Polytechnic - Password Changed",
                "Your academic portal password has been reset successfully.\n\n"
                f"Username: {user['username']}\n\n"
                "Sign in using your existing username and your new password.\n"
                "Previous login sessions have been invalidated.\n"
                "If you did not make this change, contact the institute administrator.\n\n"
                "Smart Polytechnic - Academic Project Demonstration"
            )

    except Exception:

        connection.rollback()
        app.logger.exception("Password reset operation failed.")
        session.pop("password_reset_grant", None)

        flash("Password recovery is temporarily unavailable. Please try again.", "error")

    finally:

        cursor.close()
        connection.close()

    if notification:

        try:
            send_email(*notification)
        except Exception:
            # Do not expose account existence or undo a committed password reset.
            app.logger.exception("Password recovery email failed.")

    if reset_completed:

        session.clear()

        flash(
            "Password reset successfully. Sign in with your existing username "
            "and new password.",
            "success"
        )

        return redirect(url_for("login"))

    return render_recovery()


# ==============================================
# LOGOUT
# ==============================================

@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==============================================
# START FLASK APPLICATION
# ==============================================

if __name__ == "__main__":

    app.config["TEMPLATES_AUTO_RELOAD"] = True

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=True,
        use_debugger=False
    )