import numpy as np
import pandas as pd
import joblib
import re

from pathlib import Path
from datetime import date, timedelta

from db import get_db_connection

ROOT = Path(__file__).resolve().parent

rng = np.random.default_rng(42)

curriculum = {
    "CSE": {
        1: ["Engineering Mathematics", "Computer Fundamentals", "Engineering Physics"],
        2: ["C Programming", "Digital Electronics", "Engineering Mathematics II"],
        3: ["Data Structures", "Database Management Systems", "Computer Organization"],
        4: ["Operating Systems", "Computer Networks", "Web Technology"],
        5: ["Java Programming", "Software Engineering", "Mobile Computing"],
        6: ["Artificial Intelligence", "Cyber Security", "Project Work"]
    },

    "EE": {
        1: ["Engineering Mathematics", "Engineering Physics", "Basic Electrical Engineering"],
        2: ["Electrical Circuits", "Engineering Mathematics II", "Engineering Drawing"],
        3: ["Electrical Machines I", "Analog Electronics", "Electrical Measurements"],
        4: ["Electrical Machines II", "Power Generation", "Digital Electronics"],
        5: ["Power Systems", "Control Systems", "Industrial Electronics"],
        6: ["Electrical Maintenance", "Renewable Energy", "Project Work"]
    },

    "PT": {
        1: ["Engineering Mathematics", "Engineering Physics", "Printing Fundamentals"],
        2: ["Engineering Drawing", "Printing Materials", "Computer Fundamentals"],
        3: ["Graphic Design", "Printing Processes", "Typography"],
        4: ["Offset Printing", "Digital Prepress", "Colour Management"],
        5: ["Digital Printing", "Packaging Technology", "Print Quality Control"],
        6: ["Printing Management", "Advanced Printing Technology", "Project Work"]
    }
}

# Define feedback samples

feedback_samples = [
    "The teacher explains concepts very clearly.",
    "Practical classes are very helpful.",
    "The teacher provides excellent study materials.",
    "The faculty is supportive and helpful.",
    "Classes are very interesting and informative.",
    "The teacher encourages students to ask questions.",

    "The teacher does not explain topics properly.",
    "Practical classes are rarely conducted.",
    "The teaching methodology is difficult to understand.",
    "We do not receive enough study materials.",
    "The lectures are boring and confusing.",
    "The teacher does not clear our doubts.",

    "The teacher follows the prescribed syllabus.",
    "We completed three chapters this semester.",
    "Practical classes are conducted every week.",
    "The subject includes theory and practical lessons.",
    "We have two assignments this month.",
    "The teacher conducted a class test yesterday."
]

# Load the required datasets and models

source_df = pd.read_csv(
    ROOT / "datasets" / "raw" / "student-mat.csv",
    sep=";"
)

sentiment_model = joblib.load(
    ROOT / "models" / "sentiment_model.joblib"
)

connection = get_db_connection()
cursor = connection.cursor()

subject_map = {}

marks_records = []
attendance_records = []
feedback_records = []

#Generate subjects

