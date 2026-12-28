"""Personal Writing Style Intelligence routes (strictly per-user isolated)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.llm_gateway import LLMGateway
from app.ai.response_generator import generate_smart_reply
from app.ai.style_analyzer import analyze_writing_style
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Email, StyleSampleEmail, SystemAIConfig, User, WritingProfile
from app.schemas.api_schemas import (
    PreviewResponseRequest,
    TrainProfileRequest,
    WritingProfileCreate,
    WritingProfileUpdate,
)

router = APIRouter(prefix="/writing-style", tags=["Personal Writing Style Intelligence"])


def _serialize_profile(p: WritingProfile) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "is_default": p.is_default,
        "preferred_tone": p.preferred_tone,
        "formality_score": p.formality_score,
        "conversational_score": p.conversational_score,
        "directness_score": p.directness_score,
        "diplomatic_score": max(10, min(95, 100 - p.directness_score + 15)),
        "avg_sentence_length": p.avg_sentence_length,
        "avg_paragraphs": p.avg_paragraphs,
        "greeting_patterns": p.greeting_patterns_json,
        "closing_patterns": p.closing_patterns_json,
        "frequent_phrases": p.frequent_phrases_json,
        "vocabulary_prefs": p.vocabulary_prefs_json,
        "phrases_to_use": p.phrases_to_use_json,
        "phrases_to_avoid": p.phrases_to_avoid_json,
        "writing_instructions": p.writing_instructions,
        "style_summary": p.style_summary,
        "sample_count": p.sample_count,
        "last_trained_at": p.last_trained_at.isoformat() if p.last_trained_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _collect_training_corpus(db: Session, user_id: str, include_samples: bool = True) -> list[dict]:
    sent_emails = db.query(Email).filter(Email.user_id == user_id, Email.folder == "sent").all()
    corpus = [
        {
            "id": e.id,
            "title": e.subject,
            "subject": e.subject,
            "sender_email": e.sender_email,
            "body_raw": e.body_raw,
        }
        for e in sent_emails
    ]
    if include_samples:
        samples = (
            db.query(StyleSampleEmail)
            .filter(
                StyleSampleEmail.user_id == user_id,
                StyleSampleEmail.included_in_training.is_(True),
                StyleSampleEmail.source != "sent_mailbox",
            )
            .all()
        )
        for s in samples:
            corpus.append(
                {
                    "id": s.id,
                    "title": s.title,
                    "subject": s.title,
                    "sender_email": "",
                    "body_raw": s.raw_content,
                }
            )
    return corpus


@router.get("/profiles")
def list_profiles(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profiles = (
        db.query(WritingProfile)
        .filter(WritingProfile.user_id == current_user.id)
        .order_by(WritingProfile.is_default.desc(), WritingProfile.created_at.asc())
        .all()
    )
    return [_serialize_profile(p) for p in profiles]


@router.post("/profiles", status_code=status.HTTP_201_CREATED)
def create_profile(
    payload: WritingProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.is_default:
        db.query(WritingProfile).filter(WritingProfile.user_id == current_user.id).update({"is_default": False})

    p = WritingProfile(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        is_default=payload.is_default,
        preferred_tone=payload.preferred_tone,
        formality_score=payload.formality_score,
        conversational_score=payload.conversational_score,
        directness_score=payload.directness_score,
        greeting_patterns_json=payload.greeting_patterns or ["Hi [Name],"],
        closing_patterns_json=payload.closing_patterns or ["Best regards,"],
        phrases_to_use_json=payload.phrases_to_use,
        phrases_to_avoid_json=payload.phrases_to_avoid,
        writing_instructions=payload.writing_instructions,
        style_summary="Custom configured writing profile. Run 'Train My AI' to enrich from Sent Items.",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    record_audit_event(
        db,
        action="WRITING_PROFILE_CREATED",
        resource_type="writing_profile",
        resource_id=p.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
    )
    return _serialize_profile(p)


@router.patch("/profiles/{profile_id}")
def update_profile(
    profile_id: str,
    payload: WritingProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.query(WritingProfile).filter(WritingProfile.id == profile_id, WritingProfile.user_id == current_user.id).first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Writing profile not found.")

    if payload.is_default is True:
        db.query(WritingProfile).filter(WritingProfile.user_id == current_user.id).update({"is_default": False})

    field_map = {
        "name": "name",
        "description": "description",
        "preferred_tone": "preferred_tone",
        "formality_score": "formality_score",
        "conversational_score": "conversational_score",
        "directness_score": "directness_score",
        "greeting_patterns": "greeting_patterns_json",
        "closing_patterns": "closing_patterns_json",
        "phrases_to_use": "phrases_to_use_json",
        "phrases_to_avoid": "phrases_to_avoid_json",
        "writing_instructions": "writing_instructions",
        "is_default": "is_default",
    }
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(p, field_map[k], v)

    db.commit()
    db.refresh(p)
    record_audit_event(
        db,
        action="WRITING_PROFILE_UPDATED",
        resource_type="writing_profile",
        resource_id=p.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
    )
    return _serialize_profile(p)


@router.delete("/profiles/{profile_id}")
def delete_profile(profile_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(WritingProfile).filter(WritingProfile.id == profile_id, WritingProfile.user_id == current_user.id).first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Writing profile not found.")
    if p.is_default:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Default writing profile cannot be deleted.")
    db.delete(p)
    db.commit()
    return {"status": "deleted"}


@router.post("/analyse-sent")
def analyse_sent_items(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    corpus = _collect_training_corpus(db, current_user.id, include_samples=False)
    report = analyze_writing_style(corpus)
    record_audit_event(
        db,
        action="SENT_STYLE_ANALYSED",
        resource_type="writing_style",
        resource_id=current_user.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"analyzed": report.analyzed_count, "excluded": report.excluded_count},
    )
    return report.__dict__


@router.post("/train")
def train_my_ai(
    payload: TrainProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = None
    if payload.profile_id:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.id == payload.profile_id, WritingProfile.user_id == current_user.id)
            .first()
        )
    else:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.user_id == current_user.id, WritingProfile.is_default.is_(True))
            .first()
        )
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Writing profile not found.")

    corpus = _collect_training_corpus(db, current_user.id, include_samples=payload.include_samples)
    report = analyze_writing_style(corpus)

    profile.formality_score = report.formality_score
    profile.conversational_score = report.conversational_score
    profile.directness_score = report.directness_score
    profile.avg_sentence_length = report.avg_sentence_length
    profile.avg_paragraphs = report.avg_paragraphs
    profile.greeting_patterns_json = report.greeting_patterns
    profile.closing_patterns_json = report.closing_patterns
    profile.frequent_phrases_json = report.frequent_phrases
    profile.vocabulary_prefs_json = report.vocabulary_prefs
    profile.style_summary = report.style_summary
    profile.sample_count = report.analyzed_count
    profile.last_trained_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)

    record_audit_event(
        db,
        action="WRITING_PROFILE_TRAINED",
        resource_type="writing_profile",
        resource_id=profile.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"samples_used": report.analyzed_count, "excluded": report.excluded_count},
    )
    return {"profile": _serialize_profile(profile), "report": report.__dict__}


@router.post("/relearn")
def relearn_writing_style(
    payload: TrainProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return train_my_ai(payload=payload, current_user=current_user, db=db)


@router.post("/preview")
async def preview_generated_response(
    payload: PreviewResponseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = None
    if payload.profile_id:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.id == payload.profile_id, WritingProfile.user_id == current_user.id)
            .first()
        )
    else:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.user_id == current_user.id, WritingProfile.is_default.is_(True))
            .first()
        )

    org_ai = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == current_user.organization_id).first()
    gateway = LLMGateway.from_org_config(org_ai)

    res = await generate_smart_reply(
        llm_gateway=gateway,
        user_name=current_user.full_name,
        sender_name=payload.sender_name,
        sender_email="stakeholder@partner.io",
        subject="Q1 Infrastructure Migration Sign-Off",
        cleaned_body=payload.sample_prompt,
        intent="information_request",
        action_items=["Confirm Thursday sign-off timeline and open budget risks."],
        thread_history=[payload.sample_prompt],
        tone=payload.tone,
        profile=profile,
    )
    return {
        "preview_body": res.body,
        "tone": res.tone,
        "profile_name": profile.name if profile else "Default",
        "engine_used": res.engine_used,
    }
