import random

from db import get_db_connection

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

all_names = sorted({
    f"{first} {last}"
    for first in first_names
    for last in last_names
})

rng = random.Random(42)

connection = get_db_connection()
cursor = connection.cursor()

try:

    cursor.execute(
        """
        SELECT s.student_id, u.username
        FROM students s
        JOIN users u ON s.user_id = u.user_id
        WHERE u.role = 'student'
        AND s.roll_number LIKE 'NP-%'
        ORDER BY u.username
        """
    )

    students = cursor.fetchall()

    expected_usernames = [
        f"student{i:03d}" for i in range(1, 301)
    ]

    if [student[1] for student in students] != expected_usernames:
        raise RuntimeError(
            "Expected 300 synthetic student accounts. "
            "Please verify the existing records."
        )

    student_names = rng.sample(all_names, len(students))

    updates = [
        (name, student[0])
        for student, name in zip(students, student_names)
    ]

    cursor.executemany(
        """
        UPDATE students
        SET full_name = %s
        WHERE student_id = %s
        """,
        updates
    )

    connection.commit()

    print("Student names updated successfully!")
    print("Total students:", len(students))

except Exception as error:

    connection.rollback()
    print("Error:", error)

finally:

    cursor.close()
    connection.close()