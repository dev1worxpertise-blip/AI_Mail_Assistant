"""Pydantic v2 request and response schemas."""
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class DemoLoginRequest(BaseModel):
    email: str


class EntraCallbackRequest(BaseModel):
    code: str
    code_verifier: str
    state: Optional[str] = None


class GenerateReplyRequest(BaseModel):
    tone: str = Field(default="professional", description="professional|friendly|assertive|diplomatic|short_and_direct")
    writing_profile_id: Optional[str] = None
    custom_instruction: str = ""
    purpose: str = ""


class DraftUpdateRequest(BaseModel):
    edited_body: str


class DraftFeedbackRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = ""


class DraftSendRequest(BaseModel):
    approved_by_user: bool
    confirmation_token: str
    cc_emails: list[str] = []
    reply_all: bool = False


class SaveOutlookDraftRequest(BaseModel):
    cc_emails: list[str] = []
    reply_all: bool = False


class MarkReadRequest(BaseModel):
    is_read: bool


class WritingProfileCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    description: str = ""
    preferred_tone: str = "professional"
    formality_score: int = Field(default=70, ge=0, le=100)
    conversational_score: int = Field(default=35, ge=0, le=100)
    directness_score: int = Field(default=65, ge=0, le=100)
    greeting_patterns: list[str] = []
    closing_patterns: list[str] = []
    phrases_to_use: list[str] = []
    phrases_to_avoid: list[str] = []
    writing_instructions: str = ""
    is_default: bool = False


class WritingProfileUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    preferred_tone: Optional[str] = None
    formality_score: Optional[int] = Field(default=None, ge=0, le=100)
    conversational_score: Optional[int] = Field(default=None, ge=0, le=100)
    directness_score: Optional[int] = Field(default=None, ge=0, le=100)
    greeting_patterns: Optional[list[str]] = None
    closing_patterns: Optional[list[str]] = None
    phrases_to_use: Optional[list[str]] = None
    phrases_to_avoid: Optional[list[str]] = None
    writing_instructions: Optional[str] = None
    is_default: Optional[bool] = None


class TrainProfileRequest(BaseModel):
    profile_id: Optional[str] = None
    include_samples: bool = True


class PreviewResponseRequest(BaseModel):
    profile_id: Optional[str] = None
    tone: str = "professional"
    sample_prompt: str = (
        "Hi, can you confirm whether the Q1 infrastructure migration checklist "
        "will be signed off by Thursday and share any open budget risks?"
    )
    sender_name: str = "Vikram Nair"


class SampleEmailCreate(BaseModel):
    title: str = "Sample Email"
    raw_content: str = Field(min_length=10)
    profile_id: Optional[str] = None


class SelectSentSamplesRequest(BaseModel):
    email_ids: list[str]
    profile_id: Optional[str] = None


class FollowUpCreate(BaseModel):
    email_id: Optional[str] = None
    contact_name: str
    contact_email: str
    subject: str
    reason: str
    due_date: datetime
    priority: str = "normal"
    notes: str = ""


class FollowUpUpdate(BaseModel):
    status: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = None
    notes: Optional[str] = None


class FollowUpDraftRequest(BaseModel):
    tone: str = "professional"
    writing_profile_id: Optional[str] = None


class CommitmentCreate(BaseModel):
    email_id: Optional[str] = None
    title: str
    direction: str = "made_by_me"
    counterparty_name: str = ""
    counterparty_email: str = ""
    due_date: Optional[datetime] = None
    evidence_snippet: str = ""
    notes: str = ""


class CommitmentUpdate(BaseModel):
    status: Optional[str] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None


class SearchQueryRequest(BaseModel):
    query: str = Field(min_length=2)
    folder: Optional[str] = None
    priority: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(admin|manager|member)$")


class AIConfigUpdateRequest(BaseModel):
    provider: str = Field(pattern="^(local_heuristic|openai|azure_openai|anthropic|ollama)$")
    model_name: str
    endpoint_url: str = ""
    api_key: Optional[str] = None
    clear_api_key: bool = False
    temperature: float = Field(default=0.3, ge=0.0, le=1.0)


class GenericMessage(BaseModel):
    message: str
    data: dict[str, Any] = {}
