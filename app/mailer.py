"""Sends account emails. Without SMTP settings in .env, the message is printed in the
server window instead, which is enough for testing on your own computer."""

import os
import smtplib
from email.message import EmailMessage


def ready() -> bool:
    """On the live site emails need SMTP settings. On your own computer they're printed in the server window."""
    return bool(os.environ.get("SMTP_HOST")) or not os.environ.get("RENDER")


def send(to: str, subject: str, body: str) -> None:
    host = os.environ.get("SMTP_HOST")
    if not host:
        print(f"\n--- Email to {to} (set SMTP_HOST in .env to send for real) ---\n{subject}\n\n{body}\n---\n", flush=True)
        return
    message = EmailMessage()
    message["From"] = os.environ.get("MAIL_FROM", os.environ.get("SMTP_USER", "no-reply@offerline.app"))
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=20) as smtp:
        smtp.starttls()
        if os.environ.get("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(message)
