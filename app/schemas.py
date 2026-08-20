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


# ---------------------------------------------------------------------------
# Onboarding: Category + Experience
# ---------------------------------------------------------------------------
VALID_CATEGORIES = [
    "python_developer",
    "data_engineer",
    "ai_engineer",
    "backend_developer",
    "fullstack_python_developer",
]


class ProfileRequest(BaseModel):
    category: str = Field(description="One of: " + ", ".join(VALID_CATEGORIES))
    years_experience: int = Field(ge=0, le=50)

    @field_validator("category")
    @classmethod
    def valid_category(cls, v: str) -> str:
        if v not in VALID_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(VALID_CATEGORIES)}")
        return v


class ProfileResponse(BaseModel):
    category: str
    category_label: str
    years_experience: int
    level: str


# ---------------------------------------------------------------------------
# Onboarding: Skills
# ---------------------------------------------------------------------------
class SkillTaxonomyResponse(BaseModel):
    category: str
    sections: dict[str, list[str]]


class ManualSkillsRequest(BaseModel):
    skills: list[str] = Field(min_length=1)


class SkillProfileResponse(BaseModel):
    source: str
    skills: list[str]
    resume_filename: str | None = None
    resume_summary: str | None = None


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------
VALID_DURATIONS = [15, 30, 45]
VALID_AVATARS = ["boy", "girl"]


class CreateInterviewRequest(BaseModel):
    duration_minutes: int
    avatar_gender: str

    @field_validator("duration_minutes")
    @classmethod
    def valid_duration(cls, v: int) -> int:
        if v not in VALID_DURATIONS:
            raise ValueError(f"duration_minutes must be one of: {VALID_DURATIONS}")
        return v

    @field_validator("avatar_gender")
    @classmethod
    def valid_avatar(cls, v: str) -> str:
        if v not in VALID_AVATARS:
            raise ValueError(f"avatar_gender must be one of: {VALID_AVATARS}")
        return v


class QuestionOut(BaseModel):
    question_id: str
    question_text: str
    question_type: str
    order_index: int


class InterviewStateResponse(BaseModel):
    interview_id: str
    status: str
    duration_minutes: int
    avatar_gender: str
    minutes_elapsed: float
    minutes_remaining: float
    current_question: QuestionOut | None = None
    interview_complete: bool = False


class SubmitAnswerRequest(BaseModel):
    question_id: str
    transcript_text: str = Field(min_length=1)


class SubmitCodeRequest(BaseModel):
    question_id: str
    code_text: str = Field(min_length=1)
    language: str = "python"


class TranscriptItem(BaseModel):
    order_index: int
    question_type: str
    question_text: str
    answer_text: str | None
    code_text: str | None = None


class InterviewSummaryResponse(BaseModel):
    interview_id: str
    status: str
    category: str
    level: str
    duration_minutes: int
    transcript: list[TranscriptItem]


class FeedbackResponse(BaseModel):
    interview_id: str
    rating: int
    summary: str
    strengths: str
    improvements: str

class InterviewHistoryItem(BaseModel):
    interview_id: str
    status: str
    category: str
    level: str
    duration_minutes: int
    created_at: str
    rating: int | None = None