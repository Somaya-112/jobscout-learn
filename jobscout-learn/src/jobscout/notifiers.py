"""GIVEN. Delivery channels. Plain functions, so you can test them without any agent.

Only the HARNESS calls these. The agents can never send anything themselves.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

import requests

from jobscout.config import Settings

log = logging.getLogger(__name__)


def send_email(settings: Settings, subject: str, body: str) -> None:
    # The recipient is always YOU (from config). An LLM never chooses it.
    msg = EmailMessage()
    msg["From"] = msg["To"] = settings.gmail_user
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(settings.gmail_user, settings.gmail_app_password)
        smtp.send_message(msg)


def notify_desktop(title: str, message: str) -> None:
    try:
        from plyer import notification

        notification.notify(title=title, message=message[:200], timeout=10)
    except Exception as exc:  # noqa: BLE001 - best-effort: a failed popup must not crash the run
        log.warning("Desktop notification failed: %s", exc)


def notify_phone(topic: str, title: str, message: str, url: str) -> None:
    try:
        requests.post(
            "https://ntfy.sh/",
            json={"topic": topic, "title": title, "message": message, "click": url},
            timeout=15,
        ).raise_for_status()
    except requests.RequestException as exc:
        log.warning("Phone notification failed: %s", exc)
