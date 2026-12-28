"""Reusable mailbox sync service: pulls Inbox & Sent Items, analyzes intelligence, bootstraps writing style."""
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.ai.briefing_service import generate_daily_briefing_payload
from app.ai.commitment_extractor import extract_commitments_from_emails, extract_follow_ups_from_emails
from app.ai.email_cleaner import clean_email_text
from app.ai.email_intelligence import analyze_email_intelligence
from app.ai.style_analyzer import analyze_writing_style
from app.integrations.email.factory import get_mailbox_provider
from app.integrations.email.token_service import get_valid_graph_token
from app.models.entities import (
    Commitment,
    DailyBriefing,
    Email,
    FollowUp,
    MailboxConnection,
    StyleSampleEmail,
    User,
    WritingProfile,
)


async def sync_user_mailbox(db: Session, user: User, limit_per_folder: int = 50) -> dict:
    """Syncs Inbox and Sent Items for one user, cleans & analyzes new messages, and initializes profile if missing."""
    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    access_token = await get_valid_graph_token(db, conn)

    new_emails: list[Email] = []
    for folder in ("inbox", "sent"):
        items = await provider.list_messages(
            mailbox_address=user.email,
            folder=folder,
            limit=limit_per_folder,
            access_token=access_token or None,
        )
        for pm in items:
            exists = (
                db.query(Email)
                .filter(Email.user_id == user.id, Email.external_id == pm.external_id)
                .first()
            )
            if exists:
                continue
            cleaned = clean_email_text(pm.body_raw, pm.sender_email, pm.subject)
            intel = analyze_email_intelligence(pm.subject, cleaned.cleaned_body, pm.folder, cleaned.is_automated)
            em = Email(
                user_id=user.id,
                external_id=pm.external_id,
                conversation_id=pm.conversation_id,
                folder=pm.folder,
                subject=pm.subject,
                sender_name=pm.sender_name,
                sender_email=pm.sender_email,
                recipients_json=pm.recipients,
                cc_json=pm.cc,
                body_raw=pm.body_raw,
                body_cleaned=cleaned.cleaned_body,
                received_at=pm.received_at,
                is_read=pm.is_read,
                is_automated=cleaned.is_automated,
                priority=intel.priority,
                category=intel.category,
                sentiment=intel.sentiment,
                intent=intel.intent,
                ai_summary=intel.ai_summary,
                urgency_score=intel.urgency_score,
                requires_reply=intel.requires_reply,
                awaiting_response=pm.folder == "sent" and "awaiting" in pm.body_raw.lower(),
                is_escalation=intel.is_escalation,
                action_items_json=intel.action_items,
            )
            db.add(em)
            new_emails.append(em)

    db.flush()

    # Bootstrap Personal Writing Style Profile if the user doesn't have one yet
    has_profile = db.query(WritingProfile).filter(WritingProfile.user_id == user.id).first()
    if not has_profile:
        sent_emails = db.query(Email).filter(Email.user_id == user.id, Email.folder == "sent").all()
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
        report = analyze_writing_style(corpus)
        profile = WritingProfile(
            user_id=user.id,
            name="Executive Default",
            description="Automatically learned from your Exchange Online Sent Items (signatures, quotes & automated mail excluded).",
            is_default=True,
            preferred_tone="professional",
            formality_score=report.formality_score,
            conversational_score=report.conversational_score,
            directness_score=report.directness_score,
            avg_sentence_length=report.avg_sentence_length,
            avg_paragraphs=report.avg_paragraphs,
            greeting_patterns_json=report.greeting_patterns,
            closing_patterns_json=report.closing_patterns,
            frequent_phrases_json=report.frequent_phrases,
            vocabulary_prefs_json=report.vocabulary_prefs,
            phrases_to_use_json=[],
            phrases_to_avoid_json=[],
            writing_instructions="Match my natural cadence from Sent Items and keep next steps concise.",
            style_summary=report.style_summary,
            sample_count=report.analyzed_count,
            last_trained_at=datetime.now(timezone.utc) if report.analyzed_count > 0 else None,
        )
        db.add(profile)
        db.flush()

        for e in sent_emails[:20]:
            if not e.is_automated:
                db.add(
                    StyleSampleEmail(
                        user_id=user.id,
                        profile_id=profile.id,
                        source="sent_mailbox",
                        source_email_id=e.id,
                        title=e.subject,
                        raw_content=e.body_raw,
                        cleaned_content=e.body_cleaned,
                        included_in_training=True,
                    )
                )

    # Extract follow-ups & commitments from newly synced emails
    if new_emails:
        existing_fu_ids = {
            f.email_id for f in db.query(FollowUp).filter(FollowUp.user_id == user.id).all() if f.email_id
        }
        for fi in extract_follow_ups_from_emails(new_emails):
            if fi["email_id"] not in existing_fu_ids:
                db.add(FollowUp(user_id=user.id, **fi))

        existing_cm_titles = {
            c.title.lower() for c in db.query(Commitment).filter(Commitment.user_id == user.id).all()
        }
        for ci in extract_commitments_from_emails(new_emails):
            if ci["title"].lower() not in existing_cm_titles:
                db.add(Commitment(user_id=user.id, **ci))

    db.flush()

    # Refresh today's Daily Briefing
    all_emails = db.query(Email).filter(Email.user_id == user.id).all()
    all_followups = db.query(FollowUp).filter(FollowUp.user_id == user.id).all()
    all_commitments = db.query(Commitment).filter(Commitment.user_id == user.id).all()
    b_payload = generate_daily_briefing_payload(
        user_name=user.full_name,
        emails=all_emails,
        follow_ups=all_followups,
        commitments=all_commitments,
    )
    briefing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == user.id, DailyBriefing.briefing_date == date.today())
        .first()
    )
    if briefing:
        briefing.headline = b_payload["headline"]
        briefing.executive_summary = b_payload["executive_summary"]
        briefing.highlights_json = b_payload["highlights"]
        briefing.actions_json = b_payload["actions"]
        briefing.metrics_json = b_payload["metrics"]
    else:
        db.add(
            DailyBriefing(
                user_id=user.id,
                briefing_date=date.today(),
                headline=b_payload["headline"],
                executive_summary=b_payload["executive_summary"],
                highlights_json=b_payload["highlights"],
                actions_json=b_payload["actions"],
                metrics_json=b_payload["metrics"],
            )
        )

    if conn:
        conn.last_synced_at = datetime.now(timezone.utc)
        conn.status = "connected"

    db.commit()
    return {"provider": provider.provider_name, "new_messages": len(new_emails)}
