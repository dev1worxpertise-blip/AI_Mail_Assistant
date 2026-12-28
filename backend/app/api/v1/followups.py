"""Follow-up Manager routes."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.commitment_extractor import extract_follow_ups_from_emails
from app.ai.llm_gateway import LLMGateway
from app.ai.response_generator import generate_smart_reply
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Email, FollowUp, SystemAIConfig, User, WritingProfile
from app.schemas.api_schemas import FollowUpCreate, FollowUpDraftRequest, FollowUpUpdate

router = APIRouter(prefix="/followups", tags=["Follow-up Manager"])


def _serialize_followup(f: FollowUp) -> dict:
    now = datetime.now(timezone.utc)
    due = f.due_date.replace(tzinfo=timezone.utc) if f.due_date.tzinfo is None else f.due_date
    return {
        "id": f.id,
        "email_id": f.email_id,
        "contact_name": f.contact_name,
        "contact_email": f.contact_email,
        "subject": f.subject,
        "reason": f.reason,
        "due_date": due.isoformat(),
        "is_overdue": f.status == "open" and due < now,
        "status": f.status,
        "priority": f.priority,
        "suggested_draft": f.suggested_draft,
        "notes": f.notes,
    }


@router.get("")
def list_followups(
    status_filter: Optional[str] = None,
    overdue_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(FollowUp).filter(FollowUp.user_id == current_user.id)
    if status_filter:
        q = q.filter(FollowUp.status == status_filter)
    items = [_serialize_followup(f) for f in q.order_by(FollowUp.due_date.asc()).all()]
    if overdue_only:
        items = [i for i in items if i["is_overdue"]]
    return items


@router.post("", status_code=status.HTTP_201_CREATED)
def create_followup(payload: FollowUpCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fu = FollowUp(user_id=current_user.id, **payload.model_dump())
    db.add(fu)
    db.commit()
    db.refresh(fu)
    return _serialize_followup(fu)


@router.patch("/{followup_id}")
def update_followup(
    followup_id: str,
    payload: FollowUpUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fu = db.query(FollowUp).filter(FollowUp.id == followup_id, FollowUp.user_id == current_user.id).first()
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(fu, k, v)
    db.commit()
    db.refresh(fu)
    return _serialize_followup(fu)


@router.post("/{followup_id}/draft")
async def generate_followup_draft(
    followup_id: str,
    payload: FollowUpDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fu = db.query(FollowUp).filter(FollowUp.id == followup_id, FollowUp.user_id == current_user.id).first()
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    profile = (
        db.query(WritingProfile)
        .filter(
            WritingProfile.user_id == current_user.id,
            WritingProfile.id == payload.writing_profile_id if payload.writing_profile_id else WritingProfile.is_default.is_(True),
        )
        .first()
    )
    org_ai = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == current_user.organization_id).first()
    gateway = LLMGateway.from_org_config(org_ai)

    res = await generate_smart_reply(
        llm_gateway=gateway,
        user_name=current_user.full_name,
        sender_name=fu.contact_name,
        sender_email=fu.contact_email,
        subject=fu.subject,
        cleaned_body=f"Follow-up context: {fu.reason}. Subject: {fu.subject}",
        intent="deadline_reminder",
        action_items=[f"Confirm updated status on {fu.subject}"],
        thread_history=[fu.reason],
        tone=payload.tone,
        profile=profile,
        purpose=f"Polite follow-up reminder: {fu.reason}",
    )
    fu.suggested_draft = res.body
    db.commit()
    return {"followup_id": fu.id, "suggested_draft": res.body, "tone": res.tone}


@router.post("/extract")
def extract_followups(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    existing_email_ids = {f.email_id for f in db.query(FollowUp).filter(FollowUp.user_id == current_user.id).all() if f.email_id}
    candidates = extract_follow_ups_from_emails(emails)
    added = 0
    for c in candidates:
        if c["email_id"] in existing_email_ids:
            continue
        db.add(FollowUp(user_id=current_user.id, **c))
        added += 1
    db.commit()
    return {"added_count": added}
