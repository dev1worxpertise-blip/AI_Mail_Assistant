"""Relational SQLAlchemy 2.0 ORM models (PostgreSQL-compatible + SQLite dev fallback)."""
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    Date,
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
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# Native UUID / JSONB on PostgreSQL (matches 001_initial_schema.sql & RLS), String(36) / JSON on SQLite
IDType = String(36).with_variant(PG_UUID(as_uuid=False), "postgresql")
JSONType = JSON().with_variant(JSONB(), "postgresql")


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    entra_tenant_id: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(IDType, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    job_title: Mapped[str] = mapped_column(String(255), default="")
    department: Mapped[str] = mapped_column(String(128), default="")
    role: Mapped[str] = mapped_column(String(32), default="member")  # admin | manager | member
    entra_oid: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    mailbox: Mapped["MailboxConnection | None"] = relationship(back_populates="user", uselist=False)


class MailboxConnection(Base):
    __tablename__ = "mailbox_connections"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="mock")  # graph | exchange_ews | mock
    mailbox_address: Mapped[str] = mapped_column(String(320), nullable=False)
    encrypted_access_token: Mapped[str] = mapped_column(Text, default="")
    encrypted_refresh_token: Mapped[str] = mapped_column(Text, default="")
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delta_link: Mapped[str] = mapped_column(Text, default="")
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="connected")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="mailbox")


