"""Phase 1 data model.

Design notes worth keeping in view:

* ApplicationSimulation is the aggregate root: one user + one job = one
  preparation journey, holding many interview attempts. Without it, retries
  have nowhere to hang.
* JobAnalysis hangs off the job, not the user, so an expensive analysis is paid
  for once and served to everyone practising that posting.
* Resume is versioned, never overwritten — the before/after is the product.
* UsageRecord is append-only; UserSubscription carries the counter that is
  incremented conditionally so two parallel requests cannot both pass a check.
"""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    # Cognito `sub`. The sole join key between our records and the identity
    # provider; never accepted from a client.
    cognito_sub: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(200))
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    resumes: Mapped[list["Resume"]] = relationship(back_populates="user")
    simulations: Mapped[list["ApplicationSimulation"]] = relationship(back_populates="user")
    saved_jobs: Mapped[list["SavedJob"]] = relationship(back_populates="user")
    subscription: Mapped[Optional["UserSubscription"]] = relationship(
        back_populates="user", uselist=False
    )


class ExternalJob(Base, UUIDMixin, TimestampMixin):
    """A job posting fetched from a provider and kept permanently.

    Retaining it means we can analyse it, track interactions against it, and
    keep serving it when the provider is down or over quota.
    """

    __tablename__ = "external_jobs"
    __table_args__ = (
        UniqueConstraint("provider", "external_job_id", name="uq_external_job_provider_id"),
        Index("ix_external_jobs_title_company", "title", "company"),
    )

    provider: Mapped[str] = mapped_column(String(40), default="jsearch", index=True)
    external_job_id: Mapped[str] = mapped_column(String(255), index=True)

    title: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(300))
    company_logo_url: Mapped[Optional[str]] = mapped_column(String(1000))
    description: Mapped[str] = mapped_column(Text)

    location: Mapped[Optional[str]] = mapped_column(String(300))
    city: Mapped[Optional[str]] = mapped_column(String(120))
    country: Mapped[Optional[str]] = mapped_column(String(120))
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False)

    employment_type: Mapped[Optional[str]] = mapped_column(String(40), index=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String(40), index=True)

    salary_min: Mapped[Optional[float]] = mapped_column(Float)
    salary_max: Mapped[Optional[float]] = mapped_column(Float)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(10))
    salary_text: Mapped[Optional[str]] = mapped_column(String(200))

    skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    requirements: Mapped[list[str]] = mapped_column(JSON, default=list)
    benefits: Mapped[list[str]] = mapped_column(JSON, default=list)

    # The real employer link. Powers "Apply on {publisher}".
    source_url: Mapped[Optional[str]] = mapped_column(String(2000))
    publisher: Mapped[Optional[str]] = mapped_column(String(200))

    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    raw: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    analysis: Mapped[Optional["JobAnalysis"]] = relationship(
        back_populates="job", uselist=False
    )


class JobAnalysis(Base, UUIDMixin, TimestampMixin):
    """AI understanding of a posting. One per job, shared across all users."""

    __tablename__ = "job_analyses"
    __table_args__ = (
        UniqueConstraint("job_id", "analyzer_version", name="uq_job_analysis_version"),
    )

    job_id: Mapped[str] = mapped_column(
        ForeignKey("external_jobs.id", ondelete="CASCADE"), index=True
    )
    analyzer_version: Mapped[str] = mapped_column(String(20), default="v1")

    role: Mapped[Optional[str]] = mapped_column(String(200))
    difficulty: Mapped[Optional[str]] = mapped_column(String(40))
    skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    technical_topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    behavioral_topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    interview_structure: Mapped[list[dict]] = mapped_column(JSON, default=list)

    job: Mapped[ExternalJob] = relationship(back_populates="analysis")


class SavedJob(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "saved_jobs"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_saved_job"),)

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("external_jobs.id", ondelete="CASCADE"), index=True
    )

    user: Mapped[User] = relationship(back_populates="saved_jobs")
    job: Mapped[ExternalJob] = relationship()


class JobInteraction(Base, UUIDMixin, TimestampMixin):
    """view / save / apply_clicked. apply_clicked is the strongest intent signal."""

    __tablename__ = "job_interactions"
    __table_args__ = (Index("ix_job_interactions_user_kind", "user_id", "kind"),)

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_id: Mapped[str] = mapped_column(ForeignKey("external_jobs.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(30))


class Resume(Base, UUIDMixin, TimestampMixin):
    """Versioned, never overwritten."""

    __tablename__ = "resumes"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    filename: Mapped[str] = mapped_column(String(400))
    content_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    storage_key: Mapped[Optional[str]] = mapped_column(String(1000))
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    is_indexed: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="resumes")
    analyses: Mapped[list["ResumeAnalysis"]] = relationship(back_populates="resume")


class ApplicationSimulation(Base, UUIDMixin, TimestampMixin):
    """The aggregate root: one user preparing for one job, across many attempts."""

    __tablename__ = "application_simulations"
    __table_args__ = (Index("ix_simulation_user_job", "user_id", "job_id"),)

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[str] = mapped_column(ForeignKey("external_jobs.id", ondelete="CASCADE"))
    resume_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL")
    )

    status: Mapped[str] = mapped_column(String(40), default="started")

    full_name: Mapped[Optional[str]] = mapped_column(String(200))
    email: Mapped[Optional[str]] = mapped_column(String(320))
    contact_number: Mapped[Optional[str]] = mapped_column(String(60))
    location: Mapped[Optional[str]] = mapped_column(String(200))
    years_experience: Mapped[Optional[float]] = mapped_column(Float)
    education: Mapped[Optional[str]] = mapped_column(Text)
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(1000))
    github_url: Mapped[Optional[str]] = mapped_column(String(1000))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(1000))

    user: Mapped[User] = relationship(back_populates="simulations")
    job: Mapped[ExternalJob] = relationship()
    interviews: Mapped[list["InterviewSession"]] = relationship(back_populates="simulation")


