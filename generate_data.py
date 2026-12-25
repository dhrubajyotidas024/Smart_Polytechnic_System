import random
import os
import pandas as pd

from pathlib import Path
from faker import Faker
from werkzeug.security import generate_password_hash

from db import get_db_connection

fake = Faker("en_IN")
Faker.seed(42)

connection = get_db_connection()
cursor = connection.cursor()

ROOT = Path(__file__).resolve().parent

departments = [
    ("Computer Science and Engineering", "CSE"),
    ("Electrical Engineering", "EE"),
    ("Printing Technology", "PT")
]

# Assamese student names
first_names = [
    "Mayank", "Pranjal", "Manash", "Raktim",
    "Anupam", "Abhinav", "Saurav", "Bikash",
    "Rupam", "Debajit", "Bhaskar", "Arup",
    "Himangshu", "Mridul", "Parag", "Nayan",
    "Ritul", "Anurag", "Chandan", "Abhijit",
    "Priyanka", "Rimjhim", "Anindita", "Bornali",
    "Mayuri", "Jonaki", "Jahnabi", "Nandita",
    "Priyashi", "Sangeeta", "Pallabi", "Rashmi",
    "Trishna", "Pankhuri", "Madhurima", "Nabanita",
    "Himashree", "Rupashree", "Ankita", "Rituparna"
]

last_names = [
    "Deka", "Kalita", "Das", "Bora",
    "Saikia", "Gogoi", "Baruah", "Hazarika",
    "Nath", "Bhuyan", "Phukan", "Chetia",
    "Neog", "Dutta", "Barman", "Mahanta",
    "Sarma", "Choudhury", "Kashyap", "Talukdar"
]

# Generate 300 unique fictional Assamese student names
all_names = sorted({
    f"{first} {last}"
    for first in first_names
    for last in last_names
})

rng = random.Random(42)

student_names = rng.sample(all_names, 300)


def create_user(username, password, role):

    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO users (username, password_hash, role)
        VALUES (%s, %s, %s)
        """,
        (username, password_hash, role)
    )

    return cursor.lastrowid


try:

    # Prevent accidental duplicate data generation
    for table in ["users", "departments", "faculty", "students"]:

        cursor.execute(f"SELECT COUNT(*) FROM {table}")

        if cursor.fetchone()[0] > 0:
            raise RuntimeError(
                f"Table {table} already contains records."
            )

    # Create admin
    create_user(
        "admin",
        os.environ["DEMO_ADMIN_PASSWORD"],
        "admin"
    )

    # Use source dataset distributions for ML compatibility
    source_df = pd.read_csv(
        ROOT / "datasets" / "raw" / "student-mat.csv",
        sep=";"
    )

    student_features = source_df[
        ["failures", "studytime"]
    ].sample(
        n=300,
        replace=True,
        random_state=42
    ).reset_index(drop=True)

    student_count = 0
    faculty_count = 0

    for department_name, department_code in departments:

        # Create department
        cursor.execute(
            """
            INSERT INTO departments
            (department_name, department_code)
            VALUES (%s, %s)
            """,
            (department_name, department_code)
        )

        department_id = cursor.lastrowid

        # Create 5 faculty members per department
        for i in range(5):

            faculty_count += 1

            user_id = create_user(
                f"faculty{faculty_count:03d}",
                os.environ["DEMO_USER_PASSWORD"],
                "faculty"
            )

            cursor.execute(
                """
                INSERT INTO faculty
                (user_id, full_name,
                 department_id, designation)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    user_id,
                    fake.name(),
                    department_id,
                    "Lecturer"
                )
            )

        # Create 100 students per department
        for i in range(100):

            student_count += 1

            user_id = create_user(
                f"student{student_count:03d}",
                os.environ["DEMO_USER_PASSWORD"],
                "student"
            )

            features = student_features.iloc[
                student_count - 1
            ]

            semester = (i % 6) + 1

            cursor.execute(
                """
                INSERT INTO students
                (user_id, roll_number, full_name,
                 department_id, semester,
                 previous_failures, studytime)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    f"NP-{department_code}-{i+1:03d}",
                    student_names[student_count - 1],
                    department_id,
                    semester,
                    int(features["failures"]),
                    int(features["studytime"])
                )
            )

        print(f"{department_code} records generated.")

    connection.commit()

    print("\nSynthetic data generated successfully!")
    print("Admin: 1")
    print("Departments: 3")
    print("Faculty:", faculty_count)
    print("Students:", student_count)

except Exception as error:

    connection.rollback()
    print("Error:", error)

finally:

    cursor.close()
    connection.close()