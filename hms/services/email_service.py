from __future__ import annotations

from dataclasses import dataclass

from flask import current_app
from flask_mail import Message

from ..extensions import mail


@dataclass(frozen=True)
class Email:
    to: list[str]
    subject: str
    body: str


def send_email(email: Email) -> None:
    backend = (current_app.config.get("MAIL_BACKEND") or "console").strip().lower()

    if backend == "console":
        print("\n=== HMS EMAIL (console backend) ===")
        print("To:", ", ".join(email.to))
        print("Subject:", email.subject)
        print(email.body)
        print("=== END EMAIL ===\n")
        return

    msg = Message(
        subject=email.subject,
        recipients=email.to,
        body=email.body,
    )
    mail.send(msg)
