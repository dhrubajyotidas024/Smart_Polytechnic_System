import csv
import re
import secrets
import unicodedata

from pathlib import Path
from werkzeug.security import generate_password_hash

from db import get_db_connection


# Store demo credentials outside the project folder

CREDENTIALS_FILE = (
    Path.home() / "smart_polytechnic_demo_credentials.csv"
)


def generate_username(full_name, user_id):

    normalized_name = unicodedata.normalize(
        "NFKD",
        full_name
    ).encode(
        "ascii", "ignore"
    ).decode("ascii")

    words = re.findall(
        r"[a-zA-Z0-9]+",
        normalized_name.lower()
    )

    username = ".".join(words)

    if not username:

        username = f"member.{user_id}"

    return username[:80]


def migrate_accounts():

    # Prevent accidental repeated migration

    if CREDENTIALS_FILE.exists():

        raise RuntimeError(
            "Credentials file already exists. "
            "Migration stopped to prevent overwriting."
        )


    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    credentials = []

    file_created = False

    commit_attempted = False

    try:

        # Retrieve all existing usernames

        cursor.execute(
            """
            SELECT username
            FROM users
            """
        )

        reserved_usernames = {
            row["username"].casefold()
            for row in cursor.fetchall()
        }


        # Retrieve existing faculty and student accounts

        cursor.execute(
            """
            SELECT

                u.user_id,

                u.username,

                u.role,

                v.full_name,

                v.institution_id

            FROM users u

            JOIN verified_members v
                ON u.user_id = v.user_id

            WHERE u.role IN ('faculty', 'student')

            ORDER BY u.user_id
            """
        )

        accounts = cursor.fetchall()


        # Select only the original generic demo accounts

        accounts = [
            account for account in accounts

            if re.fullmatch(
                account["role"] + r"\d+",
                account["username"]
            )
        ]


        if not accounts:

            print("No generic accounts found.")

            return


        print("Accounts selected:", len(accounts))

        confirmation = input(
            "Type MIGRATE to continue: "
        ).strip()

        if confirmation != "MIGRATE":

            print("Migration cancelled.")

            return


        generated_passwords = set()


        for account in accounts:

            # Generate name-based username

            base_username = generate_username(
                account["full_name"],
                account["user_id"]
            )

            username = base_username

            suffix = 2


            # Handle duplicate names

            while username.casefold() in reserved_usernames:

                username = f"{base_username}{suffix}"

                suffix += 1


            reserved_usernames.add(
                username.casefold()
            )


            # Generate a unique random password

            password = "Np!" + secrets.token_urlsafe(12)

            while password in generated_passwords:

                password = "Np!" + secrets.token_urlsafe(12)

            generated_passwords.add(password)


            # Hash password before storing in MySQL

            password_hash = generate_password_hash(password)


            # Update the existing user account

            cursor.execute(
                """
                UPDATE users

                SET username = %s,

                    password_hash = %s,

                    session_version = session_version + 1

                WHERE user_id = %s
                AND username = %s
                """,
                (
                    username,
                    password_hash,
                    account["user_id"],
                    account["username"]
                )
            )

            if cursor.rowcount != 1:

                raise RuntimeError(
                    "Unexpected account update result."
                )


            # Prepare private demo credentials

            credentials.append({

                "Full Name": account["full_name"],

                "Role": account["role"],

                "Institution ID": account["institution_id"],

                "Username": username,

                "Password": password

            })


        # Save credentials before committing database changes

        with CREDENTIALS_FILE.open(
            "x",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            file_created = True

            writer = csv.DictWriter(

                file,

                fieldnames=[
                    "Full Name",
                    "Role",
                    "Institution ID",
                    "Username",
                    "Password"
                ]

            )

            writer.writeheader()

            writer.writerows(credentials)


        commit_attempted = True

        connection.commit()


        print("\nAccount migration completed successfully!")

        print("Total accounts updated:", len(credentials))

        print("Credentials saved at:")

        print(CREDENTIALS_FILE)


    except Exception as error:

        connection.rollback()

        if file_created and not commit_attempted:

            CREDENTIALS_FILE.unlink(missing_ok=True)

        elif commit_attempted:

            print(
                "Commit result may be uncertain. "
                "Keep the credentials file and verify "
                "the database before retrying."
            )

        print("Migration failed:", error)


    finally:

        cursor.close()

        connection.close()


if __name__ == "__main__":

    migrate_accounts()