class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (
        UniqueConstraint("user_id", "external_id", name="uq_emails_user_external"),
        Index("idx_emails_user_folder_date", "user_id", "folder", "received_at"),
        Index("idx_emails_user_conv", "user_id", "conversation_id"),
    )

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    conversation_id: Mapped[str] = mapped_column(String(255), nullable=False)
    folder: Mapped[str] = mapped_column(String(32), nullable=False)  # inbox | sent
    subject: Mapped[str] = mapped_column(Text, default="")
    sender_name: Mapped[str] = mapped_column(String(255), default="")
    sender_email: Mapped[str] = mapped_column(String(320), nullable=False)
    recipients_json: Mapped[list] = mapped_column(JSONType, default=list)
    cc_json: Mapped[list] = mapped_column(JSONType, default=list)
    body_raw: Mapped[str] = mapped_column(Text, default="")
    body_cleaned: Mapped[str] = mapped_column(Text, default="")
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    is_automated: Mapped[bool] = mapped_column(Boolean, default=False)
    priority: Mapped[str] = mapped_column(String(16), default="normal")  # critical | high | normal | low
    category: Mapped[str] = mapped_column(String(64), default="general")
    sentiment: Mapped[str] = mapped_column(String(32), default="neutral")
    intent: Mapped[str] = mapped_column(String(64), default="information")
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    urgency_score: Mapped[int] = mapped_column(Integer, default=50)
    requires_reply: Mapped[bool] = mapped_column(Boolean, default=False)
    awaiting_response: Mapped[bool] = mapped_column(Boolean, default=False)
    is_escalation: Mapped[bool] = mapped_column(Boolean, default=False)
    action_items_json: Mapped[list] = mapped_column(JSONType, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class WritingProfile(Base):
    __tablename__ = "writing_profiles"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    preferred_tone: Mapped[str] = mapped_column(String(32), default="professional")
    formality_score: Mapped[int] = mapped_column(Integer, default=70)
    conversational_score: Mapped[int] = mapped_column(Integer, default=35)
    directness_score: Mapped[int] = mapped_column(Integer, default=65)
    avg_sentence_length: Mapped[float] = mapped_column(Float, default=14.5)
    avg_paragraphs: Mapped[float] = mapped_column(Float, default=3.0)
    greeting_patterns_json: Mapped[list] = mapped_column(JSONType, default=list)
    closing_patterns_json: Mapped[list] = mapped_column(JSONType, default=list)
    frequent_phrases_json: Mapped[list] = mapped_column(JSONType, default=list)
    vocabulary_prefs_json: Mapped[list] = mapped_column(JSONType, default=list)
    phrases_to_use_json: Mapped[list] = mapped_column(JSONType, default=list)
    phrases_to_avoid_json: Mapped[list] = mapped_column(JSONType, default=list)
    writing_instructions: Mapped[str] = mapped_column(Text, default="")
    style_summary: Mapped[str] = mapped_column(Text, default="")
    sample_count: Mapped[int] = mapped_column(Integer, default=0)
    last_trained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class StyleSampleEmail(Base):
    __tablename__ = "style_sample_emails"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    profile_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("writing_profiles.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="uploaded")  # sent_mailbox | uploaded | manual
    source_email_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("emails.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_content: Mapped[str] = mapped_column(Text, nullable=False)
    excluded_reason: Mapped[str] = mapped_column(String(128), default="")
    included_in_training: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ResponseDraft(Base):
    __tablename__ = "response_drafts"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email_id: Mapped[str] = mapped_column(IDType, ForeignKey("emails.id", ondelete="CASCADE"), nullable=False)
    writing_profile_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("writing_profiles.id", ondelete="SET NULL"), nullable=True)
    tone: Mapped[str] = mapped_column(String(32), nullable=False)
    purpose: Mapped[str] = mapped_column(String(128), default="")
    generated_body: Mapped[str] = mapped_column(Text, nullable=False)
    edited_body: Mapped[str] = mapped_column(Text, nullable=False)
    pipeline_trace_json: Mapped[list] = mapped_column(JSONType, default=list)
    status: Mapped[str] = mapped_column(String(32), default="draft")  # draft | approved | sent | discarded
    confirmation_token: Mapped[str] = mapped_column(String(64), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ResponseFeedback(Base):
    __tablename__ = "response_feedback"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    draft_id: Mapped[str] = mapped_column(IDType, ForeignKey("response_drafts.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(Text, default="")
    was_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    learned_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class FollowUp(Base):
    __tablename__ = "follow_ups"
    __table_args__ = (Index("idx_followups_user_status_due", "user_id", "status", "due_date"),)

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("emails.id", ondelete="SET NULL"), nullable=True)
    contact_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(320), nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | snoozed | completed
    priority: Mapped[str] = mapped_column(String(16), default="normal")
    suggested_draft: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class Commitment(Base):
    __tablename__ = "commitments"
    __table_args__ = (Index("idx_commitments_user_status_due", "user_id", "status", "due_date"),)

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("emails.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    direction: Mapped[str] = mapped_column(String(32), nullable=False)  # made_by_me | owed_to_me | approval_pending
    counterparty_name: Mapped[str] = mapped_column(String(255), default="")
    counterparty_email: Mapped[str] = mapped_column(String(320), default="")
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | in_progress | completed | overdue
    evidence_snippet: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class DailyBriefing(Base):
    __tablename__ = "daily_briefings"
    __table_args__ = (UniqueConstraint("user_id", "briefing_date", name="uq_briefing_user_date"),)

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    briefing_date: Mapped[date] = mapped_column(Date, nullable=False)
    headline: Mapped[str] = mapped_column(Text, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    highlights_json: Mapped[list] = mapped_column(JSONType, default=list)
    actions_json: Mapped[list] = mapped_column(JSONType, default=list)
    metrics_json: Mapped[dict] = mapped_column(JSONType, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SystemAIConfig(Base):
    __tablename__ = "system_ai_configs"

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(IDType, ForeignKey("organizations.id", ondelete="CASCADE"), unique=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="local_heuristic")
    model_name: Mapped[str] = mapped_column(String(128), default="worxpertise-local-agent-v1")
    endpoint_url: Mapped[str] = mapped_column(String(512), default="")
    encrypted_api_key: Mapped[str] = mapped_column(Text, default="")
    temperature: Mapped[float] = mapped_column(Float, default=0.3)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("idx_audit_org_created", "organization_id", "created_at"),)

    id: Mapped[str] = mapped_column(IDType, primary_key=True, default=_uuid)
    organization_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[str | None] = mapped_column(IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), default="")
    status: Mapped[str] = mapped_column(String(32), default="success")
    details_json: Mapped[dict] = mapped_column(JSONType, default=dict)
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