try:

    # Prevent duplicate academic data generation
    for table in [
        "subjects", "marks", "attendance", "feedback"
    ]:

        cursor.execute(f"SELECT COUNT(*) FROM {table}")

        if cursor.fetchone()[0] > 0:

            raise RuntimeError(
                f"Table {table} already contains records."
            )

    cursor.execute(
        """
        SELECT department_id, department_code
        FROM departments
        """
    )

    departments = cursor.fetchall()

    for department_id, department_code in departments:

        cursor.execute(
            """
            SELECT faculty_id
            FROM faculty
            WHERE department_id = %s
            ORDER BY faculty_id
            """,
            (department_id,)
        )

        faculty_ids = [
            row[0] for row in cursor.fetchall()
        ]

        if not faculty_ids:
            raise RuntimeError("No faculty found.")

        subject_count = 0

        for semester, subject_names in curriculum[
            department_code
        ].items():

            subject_map[(department_id, semester)] = []

            for i, subject_name in enumerate(
                subject_names, start=1
            ):

                faculty_id = faculty_ids[
                    subject_count % len(faculty_ids)
                ]

                subject_code = (
                    f"{department_code}{semester}-{i:02d}"
                )

                cursor.execute(
                    """
                    INSERT INTO subjects
                    (subject_name, subject_code,
                     department_id, faculty_id, semester)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        subject_name,
                        subject_code,
                        department_id,
                        faculty_id,
                        semester
                    )
                )

                subject_map[
                    (department_id, semester)
                ].append(cursor.lastrowid)

                subject_count += 1

    print("Subjects generated successfully.")
    
    # Generate marks, attendance and feedback
    
    cursor.execute(
        """
        SELECT student_id, department_id, semester,
               previous_failures, studytime
        FROM students
        """
    )

    students = cursor.fetchall()

    # Generate dates for 20 recent working days
    attendance_dates = []
    current_date = date.today() - timedelta(days=1)

    while len(attendance_dates) < 20:

        if current_date.weekday() < 5:
            attendance_dates.append(current_date)

        current_date -= timedelta(days=1)

    attendance_dates.reverse()

    for student_id, department_id, semester, failures, studytime in students:

        # Find compatible source academic profiles
        pool = source_df[
            (source_df["failures"] == failures) &
            (source_df["studytime"] == studytime)
        ]

        if pool.empty:
            pool = source_df[
                source_df["failures"] == failures
            ]

        if pool.empty:
            pool = source_df

        profile = pool.iloc[
            int(rng.integers(0, len(pool)))
        ]

        base_g1 = profile["G1"]
        base_g2 = profile["G2"]

        # Historical and current semester marks
        for sem in range(1, semester + 1):

            subject_ids = subject_map[
                (department_id, sem)
            ]

            for subject_id in subject_ids:

                g1 = int(np.clip(
                    round(base_g1 + rng.normal(0, 1.5)),
                    3, 19
                ))

                g2 = int(np.clip(
                    round(base_g2 + rng.normal(0, 1.5)),
                    0, 19
                ))

                # Completed semester results
                if sem < semester:

                    final_marks = round(
                        float(np.clip(
                            ((g1 + g2) / 2) * 5
                            + rng.normal(0, 8),
                            0, 100
                        )),
                        2
                    )

                # Current semester results not released
                else:
                    final_marks = None

                marks_records.append((
                    student_id,
                    subject_id,
                    g1,
                    g2,
                    final_marks
                ))

        # Current semester attendance
        current_subjects = subject_map[
            (department_id, semester)
        ]

        attendance_probability = rng.uniform(0.5, 0.98)

        for subject_id in current_subjects:

            for attendance_date in attendance_dates:

                status = (
                    "Present"
                    if rng.random() < attendance_probability
                    else "Absent"
                )

                attendance_records.append((
                    student_id,
                    subject_id,
                    attendance_date,
                    status
                ))

        # Generate one feedback comment per student
        feedback_subject = int(
            rng.choice(current_subjects)
        )

        comment = str(rng.choice(feedback_samples))

        feedback_records.append((
            student_id,
            feedback_subject,
            comment
        ))
        
        # Analyse feedback and insert all records
        
            # Predict sentiment using saved NLP model
    cleaned_comments = [
        re.sub(r"\s+", " ", record[2].lower().strip())
        for record in feedback_records
    ]

    predicted_sentiments = sentiment_model.predict(
        cleaned_comments
    )

    final_feedback_records = [
        (*record, str(sentiment))
        for record, sentiment in zip(
            feedback_records,
            predicted_sentiments
        )
    ]

    # Insert marks
    cursor.executemany(
        """
        INSERT INTO marks
        (student_id, subject_id, G1, G2, final_marks)
        VALUES (%s, %s, %s, %s, %s)
        """,
        marks_records
    )

    # Insert attendance
    cursor.executemany(
        """
        INSERT INTO attendance
        (student_id, subject_id, attendance_date, status)
        VALUES (%s, %s, %s, %s)
        """,
        attendance_records
    )

    # Insert analysed feedback
    cursor.executemany(
        """
        INSERT INTO feedback
        (student_id, subject_id, comment, sentiment)
        VALUES (%s, %s, %s, %s)
        """,
        final_feedback_records
    )

    connection.commit()

    print("\nAcademic data generated successfully!")

    print("Subjects:", sum(
        len(ids) for ids in subject_map.values()
    ))

    print("Mark records:", len(marks_records))
    print("Attendance records:", len(attendance_records))
    print("Feedback records:", len(final_feedback_records))

except Exception as error:

    connection.rollback()
    print("Error:", error)

finally:

    cursor.close()
    connection.close()