from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app import models, schemas
from app.auth_utils import hash_password, verify_password, create_access_token
from app.otp_utils import generate_otp, otp_expiry_time, is_expired
from app.email_utils import send_otp_email

router = APIRouter(prefix="/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
@router.post("/register", response_model=schemas.MessageResponse, status_code=status.HTTP_201_CREATED)
def register(payload: schemas.RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == payload.email).first()

    if existing and existing.is_verified:
        raise HTTPException(status_code=400, detail="An account with this email already exists. Please log in.")

    if existing and not existing.is_verified:
        # User registered before but never verified - update details and resend OTP.
        existing.name = payload.name
        existing.password_hash = hash_password(payload.password)
        user = existing
    else:
        user = models.User(
            name=payload.name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            is_verified=False,
        )
        db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    _issue_and_send_otp(db, user, models.OTPPurpose.REGISTER)

    return {"message": "Registration successful. An OTP has been sent to your email for verification."}


@router.post("/verify-otp", response_model=schemas.TokenResponse)
def verify_registration_otp(payload: schemas.VerifyOTPRequest, db: Session = Depends(get_db)):
    user = _get_user_or_404(db, payload.email)

    otp_record = _get_valid_otp(db, user.id, payload.otp, models.OTPPurpose.REGISTER)
    if not otp_record:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    otp_record.used = True
    user.is_verified = True
    db.commit()

    token = create_access_token({"sub": user.id})
    return schemas.TokenResponse(
        access_token=token, user_id=user.id, name=user.name, email=user.email
    )


# ---------------------------------------------------------------------------
# Resend OTP (works for both register and login purposes)
# ---------------------------------------------------------------------------
@router.post("/resend-otp", response_model=schemas.MessageResponse)
def resend_otp(payload: schemas.ResendOTPRequest, db: Session = Depends(get_db)):
    user = _get_user_or_404(db, payload.email)
    purpose = models.OTPPurpose.REGISTER if payload.purpose == "register" else models.OTPPurpose.LOGIN
    _issue_and_send_otp(db, user, purpose)
    return {"message": "A new OTP has been sent to your email."}


# ---------------------------------------------------------------------------
# Login with email + password
# ---------------------------------------------------------------------------
@router.post("/login", response_model=schemas.TokenResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email with the OTP before logging in.")

    token = create_access_token({"sub": user.id})
    return schemas.TokenResponse(
        access_token=token, user_id=user.id, name=user.name, email=user.email
    )


# ---------------------------------------------------------------------------
# Login via OTP (forgot password path) - step 1: request OTP
# ---------------------------------------------------------------------------
@router.post("/login/otp/request", response_model=schemas.MessageResponse)
def request_login_otp(payload: schemas.OTPLoginRequestRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if not user:
        # Don't reveal whether an account exists, for security.
        return {"message": "If this email is registered, an OTP has been sent."}

    _issue_and_send_otp(db, user, models.OTPPurpose.LOGIN)
    return {"message": "If this email is registered, an OTP has been sent."}


# ---------------------------------------------------------------------------
# Login via OTP - step 2: verify OTP and issue token
# ---------------------------------------------------------------------------
@router.post("/login/otp/verify", response_model=schemas.TokenResponse)
def verify_login_otp(payload: schemas.OTPLoginVerifyRequest, db: Session = Depends(get_db)):
    user = _get_user_or_404(db, payload.email)

    otp_record = _get_valid_otp(db, user.id, payload.otp, models.OTPPurpose.LOGIN)
    if not otp_record:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    otp_record.used = True
    if not user.is_verified:
        user.is_verified = True
    db.commit()

    token = create_access_token({"sub": user.id})
    return schemas.TokenResponse(
        access_token=token, user_id=user.id, name=user.name, email=user.email
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_user_or_404(db: Session, email: str) -> models.User:
    user = db.query(models.User).filter(models.User.email == email.lower()).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found with this email.")
    return user


def _issue_and_send_otp(db: Session, user: models.User, purpose: models.OTPPurpose) -> None:
    code = generate_otp()
    otp_record = models.OTPCode(
        user_id=user.id,
        code=code,
        purpose=purpose,
        expires_at=otp_expiry_time(),
    )
    db.add(otp_record)
    db.commit()
    send_otp_email(user.email, code, purpose.value)


def _get_valid_otp(db: Session, user_id: str, code: str, purpose: models.OTPPurpose):
    otp_record = (
        db.query(models.OTPCode)
        .filter(
            models.OTPCode.user_id == user_id,
            models.OTPCode.purpose == purpose,
            models.OTPCode.used == False,  # noqa: E712
        )
        .order_by(models.OTPCode.created_at.desc())
        .first()
    )
    if not otp_record:
        return None
    if otp_record.code != code:
        return None
    if is_expired(otp_record.expires_at):
        return None
    return otp_record
