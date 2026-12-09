"""Password-reset tokens and delivery.

Development alternative: no SMTP is configured, so the reset link is printed to
the terminal running Flask. Replace send_reset_email() with real SMTP later.
"""
import smtplib
from email.message import EmailMessage
from flask import current_app, url_for
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from app.extensions import db
from app.models import User


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")


def make_reset_token(user):
    # Hash fragment makes the token single-use: it dies once the password changes.
    return _serializer().dumps({"id": user.id, "h": user.password_hash[-12:]})


def verify_reset_token(token):
    try:
        data = _serializer().loads(token, max_age=current_app.config["RESET_TOKEN_MAX_AGE"])
    except (BadSignature, SignatureExpired):
        return None
    user = db.session.get(User, data["id"])
    return user if user and user.password_hash[-12:] == data["h"] else None


def send_reset_email(user):
    link = url_for("auth.reset_password", token=make_reset_token(user), _external=True)
    cfg = current_app.config
    if not cfg.get("MAIL_SERVER"):  # development: no SMTP, print the link instead
        current_app.logger.warning("PASSWORD RESET LINK for %s: %s", user.email, link)
        return link
    msg = EmailMessage()
    msg["Subject"], msg["To"] = "Reset your CodeClimb password", user.email
    msg["From"] = cfg.get("MAIL_FROM") or cfg.get("MAIL_USERNAME")
    msg.set_content(f"Open this link to choose a new password (valid for 1 hour):\n{link}\n\nIf you did not ask for this, ignore this email.")
    try:
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=10) as smtp:
            smtp.starttls()
            if cfg.get("MAIL_USERNAME"):
                smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send reset email (link: %s)", link)  # the user still sees the same generic message
    return link
