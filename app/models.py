import uuid
import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Integer, Text
from sqlalchemy.orm import relationship
import enum

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    otp_codes = relationship("OTPCode", back_populates="user", cascade="all, delete-orphan")


class OTPPurpose(str, enum.Enum):
    REGISTER = "register"
    LOGIN = "login"


class OTPCode(Base):
    __tablename__ = "otp_codes"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    code = Column(String, nullable=False)
    purpose = Column(Enum(OTPPurpose), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="otp_codes")


class ExperienceLevel(str, enum.Enum):
    FRESHER = "fresher"
    JUNIOR = "junior"
    SENIOR = "senior"


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    category = Column(String, nullable=False)
    years_experience = Column(Integer, nullable=False)
    level = Column(Enum(ExperienceLevel), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", backref="profile", uselist=False)


class SkillSource(str, enum.Enum):
    MANUAL = "manual"
    RESUME = "resume"


class SkillProfile(Base):
    __tablename__ = "skill_profiles"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    source = Column(Enum(SkillSource), nullable=False)
    skills_json = Column(Text, nullable=False)  # JSON-encoded list of skill strings
    resume_filename = Column(String, nullable=True)
    resume_url = Column(String, nullable=True)
    resume_summary = Column(Text, nullable=True)  # short AI-generated summary, if from resume
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", backref="skill_profile", uselist=False)


class InterviewStatus(str, enum.Enum):
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class QuestionType(str, enum.Enum):
    VERBAL = "verbal"
    CODING = "coding"
    INTRODUCTION = "introduction"


class AvatarGender(str, enum.Enum):
    BOY = "boy"
    GIRL = "girl"


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    avatar_gender = Column(Enum(AvatarGender), nullable=False)
    status = Column(Enum(InterviewStatus), default=InterviewStatus.CREATED)

    # Snapshot of the profile/skills used for this interview, so later profile
    # edits don't retroactively change a past interview's context.
    category = Column(String, nullable=False)
    level = Column(String, nullable=False)
    skills_snapshot_json = Column(Text, nullable=False)
    resume_summary_snapshot = Column(Text, nullable=True)

    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan")
    feedback = relationship("InterviewFeedback", back_populates="interview", uselist=False, cascade="all, delete-orphan")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    interview_id = Column(String, ForeignKey("interviews.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(Enum(QuestionType), nullable=False)
    order_index = Column(Integer, nullable=False)
    asked_at = Column(DateTime, default=datetime.datetime.utcnow)

    interview = relationship("Interview", back_populates="questions")
    answer = relationship("InterviewAnswer", back_populates="question", uselist=False, cascade="all, delete-orphan")
    code_submission = relationship("CodeSubmission", back_populates="question", uselist=False, cascade="all, delete-orphan")


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id = Column(String, primary_key=True, default=gen_uuid)
    question_id = Column(String, ForeignKey("interview_questions.id"), unique=True, nullable=False)
    transcript_text = Column(Text, nullable=False)
    video_segment_url = Column(String, nullable=True)
    answered_at = Column(DateTime, default=datetime.datetime.utcnow)

    question = relationship("InterviewQuestion", back_populates="answer")


class CodeSubmission(Base):
    __tablename__ = "code_submissions"

    id = Column(String, primary_key=True, default=gen_uuid)
    question_id = Column(String, ForeignKey("interview_questions.id"), unique=True, nullable=False)
    code_text = Column(Text, nullable=False)
    language = Column(String, default="python")
    execution_result = Column(Text, nullable=True)
    ai_review = Column(Text, nullable=True)
    submitted_at = Column(DateTime, default=datetime.datetime.utcnow)

    question = relationship("InterviewQuestion", back_populates="code_submission")


class InterviewFeedback(Base):
    __tablename__ = "interview_feedback"

    id = Column(String, primary_key=True, default=gen_uuid)
    interview_id = Column(String, ForeignKey("interviews.id"), unique=True, nullable=False)
    rating = Column(Integer, nullable=False)  # out of 5
    summary_text = Column(Text, nullable=False)
    strengths = Column(Text, nullable=True)
    improvements = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    interview = relationship("Interview", back_populates="feedback")
