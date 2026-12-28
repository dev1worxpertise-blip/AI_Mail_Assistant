"""Commitment Tracker routes."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.commitment_extractor import extract_commitments_from_emails
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Commitment, Email, User
from app.schemas.api_schemas import CommitmentCreate, CommitmentUpdate

router = APIRouter(prefix="/commitments", tags=["Commitment Tracker"])


def _serialize_commitment(c: Commitment) -> dict:
    return {
        "id": c.id,
        "email_id": c.email_id,
        "title": c.title,
        "direction": c.direction,
        "counterparty_name": c.counterparty_name,
        "counterparty_email": c.counterparty_email,
        "due_date": c.due_date.isoformat() if c.due_date else None,
        "status": c.status,
        "evidence_snippet": c.evidence_snippet,
        "notes": c.notes,
    }


@router.get("")
def list_commitments(
    direction: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Commitment).filter(Commitment.user_id == current_user.id)
    if direction:
        q = q.filter(Commitment.direction == direction)
    if status_filter:
        q = q.filter(Commitment.status == status_filter)
    return [_serialize_commitment(c) for c in q.order_by(Commitment.due_date.asc()).all()]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_commitment(payload: CommitmentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cm = Commitment(user_id=current_user.id, **payload.model_dump())
    db.add(cm)
    db.commit()
    db.refresh(cm)
    return _serialize_commitment(cm)


@router.patch("/{commitment_id}")
def update_commitment(
    commitment_id: str,
    payload: CommitmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cm = db.query(Commitment).filter(Commitment.id == commitment_id, Commitment.user_id == current_user.id).first()
    if not cm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commitment not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cm, k, v)
    db.commit()
    db.refresh(cm)
    return _serialize_commitment(cm)


@router.post("/extract")
def extract_commitments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    existing_titles = {c.title.lower() for c in db.query(Commitment).filter(Commitment.user_id == current_user.id).all()}
    candidates = extract_commitments_from_emails(emails)
    added = 0
    for c in candidates:
        if c["title"].lower() in existing_titles:
            continue
        db.add(Commitment(user_id=current_user.id, **c))
        added += 1
    db.commit()
    return {"added_count": added}
