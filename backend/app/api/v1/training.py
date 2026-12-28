"""AI Training Centre routes: upload sample emails, select Sent Items, review feedback."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.email_cleaner import clean_email_text
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Email, ResponseFeedback, StyleSampleEmail, User
from app.schemas.api_schemas import SampleEmailCreate, SelectSentSamplesRequest

router = APIRouter(prefix="/training", tags=["AI Training Centre"])


def _serialize_sample(s: StyleSampleEmail) -> dict:
    return {
        "id": s.id,
        "profile_id": s.profile_id,
        "source": s.source,
        "source_email_id": s.source_email_id,
        "title": s.title,
        "raw_content": s.raw_content,
        "cleaned_content": s.cleaned_content,
        "excluded_reason": s.excluded_reason,
        "included_in_training": s.included_in_training,
        "created_at": s.created_at.isoformat(),
    }


@router.get("/samples")
def list_samples(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    samples = (
        db.query(StyleSampleEmail)
        .filter(StyleSampleEmail.user_id == current_user.id)
        .order_by(StyleSampleEmail.created_at.desc())
        .all()
    )
    return [_serialize_sample(s) for s in samples]


@router.post("/samples", status_code=status.HTTP_201_CREATED)
def add_sample_email(
    payload: SampleEmailCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned = clean_email_text(payload.raw_content, subject=payload.title)
    sample = StyleSampleEmail(
        user_id=current_user.id,
        profile_id=payload.profile_id,
        source="manual",
        title=payload.title,
        raw_content=payload.raw_content,
        cleaned_content=cleaned.cleaned_body,
        excluded_reason=cleaned.excluded_reason,
        included_in_training=not cleaned.is_automated,
    )
    db.add(sample)
    db.commit()
    db.refresh(sample)
    record_audit_event(
        db,
        action="TRAINING_SAMPLE_ADDED",
        resource_type="style_sample",
        resource_id=sample.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
    )
    return _serialize_sample(sample)


@router.post("/samples/upload", status_code=status.HTTP_201_CREATED)
async def upload_sample_file(
    file: UploadFile = File(...),
    profile_id: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith((".txt", ".eml", ".md")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload .txt, .eml, or .md files only.")
    raw_bytes = await file.read()
    content = raw_bytes.decode("utf-8", errors="replace").strip()
    if len(content) < 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file appears empty.")
    cleaned = clean_email_text(content, subject=file.filename)
    sample = StyleSampleEmail(
        user_id=current_user.id,
        profile_id=profile_id,
        source="uploaded",
        title=file.filename,
        raw_content=content,
        cleaned_content=cleaned.cleaned_body,
        excluded_reason=cleaned.excluded_reason,
        included_in_training=not cleaned.is_automated,
    )
    db.add(sample)
    db.commit()
    db.refresh(sample)
    return _serialize_sample(sample)


@router.post("/samples/from-sent")
def select_sent_as_samples(
    payload: SelectSentSamplesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    added = []
    for eid in payload.email_ids:
        email = db.query(Email).filter(Email.id == eid, Email.user_id == current_user.id, Email.folder == "sent").first()
        if not email:
            continue
        existing = (
            db.query(StyleSampleEmail)
            .filter(StyleSampleEmail.user_id == current_user.id, StyleSampleEmail.source_email_id == email.id)
            .first()
        )
        if existing:
            continue
        cleaned = clean_email_text(email.body_raw, email.sender_email, email.subject)
        sample = StyleSampleEmail(
            user_id=current_user.id,
            profile_id=payload.profile_id,
            source="sent_mailbox",
            source_email_id=email.id,
            title=email.subject,
            raw_content=email.body_raw,
            cleaned_content=cleaned.cleaned_body,
            excluded_reason=cleaned.excluded_reason,
            included_in_training=not cleaned.is_automated,
        )
        db.add(sample)
        added.append(sample)
    db.commit()
    return {"added_count": len(added), "samples": [_serialize_sample(s) for s in added]}


@router.delete("/samples/{sample_id}")
def delete_sample(sample_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(StyleSampleEmail).filter(StyleSampleEmail.id == sample_id, StyleSampleEmail.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sample not found.")
    db.delete(s)
    db.commit()
    return {"status": "deleted"}


@router.get("/feedback")
def list_feedback(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(ResponseFeedback)
        .filter(ResponseFeedback.user_id == current_user.id)
        .order_by(ResponseFeedback.created_at.desc())
        .all()
    )
    return [
        {
            "id": f.id,
            "draft_id": f.draft_id,
            "rating": f.rating,
            "comment": f.comment,
            "was_edited": f.was_edited,
            "learned_notes": f.learned_notes,
            "created_at": f.created_at.isoformat(),
        }
        for f in items
    ]
