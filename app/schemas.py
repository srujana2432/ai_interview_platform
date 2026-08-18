import re
from pydantic import BaseModel, EmailStr, field_validator, Field

GMAIL_REGEX = re.compile(r"^[\w.+-]+@gmail\.com$", re.IGNORECASE)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def only_gmail(cls, v: str) -> str:
        if not GMAIL_REGEX.match(v):
            raise ValueError("Only @gmail.com email addresses are allowed for registration")
        return v.lower()


class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class OTPLoginRequestRequest(BaseModel):
    """Step 1 of OTP-based login (forgot password): user submits their email."""
    email: EmailStr


class OTPLoginVerifyRequest(BaseModel):
    """Step 2 of OTP-based login: user submits the OTP they received."""
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6)


class ResendOTPRequest(BaseModel):
    email: EmailStr
    purpose: str = Field(pattern="^(register|login)$")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    email: str


class MessageResponse(BaseModel):
    message: str
