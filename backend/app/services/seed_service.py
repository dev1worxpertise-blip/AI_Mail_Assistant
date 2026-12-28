"""Seeds isolated enterprise demo accounts, mailboxes, style profiles, follow-ups, commitments, and audit logs."""
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.ai.briefing_service import generate_daily_briefing_payload
from app.ai.commitment_extractor import extract_commitments_from_emails, extract_follow_ups_from_emails
from app.ai.email_cleaner import clean_email_text
from app.ai.email_intelligence import analyze_email_intelligence
from app.ai.style_analyzer import analyze_writing_style
from app.core.audit import record_audit_event
from app.core.config import get_settings
from app.integrations.email.mock_provider import build_demo_messages_for_user
from app.models.entities import (
    Commitment,
    DailyBriefing,
    Email,
    FollowUp,
    MailboxConnection,
    Organization,
    StyleSampleEmail,
    SystemAIConfig,
    User,
    WritingProfile,
)


def seed_database_if_empty(db: Session) -> None:
    if db.query(Organization).first():
        return

    settings = get_settings()
    org = Organization(
        name="Worxpertise Enterprise",
        domain="worxpertise.com",
        entra_tenant_id=settings.entra_tenant_id or None,
    )
    db.add(org)
    db.flush()

    db.add(
        SystemAIConfig(
            organization_id=org.id,
            provider=settings.llm_provider,
            model_name=settings.llm_model,
            endpoint_url=settings.llm_endpoint_url,
            temperature=0.3,
        )
    )

    demo_users = [
        User(
            organization_id=org.id,
            email="ananya.sharma@worxpertise.com",
            full_name="Ananya Sharma",
            job_title="VP Operations",
            department="Operations",
            role="admin",
            last_login_at=datetime.now(timezone.utc),
        ),
        User(
            organization_id=org.id,
            email="rahul.mehta@worxpertise.com",
            full_name="Rahul Mehta",
            job_title="Head of Finance",
            department="Finance",
            role="manager",
            last_login_at=datetime.now(timezone.utc),
        ),
    ]
    for u in demo_users:
        db.add(u)
    db.flush()

    for u in demo_users:
        db.add(
            MailboxConnection(
                user_id=u.id,
                provider="mock",
                mailbox_address=u.email,
                last_synced_at=datetime.now(timezone.utc),
                status="connected",
            )
        )

        # Ingest isolated messages
        raw_msgs = build_demo_messages_for_user(u.email)
        created_emails: list[Email] = []
        for pm in raw_msgs:
            cleaned = clean_email_text(pm.body_raw, pm.sender_email, pm.subject)
            intel = analyze_email_intelligence(pm.subject, cleaned.cleaned_body, pm.folder, cleaned.is_automated)
            em = Email(
                user_id=u.id,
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
            created_emails.append(em)
        db.flush()

        # Analyze Sent Items -> Personal Writing Style Profile
        sent_payloads = [
            {
                "id": e.id,
                "title": e.subject,
                "subject": e.subject,
                "sender_email": e.sender_email,
                "body_raw": e.body_raw,
            }
            for e in created_emails
            if e.folder == "sent"
        ]
        report = analyze_writing_style(sent_payloads)

        default_profile = WritingProfile(
            user_id=u.id,
            name="Executive Default",
            description="Automatically learned from your cleaned Sent Items mailbox (signatures, quotes & automated mail excluded).",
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
            phrases_to_use_json=["Going forward", "As a next step"] if u.email.startswith("ananya") else ["Kindly confirm"],
            phrases_to_avoid_json=["Hope this email finds you well", "Per my last email"],
            writing_instructions="Keep paragraphs focused, highlight deadlines explicitly, and end with one clear next step.",
            style_summary=report.style_summary,
            sample_count=report.analyzed_count,
            last_trained_at=datetime.now(timezone.utc),
        )
        db.add(default_profile)
        db.flush()

        if u.email.startswith("ananya"):
            db.add(
                WritingProfile(
                    user_id=u.id,
                    name="Board & External Formal",
                    description="High-formality diplomatic profile for board committees, regulators, and CIO stakeholders.",
                    is_default=False,
                    preferred_tone="diplomatic",
                    formality_score=88,
                    conversational_score=22,
                    directness_score=55,
                    avg_sentence_length=18.2,
                    avg_paragraphs=3.0,
                    greeting_patterns_json=["Dear [Name],"],
                    closing_patterns_json=["Best regards,", "Sincerely,"],
                    frequent_phrases_json=["thank you for", "as a next step", "please let me know"],
                    vocabulary_prefs_json=["governance", "alignment", "timeline", "readiness", "compliance"],
                    phrases_to_use_json=["I appreciate your partnership"],
                    phrases_to_avoid_json=["ASAP", "Just checking in"],
                    writing_instructions="Lead with context and governance alignment before requesting decisions.",
                    style_summary="Executive boardroom style emphasizing diplomacy, clarity, and structured governance language.",
                    sample_count=2,
                    last_trained_at=datetime.now(timezone.utc),
                )
            )

        # Save cleaned Sent Items as initial samples
        for e in created_emails:
            if e.folder == "sent" and not e.is_automated:
                db.add(
                    StyleSampleEmail(
                        user_id=u.id,
                        profile_id=default_profile.id,
                        source="sent_mailbox",
                        source_email_id=e.id,
                        title=e.subject,
                        raw_content=e.body_raw,
                        cleaned_content=e.body_cleaned,
                        included_in_training=True,
                    )
                )

        # Follow-ups
        f_items = extract_follow_ups_from_emails(created_emails)
        created_followups = []
        for fi in f_items:
            fu = FollowUp(user_id=u.id, **fi)
            db.add(fu)
            created_followups.append(fu)

        # Commitments
        c_items = extract_commitments_from_emails(created_emails)
        created_commitments = []
        for ci in c_items:
            cm = Commitment(user_id=u.id, **ci)
            db.add(cm)
            created_commitments.append(cm)
        db.flush()

        # Daily briefing
        brief = generate_daily_briefing_payload(
            user_name=u.full_name,
            emails=created_emails,
            follow_ups=created_followups,
            commitments=created_commitments,
        )
        db.add(
            DailyBriefing(
                user_id=u.id,
                briefing_date=date.today(),
                headline=brief["headline"],
                executive_summary=brief["executive_summary"],
                highlights_json=brief["highlights"],
                actions_json=brief["actions"],
                metrics_json=brief["metrics"],
            )
        )

        record_audit_event(
            db,
            action="MAILBOX_SEEDED",
            resource_type="mailbox_connection",
            resource_id=u.email,
            user_id=u.id,
            organization_id=org.id,
            details={"provider": "mock", "emails_loaded": len(created_emails)},
            commit=False,
        )

    db.commit()