class ResumeAnalysis(Base, UUIDMixin, TimestampMixin):
    """Screening outcome. Scores are promoted to columns because we chart them."""

    __tablename__ = "resume_analyses"

    simulation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("application_simulations.id", ondelete="CASCADE"), index=True
    )
    resume_id: Mapped[str] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[str] = mapped_column(ForeignKey("external_jobs.id", ondelete="CASCADE"))

    qualified: Mapped[bool] = mapped_column(Boolean, index=True)
    match_score: Mapped[float] = mapped_column(Float, index=True)
    analyzer_version: Mapped[str] = mapped_column(String(20), default="v1")

    # Full agent output, kept for forward compatibility.
    analysis: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    coaching: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)

    resume: Mapped[Resume] = relationship(back_populates="analyses")


class InterviewSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "interview_sessions"

    simulation_id: Mapped[str] = mapped_column(
        ForeignKey("application_simulations.id", ondelete="CASCADE"), index=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(40), default="created", index=True)
    difficulty: Mapped[Optional[str]] = mapped_column(String(40))

    questions: Mapped[list[dict]] = mapped_column(JSON, default=list)
    criteria: Mapped[list[dict]] = mapped_column(JSON, default=list)

    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # Set when the credit is consumed; cleared if refunded for a zero-turn session.
    credit_consumed: Mapped[bool] = mapped_column(Boolean, default=False)

    simulation: Mapped[ApplicationSimulation] = relationship(back_populates="interviews")
    messages: Mapped[list["InterviewMessage"]] = relationship(back_populates="session")
    evaluation: Mapped[Optional["InterviewEvaluation"]] = relationship(
        back_populates="session", uselist=False
    )


class InterviewMessage(Base, UUIDMixin, TimestampMixin):
    """Transcript. Audio lives in object storage, referenced by key."""

    __tablename__ = "interview_messages"
    __table_args__ = (
        UniqueConstraint("session_id", "turn_index", name="uq_message_turn"),
    )

    session_id: Mapped[str] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True
    )
    turn_index: Mapped[int] = mapped_column(Integer)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    audio_key: Mapped[Optional[str]] = mapped_column(String(1000))
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)

    session: Mapped[InterviewSession] = relationship(back_populates="messages")


class InterviewEvaluation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "interview_evaluations"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True, index=True
    )

    overall_score: Mapped[float] = mapped_column(Float, index=True)
    technical_score: Mapped[Optional[float]] = mapped_column(Float)
    communication_score: Mapped[Optional[float]] = mapped_column(Float)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)
    problem_solving_score: Mapped[Optional[float]] = mapped_column(Float)

    strengths: Mapped[list[str]] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommendation: Mapped[Optional[str]] = mapped_column(Text)
    learning_path: Mapped[list[dict]] = mapped_column(JSON, default=list)
    criterion_scores: Mapped[list[dict]] = mapped_column(JSON, default=list)
    evaluator_version: Mapped[str] = mapped_column(String(20), default="v1")

    session: Mapped[InterviewSession] = relationship(back_populates="evaluation")


class SubscriptionPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "subscription_plans"

    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    price_cents: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(10), default="PHP")
    interval: Mapped[str] = mapped_column(String(20), default="month")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    limits: Mapped[list["PlanFeatureLimit"]] = relationship(back_populates="plan")


class PlanFeatureLimit(Base, UUIDMixin, TimestampMixin):
    """Limits live here, not in code. NULL limit means unlimited."""

    __tablename__ = "plan_feature_limits"
    __table_args__ = (UniqueConstraint("plan_id", "feature", name="uq_plan_feature"),)

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("subscription_plans.id", ondelete="CASCADE"), index=True
    )
    feature: Mapped[str] = mapped_column(String(60))
    limit: Mapped[Optional[int]] = mapped_column(Integer)
    period: Mapped[str] = mapped_column(String(20), default="MONTH")

    plan: Mapped[SubscriptionPlan] = relationship(back_populates="limits")


class UserSubscription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "user_subscriptions"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    plan_id: Mapped[str] = mapped_column(ForeignKey("subscription_plans.id"))
    status: Mapped[str] = mapped_column(String(30), default="active", index=True)
    period_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    cancel_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Counter cache over UsageRecord, incremented conditionally so concurrent
    # requests cannot both pass a free-tier check.
    usage_counters: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)

    user: Mapped[User] = relationship(back_populates="subscription")
    plan: Mapped[SubscriptionPlan] = relationship()


class UsageRecord(Base, UUIDMixin, TimestampMixin):
    """Append-only ledger of feature consumption."""

    __tablename__ = "usage_records"
    __table_args__ = (Index("ix_usage_user_feature", "user_id", "feature"),)

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    feature: Mapped[str] = mapped_column(String(60))
    amount: Mapped[int] = mapped_column(Integer, default=1)
    ref_id: Mapped[Optional[str]] = mapped_column(String(36))


class Payment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("gateway", "gateway_event_id", name="uq_payment_event"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subscription_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("user_subscriptions.id", ondelete="SET NULL")
    )
    gateway: Mapped[str] = mapped_column(String(40))
    gateway_ref: Mapped[Optional[str]] = mapped_column(String(200))
    # Webhook idempotency key: retries are normal, double-activations are not.
    gateway_event_id: Mapped[Optional[str]] = mapped_column(String(200))
    amount_cents: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(10), default="PHP")
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
