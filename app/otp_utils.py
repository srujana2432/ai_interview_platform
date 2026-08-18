import random
import datetime

OTP_EXPIRY_MINUTES = 5


def generate_otp() -> str:
    """6-digit numeric OTP."""
    return f"{random.randint(0, 999999):06d}"


def otp_expiry_time() -> datetime.datetime:
    return datetime.datetime.utcnow() + datetime.timedelta(minutes=OTP_EXPIRY_MINUTES)


def is_expired(expires_at: datetime.datetime) -> bool:
    return datetime.datetime.utcnow() > expires_at
