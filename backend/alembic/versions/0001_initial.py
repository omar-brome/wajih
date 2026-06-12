"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-06-11

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("full_name", sa.Text()),
        sa.Column("country", sa.Text()),
        sa.Column("native_language", sa.Text()),
        sa.Column("target_language", sa.Text()),
        sa.Column("experience_years", sa.Integer()),
        sa.Column("current_role", sa.Text()),
        sa.Column("target_role", sa.Text()),
        sa.Column("target_industries", postgresql.ARRAY(sa.Text())),
        sa.Column("target_companies", postgresql.ARRAY(sa.Text())),
        sa.Column("cv_text", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "job_descriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("company_name", sa.Text()),
        sa.Column("role_title", sa.Text()),
        sa.Column("jd_text", sa.Text(), nullable=False),
        sa.Column("country", sa.Text()),
        sa.Column("industry", sa.Text()),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("ai_analysis", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("text_en", sa.Text(), nullable=False),
        sa.Column("text_ar", sa.Text()),
        sa.Column("text_fr", sa.Text()),
        sa.Column("category", sa.Text()),
        sa.Column("difficulty", sa.Text()),
        sa.Column("industries", postgresql.ARRAY(sa.Text())),
        sa.Column("companies", postgresql.ARRAY(sa.Text())),
        sa.Column("is_mena_specific", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("framework", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_questions_category_difficulty", "questions", ["category", "difficulty"])

    op.create_table(
        "interview_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("jd_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("job_descriptions.id")),
        sa.Column("session_type", sa.Text()),
        sa.Column("language", sa.Text()),
        sa.Column("status", sa.Text()),
        sa.Column("overall_score", sa.Integer()),
        sa.Column("question_set", postgresql.JSONB()),
        sa.Column("debrief", postgresql.JSONB()),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_interview_sessions_user_id", "interview_sessions", ["user_id"])

    op.create_table(
        "interview_turns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("interview_sessions.id"), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("questions.id")),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("category", sa.Text()),
        sa.Column("user_answer", sa.Text(), nullable=False),
        sa.Column("ai_feedback", postgresql.JSONB()),
        sa.Column("score", sa.Integer()),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_interview_turns_session_id", "interview_turns", ["session_id"])

    op.create_table(
        "salary_data",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("role_title", sa.Text(), nullable=False),
        sa.Column("industry", sa.Text()),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("experience_band", sa.Text()),
        sa.Column("currency", sa.Text()),
        sa.Column("salary_min", sa.Integer()),
        sa.Column("salary_max", sa.Integer()),
        sa.Column("salary_median", sa.Integer()),
        sa.Column("includes_benefits", sa.Text()),
        sa.Column("source", sa.Text()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_salary_lookup", "salary_data", ["country", "role_title", "experience_band"])

    op.create_table(
        "user_progress",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("sessions_done", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("questions_answered", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("avg_score", sa.Numeric(4, 1)),
        sa.Column("strongest_category", sa.Text()),
        sa.Column("weakest_category", sa.Text()),
        sa.Column("streak_days", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_active", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "ai_usage",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("usage_date", sa.Date(), primary_key=True),
        sa.Column("calls", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_usage")
    op.drop_table("user_progress")
    op.drop_index("ix_salary_lookup", table_name="salary_data")
    op.drop_table("salary_data")
    op.drop_index("ix_interview_turns_session_id", table_name="interview_turns")
    op.drop_table("interview_turns")
    op.drop_index("ix_interview_sessions_user_id", table_name="interview_sessions")
    op.drop_table("interview_sessions")
    op.drop_index("ix_questions_category_difficulty", table_name="questions")
    op.drop_table("questions")
    op.drop_table("job_descriptions")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
