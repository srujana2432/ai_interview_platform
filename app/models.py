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
