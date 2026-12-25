from getpass import getpass

from werkzeug.security import generate_password_hash

from db import get_db_connection


password = getpass("Enter new admin password: ")

confirm_password = getpass("Confirm password: ")


if not password or password != confirm_password:

    raise ValueError("Passwords are empty or do not match.")


if not 12 <= len(password) <= 128:

    raise ValueError("Password must contain 12 to 128 characters.")


connection = get_db_connection()
cursor = connection.cursor()

try:

    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        UPDATE users
        SET password_hash = %s,
            session_version = session_version + 1
        WHERE username = %s AND role = %s
        """,
        (password_hash, "admin", "admin")
    )

    if cursor.rowcount == 1:

        connection.commit()

        print("Admin password updated successfully!")

    else:

        connection.rollback()

        print("Admin account not found.")

except Exception as error:

    connection.rollback()

    print("Error:", error)

finally:

    cursor.close()

    connection.close()