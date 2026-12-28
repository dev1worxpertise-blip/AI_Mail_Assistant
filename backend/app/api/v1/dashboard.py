"""Dashboard & Daily Email Briefing routes."""
from collections import Counter
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.briefing_service import generate_daily_briefing_payload
from app.ai.commitment_extractor import get_pending_reply_emails
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Commitment, DailyBriefing, Email, FollowUp, User

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Briefing"])


def _serialize_briefing(b: DailyBriefing) -> dict:
    return {
        "id": b.id,
        "briefing_date": b.briefing_date.isoformat(),
        "headline": b.headline,
        "executive_summary": b.executive_summary,
        "highlights": b.highlights_json,
        "actions": b.actions_json,
        "metrics": b.metrics_json,
        "created_at": b.created_at.isoformat(),
    }


@router.get("/summary")
def get_dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    follow_ups = db.query(FollowUp).filter(FollowUp.user_id == current_user.id).all()
    commitments = db.query(Commitment).filter(Commitment.user_id == current_user.id).all()

    now = datetime.now(timezone.utc)
    inbox = [e for e in emails if e.folder == "inbox" and not e.is_automated]
    important = [e for e in inbox if e.priority in ("critical", "high")]
    pending_responses = get_pending_reply_emails(emails)
    escalations = [e for e in inbox if e.is_escalation]
    open_followups = [f for f in follow_ups if f.status == "open"]
    overdue_followups = [
        f for f in open_followups
        if (f.due_date.replace(tzinfo=timezone.utc) if f.due_date.tzinfo is None else f.due_date) < now
    ]
    open_commitments = [c for c in commitments if c.status in ("open", "in_progress", "overdue")]

    cat_counts = Counter(e.category for e in inbox)
    prio_counts = Counter(e.priority for e in inbox)

    briefing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == current_user.id, DailyBriefing.briefing_date == date.today())
        .first()
    )
    if not briefing:
        payload = generate_daily_briefing_payload(
            user_name=current_user.full_name, emails=emails, follow_ups=follow_ups, commitments=commitments
        )
        briefing = DailyBriefing(
            user_id=current_user.id,
            briefing_date=date.today(),
            headline=payload["headline"],
            executive_summary=payload["executive_summary"],
            highlights_json=payload["highlights"],
            actions_json=payload["actions"],
            metrics_json=payload["metrics"],
        )
        db.add(briefing)
        db.commit()
        db.refresh(briefing)

    return {
        "kpis": {
            "total_emails": len(emails),
            "important_emails": len(important),
            "pending_responses": len(pending_responses),
            "follow_ups_due": len(open_followups),
            "overdue_follow_ups": len(overdue_followups),
            "open_commitments": len(open_commitments),
            "escalations": len(escalations),
        },
        "category_breakdown": [{"name": k.replace("_", " ").title(), "count": v} for k, v in cat_counts.most_common()],
        "priority_breakdown": [{"name": p, "count": prio_counts.get(p, 0)} for p in ("critical", "high", "normal", "low")],
        "briefing": _serialize_briefing(briefing),
        "urgent_emails": [
            {
                "id": e.id,
                "subject": e.subject,
                "sender_name": e.sender_name,
                "priority": e.priority,
                "urgency_score": e.urgency_score,
                "is_escalation": e.is_escalation,
                "ai_summary": e.ai_summary,
                "received_at": e.received_at.isoformat(),
            }
            for e in sorted(inbox, key=lambda x: x.urgency_score, reverse=True)[:5]
        ],
    }


@router.get("/briefing")
def get_daily_briefing(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    briefing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == current_user.id, DailyBriefing.briefing_date == date.today())
        .first()
    )
    if not briefing:
        return regenerate_briefing(current_user=current_user, db=db)
    return _serialize_briefing(briefing)


@router.post("/briefing/regenerate")
def regenerate_briefing(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    follow_ups = db.query(FollowUp).filter(FollowUp.user_id == current_user.id).all()
    commitments = db.query(Commitment).filter(Commitment.user_id == current_user.id).all()

    payload = generate_daily_briefing_payload(
        user_name=current_user.full_name, emails=emails, follow_ups=follow_ups, commitments=commitments
    )
    briefing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == current_user.id, DailyBriefing.briefing_date == date.today())
        .first()
    )
    if briefing:
        briefing.headline = payload["headline"]
        briefing.executive_summary = payload["executive_summary"]
        briefing.highlights_json = payload["highlights"]
        briefing.actions_json = payload["actions"]
        briefing.metrics_json = payload["metrics"]
    else:
        briefing = DailyBriefing(
            user_id=current_user.id,
            briefing_date=date.today(),
            headline=payload["headline"],
            executive_summary=payload["executive_summary"],
            highlights_json=payload["highlights"],
            actions_json=payload["actions"],
            metrics_json=payload["metrics"],
        )
        db.add(briefing)
    db.commit()
    db.refresh(briefing)

    record_audit_event(
        db,
        action="DAILY_BRIEFING_GENERATED",
        resource_type="daily_briefing",
        resource_id=briefing.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
    )
    return _serialize_briefing(briefing)
