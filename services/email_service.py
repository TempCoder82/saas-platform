import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def send_email(to_address: str, subject: str, body_html: str) -> None:
    """Send a transactional email via SMTP.

    Raises:
        smtplib.SMTPException: On SMTP-level delivery failure.
        OSError: If the SMTP connection cannot be established.
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.email_from
    msg["To"] = to_address
    msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.sendmail(settings.email_from, [to_address], msg.as_string())

    logger.info("Sent email '%s' to %s", subject, to_address)


def send_welcome_email(to_address: str, full_name: str) -> None:
    subject = f"Welcome to {settings.app_name}!"
    body = f"""
    <h2>Welcome, {full_name}!</h2>
    <p>Your account has been created successfully.</p>
    <p>Log in at <a href="https://app.example.com">app.example.com</a>.</p>
    """
    send_email(to_address, subject, body)


def send_invitation_email(to_address: str, inviter_name: str, invite_link: str) -> None:
    subject = f"You've been invited to join {settings.app_name}"
    body = f"""
    <h2>You're invited!</h2>
    <p>{inviter_name} has invited you to join their team on {settings.app_name}.</p>
    <p><a href="{invite_link}">Accept Invitation</a></p>
    <p>This invitation expires in {settings.invitation_expiry_hours} hours.</p>
    """
    send_email(to_address, subject, body)


def send_password_reset_email(to_address: str, reset_link: str) -> None:
    subject = "Reset your password"
    body = f"""
    <h2>Password Reset Request</h2>
    <p>Click the link below to reset your password. This link expires in 1 hour.</p>
    <p><a href="{reset_link}">Reset Password</a></p>
    <p>If you did not request this, please ignore this email.</p>
    """
    send_email(to_address, subject, body)
