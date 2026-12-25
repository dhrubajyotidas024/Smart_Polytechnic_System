import os
import ssl
import smtplib

from pathlib import Path
from dotenv import load_dotenv
from email.message import EmailMessage
from email.utils import formataddr

load_dotenv(Path(__file__).resolve().parent / ".env")


def send_email(recipient, subject, body):

    sender = os.environ["SMTP_EMAIL"]

    password = os.environ["SMTP_APP_PASSWORD"].replace(" ", "")

    host = os.environ["SMTP_HOST"]
    port = int(os.environ["SMTP_PORT"])

    message = EmailMessage()

    message["From"] = formataddr(
        ("Smart Polytechnic - Academic Demo", sender)
    )

    message["To"] = recipient
    message["Subject"] = subject

    message.set_content(body)

    context = ssl.create_default_context()

    with smtplib.SMTP_SSL(
        host,
        port,
        context=context,
        timeout=20
    ) as server:

        server.login(sender, password)

        server.send_message(message)