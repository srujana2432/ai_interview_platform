"""
Email sending utility.

For local development, if no SMTP credentials are set in the environment,
OTP emails are just printed to the console so you can test the full flow
without configuring a real mail server.

To send real emails, set these env vars (example uses Gmail SMTP with an
App Password, or swap in Resend/SendGrid/SES credentials):

    SMTP_HOST=smtp.gmail.com
    SMTP_PORT=587
    SMTP_USER=youraddress@gmail.com
    SMTP_PASSWORD=your-app-password
    SMTP_FROM=youraddress@gmail.com
"""
import os
import smtplib
from email.mime.text import MIMEText

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER or "no-reply@ai-interview.local")


def send_otp_email(to_email: str, otp: str, purpose: str) -> None:
    subject = "Your AI Interview Platform OTP Code"
    action = "complete your registration" if purpose == "register" else "log in"
    body = (
        f"Hi,\n\nYour OTP code to {action} is: {otp}\n\n"
        f"This code expires in 5 minutes. If you didn't request this, please ignore this email.\n\n"
        f"- AI Interview Platform"
    )

    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        # Local dev fallback: print instead of sending a real email.
        print("=" * 60)
        print(f"[DEV MODE] OTP email to {to_email}")
        print(f"Purpose: {purpose}")
        print(f"OTP CODE: {otp}")
        print("=" * 60)
        return

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SMTP_FROM
    msg["To"] = to_email

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, [to_email], msg.as_string())
