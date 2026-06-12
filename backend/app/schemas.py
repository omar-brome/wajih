import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- auth ----------

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str | None = None
    country: str | None = None
    native_language: str | None = None
    target_language: str | None = None
    experience_years: int | None = None
    current_role: str | None = None
    target_role: str | None = None
    target_industries: list[str] | None = None
    target_companies: list[str] | None = None
    cv_uploaded: bool = False
    created_at: datetime


class TokenOut(BaseModel):
    token: str
    user: UserOut


class UserUpdateIn(BaseModel):
    full_name: str | None = None
    country: str | None = None
    native_language: str | None = None
    target_language: str | None = None
    experience_years: int | None = Field(default=None, ge=0, le=60)
    current_role: str | None = None
    target_role: str | None = None
    target_industries: list[str] | None = None
    target_companies: list[str] | None = None
    cv_text: str | None = Field(default=None, max_length=200_000)


# ---------- job descriptions ----------

class JdAnalyzeIn(BaseModel):
    jd_text: str = Field(min_length=80, max_length=50_000)
    company_name: str | None = None
    role_title: str | None = None
    country: str | None = None
    industry: str | None = None


class JdOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_name: str | None = None
    role_title: str | None = None
    jd_text: str
    country: str | None = None
    industry: str | None = None
    is_public: bool
    ai_analysis: dict | None = None
    created_at: datetime


# ---------- sessions ----------

class SessionCreateIn(BaseModel):
    jd_id: uuid.UUID | None = None
    session_type: str = Field(pattern="^(behavioral|technical|mixed|salary_negotiation)$")
    language: str = Field(pattern="^(en|ar|fr)$")
    question_id: uuid.UUID | None = None  # quick single-question practice from the bank


class TurnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    question_text: str
    category: str | None = None
    user_answer: str
    ai_feedback: dict | None = None
    score: int | None = None
    turn_number: int
    answered_at: datetime


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    jd_id: uuid.UUID | None = None
    session_type: str | None = None
    language: str | None = None
    status: str | None = None
    overall_score: int | None = None
    question_set: list | None = None
    debrief: dict | None = None
    started_at: datetime
    ended_at: datetime | None = None


class SessionDetailOut(SessionOut):
    turns: list[TurnOut] = []


class GenerateQuestionsIn(BaseModel):
    count: int = Field(default=10, ge=4, le=12)


class TurnIn(BaseModel):
    question_index: int = Field(ge=0)
    user_answer: str = Field(min_length=1, max_length=20_000)


# ---------- questions ----------

class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    text_en: str
    text_ar: str | None = None
    text_fr: str | None = None
    category: str | None = None
    difficulty: str | None = None
    industries: list[str] | None = None
    companies: list[str] | None = None
    is_mena_specific: bool
    framework: str | None = None


# ---------- salary ----------

class SalaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role_title: str
    industry: str | None = None
    country: str
    experience_band: str | None = None
    currency: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_median: int | None = None
    includes_benefits: str | None = None
    source: str | None = None


class SalaryReportIn(BaseModel):
    role_title: str = Field(min_length=2, max_length=120)
    industry: str | None = None
    country: str = Field(pattern="^[a-z]{2}$")
    experience_band: str = Field(pattern="^(entry|mid|senior|executive)$")
    currency: str = Field(min_length=3, max_length=3)
    salary_min: int = Field(ge=0)
    salary_max: int = Field(ge=0)
    includes_benefits: str | None = None


# ---------- progress ----------

class ProgressOut(BaseModel):
    sessions_done: int
    questions_answered: int
    avg_score: float | None = None
    strongest_category: str | None = None
    weakest_category: str | None = None
    streak_days: int
    last_active: datetime | None = None
    readiness_score: int
    ai_calls_today: int
    ai_calls_limit: int
    recommended_question: QuestionOut | None = None
