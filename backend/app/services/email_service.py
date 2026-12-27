"""Email sending."""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

log = logging.getLogger(__name__)

def email_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_pass and settings.smtp_from)

def send_email(to: str, subject: str, body: str) -> bool:
    if not email_configured():
        log.warning("Email not configured; message to %s not sent", to)
        return False
    msg = EmailMessage()
    msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_pass)
            smtp.send_message(msg)
        return True
    except Exception:
        log.exception("Email send failed")
        return False
