"""Smart Inbox, Email Intelligence, Sync & 8-Step Smart Response routes (with explicit send approval)."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.ai.email_cleaner import clean_email_text
from app.ai.email_intelligence import analyze_email_intelligence
from app.ai.llm_gateway import LLMGateway
from app.ai.response_generator import generate_smart_reply
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import generate_confirmation_token, get_current_user
from app.integrations.email.factory import get_mailbox_provider
from app.integrations.email.token_service import get_valid_graph_token
from app.services.graph_sync_service import sync_user_mailbox
from app.models.entities import (
    Commitment,
    Email,
    FollowUp,
    MailboxConnection,
    ResponseDraft,
    ResponseFeedback,
    SystemAIConfig,
    User,
    WritingProfile,
)
from app.schemas.api_schemas import (
    DraftFeedbackRequest,
    DraftSendRequest,
    DraftUpdateRequest,
    GenerateReplyRequest,
    MarkReadRequest,
    SaveOutlookDraftRequest,
)

router = APIRouter(prefix="/mail", tags=["Smart Inbox & Response"])


def _serialize_email_summary(e: Email) -> dict:
    return {
        "id": e.id,
        "conversation_id": e.conversation_id,
        "folder": e.folder,
        "subject": e.subject,
        "sender_name": e.sender_name,
        "sender_email": e.sender_email,
        "recipients": e.recipients_json,
        "cc": e.cc_json or [],
        "received_at": e.received_at.isoformat(),
        "is_read": e.is_read,
        "is_automated": e.is_automated,
        "priority": e.priority,
        "category": e.category,
        "sentiment": e.sentiment,
        "intent": e.intent,
        "urgency_score": e.urgency_score,
        "ai_summary": e.ai_summary,
        "requires_reply": e.requires_reply,
        "awaiting_response": e.awaiting_response,
        "is_escalation": e.is_escalation,
        "action_items": e.action_items_json,
    }


def _serialize_draft(d: ResponseDraft) -> dict:
    return {
        "id": d.id,
        "email_id": d.email_id,
        "writing_profile_id": d.writing_profile_id,
        "tone": d.tone,
        "purpose": d.purpose,
        "generated_body": d.generated_body,
        "edited_body": d.edited_body,
        "pipeline_trace": d.pipeline_trace_json,
        "status": d.status,
        "confirmation_token": d.confirmation_token,
        "approved_at": d.approved_at.isoformat() if d.approved_at else None,
        "sent_at": d.sent_at.isoformat() if d.sent_at else None,
        "created_at": d.created_at.isoformat(),
    }


@router.get("/messages")
def list_messages(
    folder: str = Query(default="inbox", pattern="^(inbox|sent|all)$"),
    priority: Optional[str] = None,
    unread_only: bool = False,
    escalations_only: bool = False,
    hide_automated: bool = False,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Email).filter(Email.user_id == current_user.id)
    if folder != "all":
        q = q.filter(Email.folder == folder)
    if priority:
        q = q.filter(Email.priority == priority)
    if unread_only:
        q = q.filter(Email.is_read.is_(False))
    if escalations_only:
        q = q.filter(Email.is_escalation.is_(True))
    if hide_automated:
        q = q.filter(Email.is_automated.is_(False))

    items = q.order_by(Email.received_at.desc()).all()
    if search:
        s = search.lower().strip()
        items = [
            e for e in items
            if s in e.subject.lower() or s in e.sender_name.lower() or s in e.body_cleaned.lower()
        ]
    return [_serialize_email_summary(e) for e in items]


@router.get("/messages/{email_id}")
def get_message_detail(email_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found in your mailbox.")

    if not email.is_read and email.folder == "inbox":
        email.is_read = True
        db.commit()

    thread = (
        db.query(Email)
        .filter(Email.user_id == current_user.id, Email.conversation_id == email.conversation_id)
        .order_by(Email.received_at.asc())
        .all()
    )
    cleaned_meta = clean_email_text(email.body_raw, email.sender_email, email.subject)
    commitments = db.query(Commitment).filter(Commitment.user_id == current_user.id, Commitment.email_id == email.id).all()
    followups = db.query(FollowUp).filter(FollowUp.user_id == current_user.id, FollowUp.email_id == email.id).all()
    drafts = (
        db.query(ResponseDraft)
        .filter(ResponseDraft.user_id == current_user.id, ResponseDraft.email_id == email.id)
        .order_by(ResponseDraft.created_at.desc())
        .all()
    )

    data = _serialize_email_summary(email)
    data.update(
        {
            "body_raw": email.body_raw,
            "body_cleaned": email.body_cleaned,
            "stripped_sections": cleaned_meta.stripped_sections,
            "thread": [_serialize_email_summary(t) | {"body_cleaned": t.body_cleaned} for t in thread],
            "linked_commitments": [
                {"id": c.id, "title": c.title, "direction": c.direction, "status": c.status, "due_date": c.due_date.isoformat() if c.due_date else None}
                for c in commitments
            ],
            "linked_follow_ups": [
                {"id": f.id, "reason": f.reason, "status": f.status, "due_date": f.due_date.isoformat()}
                for f in followups
            ],
            "drafts": [_serialize_draft(d) for d in drafts],
        }
    )
    return data


@router.post("/messages/{email_id}/analyze")
def reanalyze_message(email_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")

    cleaned = clean_email_text(email.body_raw, email.sender_email, email.subject)
    intel = analyze_email_intelligence(email.subject, cleaned.cleaned_body, email.folder, cleaned.is_automated)
    email.body_cleaned = cleaned.cleaned_body
    email.is_automated = cleaned.is_automated
    email.priority = intel.priority
    email.category = intel.category
    email.sentiment = intel.sentiment
    email.intent = intel.intent
    email.ai_summary = intel.ai_summary
    email.urgency_score = intel.urgency_score
    email.requires_reply = intel.requires_reply
    email.is_escalation = intel.is_escalation
    email.action_items_json = intel.action_items
    db.commit()
    return _serialize_email_summary(email)


@router.post("/reanalyze-all")
def reanalyze_all_messages(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Re-cleans all synced messages, updates promo/automated flags, refreshes follow-ups, commitments & briefing."""
    from datetime import date

    from app.ai.briefing_service import generate_daily_briefing_payload
    from app.ai.commitment_extractor import extract_commitments_from_emails, extract_follow_ups_from_emails
    from app.models.entities import DailyBriefing

    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    newly_automated = 0
    for email in emails:
        cleaned = clean_email_text(email.body_raw, email.sender_email, email.subject)
        intel = analyze_email_intelligence(email.subject, cleaned.cleaned_body, email.folder, cleaned.is_automated)
        if cleaned.is_automated and not email.is_automated:
            newly_automated += 1
        email.body_cleaned = cleaned.cleaned_body
        email.is_automated = cleaned.is_automated
        email.priority = intel.priority
        email.category = intel.category
        email.sentiment = intel.sentiment
        email.intent = intel.intent
        email.ai_summary = intel.ai_summary
        email.urgency_score = intel.urgency_score
        email.requires_reply = intel.requires_reply
        email.is_escalation = intel.is_escalation
        email.action_items_json = intel.action_items
    db.flush()

    # Remove stale open follow-ups pointing at automated/promotional emails
    auto_ids = {e.id for e in emails if e.is_automated}
    removed_stale = 0
    for fu in db.query(FollowUp).filter(FollowUp.user_id == current_user.id, FollowUp.status == "open").all():
        if fu.email_id in auto_ids:
            db.delete(fu)
            removed_stale += 1
    db.flush()

    # Extract newly detected follow-ups & commitments
    existing_fu_ids = {f.email_id for f in db.query(FollowUp).filter(FollowUp.user_id == current_user.id).all() if f.email_id}
    added_followups = 0
    for fi in extract_follow_ups_from_emails(emails):
        if fi["email_id"] not in existing_fu_ids:
            db.add(FollowUp(user_id=current_user.id, **fi))
            added_followups += 1

    existing_cm_titles = {c.title.lower() for c in db.query(Commitment).filter(Commitment.user_id == current_user.id).all()}
    added_commitments = 0
    for ci in extract_commitments_from_emails(emails):
        if ci["title"].lower() not in existing_cm_titles:
            db.add(Commitment(user_id=current_user.id, **ci))
            added_commitments += 1
    db.flush()

    all_followups = db.query(FollowUp).filter(FollowUp.user_id == current_user.id).all()
    all_commitments = db.query(Commitment).filter(Commitment.user_id == current_user.id).all()
    b_payload = generate_daily_briefing_payload(
        user_name=current_user.full_name, emails=emails, follow_ups=all_followups, commitments=all_commitments
    )
    briefing = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.user_id == current_user.id, DailyBriefing.briefing_date == date.today())
        .first()
    )
    if briefing:
        briefing.headline = b_payload["headline"]
        briefing.executive_summary = b_payload["executive_summary"]
        briefing.highlights_json = b_payload["highlights"]
        briefing.actions_json = b_payload["actions"]
        briefing.metrics_json = b_payload["metrics"]
    db.commit()

    record_audit_event(
        db,
        action="MAILBOX_REANALYZED",
        resource_type="mailbox_connection",
        resource_id=current_user.email,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={
            "total": len(emails),
            "newly_automated": newly_automated,
            "removed_stale_followups": removed_stale,
            "added_followups": added_followups,
            "added_commitments": added_commitments,
        },
    )
    return {
        "status": "ok",
        "total_emails": len(emails),
        "newly_automated_or_promo": newly_automated,
        "removed_stale_followups": removed_stale,
        "added_followups": added_followups,
        "added_commitments": added_commitments,
    }


@router.post("/sync")
async def sync_mailbox(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        result = await sync_user_mailbox(db, current_user, limit_per_folder=50)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Mailbox sync error: {exc}") from exc

    record_audit_event(
        db,
        action="MAILBOX_SYNC",
        resource_type="mailbox_connection",
        resource_id=current_user.email,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details=result,
    )
    return {"status": "ok", **result}


@router.post("/messages/{email_id}/generate-reply")
async def generate_reply(
    email_id: str,
    payload: GenerateReplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")

    profile = None
    if payload.writing_profile_id:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.id == payload.writing_profile_id, WritingProfile.user_id == current_user.id)
            .first()
        )
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Writing profile not found.")
    else:
        profile = (
            db.query(WritingProfile)
            .filter(WritingProfile.user_id == current_user.id, WritingProfile.is_default.is_(True))
            .first()
        )

    thread_msgs = (
        db.query(Email)
        .filter(Email.user_id == current_user.id, Email.conversation_id == email.conversation_id)
        .order_by(Email.received_at.asc())
        .all()
    )
    org_ai = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == current_user.organization_id).first()
    gateway = LLMGateway.from_org_config(org_ai)

    result = await generate_smart_reply(
        llm_gateway=gateway,
        user_name=current_user.full_name,
        sender_name=email.sender_name,
        sender_email=email.sender_email,
        subject=email.subject,
        cleaned_body=email.body_cleaned,
        intent=email.intent,
        action_items=email.action_items_json or [],
        thread_history=[m.body_cleaned for m in thread_msgs],
        tone=payload.tone,
        profile=profile,
        custom_instruction=payload.custom_instruction,
        purpose=payload.purpose,
    )

    draft = ResponseDraft(
        user_id=current_user.id,
        email_id=email.id,
        writing_profile_id=profile.id if profile else None,
        tone=result.tone,
        purpose=result.purpose,
        generated_body=result.body,
        edited_body=result.body,
        pipeline_trace_json=result.pipeline_trace,
        status="draft",
        confirmation_token=generate_confirmation_token(),
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)

    record_audit_event(
        db,
        action="SMART_REPLY_GENERATED",
        resource_type="response_draft",
        resource_id=draft.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"email_id": email.id, "tone": result.tone, "engine": result.engine_used},
    )
    return _serialize_draft(draft) | {"engine_used": result.engine_used}


@router.get("/drafts")
def list_drafts(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    drafts = (
        db.query(ResponseDraft)
        .filter(ResponseDraft.user_id == current_user.id)
        .order_by(ResponseDraft.created_at.desc())
        .all()
    )
    return [_serialize_draft(d) for d in drafts]


@router.patch("/drafts/{draft_id}")
def update_draft(
    draft_id: str,
    payload: DraftUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ResponseDraft).filter(ResponseDraft.id == draft_id, ResponseDraft.user_id == current_user.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found.")
    if draft.status == "sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sent drafts cannot be modified.")
    draft.edited_body = payload.edited_body
    # Rotate confirmation token whenever edited so user must re-approve latest content
    draft.confirmation_token = generate_confirmation_token()
    db.commit()
    db.refresh(draft)
    return _serialize_draft(draft)


@router.post("/drafts/{draft_id}/feedback")
def submit_draft_feedback(
    draft_id: str,
    payload: DraftFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    draft = db.query(ResponseDraft).filter(ResponseDraft.id == draft_id, ResponseDraft.user_id == current_user.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found.")

    was_edited = draft.edited_body.strip() != draft.generated_body.strip()
    learned_notes = (
        "Captured phrasing adjustments from user edit for next style relearn."
        if was_edited
        else "Draft aligned with user writing style preferences."
    )
    fb = ResponseFeedback(
        user_id=current_user.id,
        draft_id=draft.id,
        rating=payload.rating,
        comment=payload.comment,
        was_edited=was_edited,
        learned_notes=learned_notes,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    record_audit_event(
        db,
        action="RESPONSE_FEEDBACK_SUBMITTED",
        resource_type="response_feedback",
        resource_id=fb.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"rating": payload.rating, "was_edited": was_edited},
    )
    return {
        "id": fb.id,
        "rating": fb.rating,
        "comment": fb.comment,
        "was_edited": fb.was_edited,
        "learned_notes": fb.learned_notes,
    }


@router.post("/drafts/{draft_id}/send")
async def send_approved_draft(
    draft_id: str,
    payload: DraftSendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explicit human-in-the-loop send gate. Rejects unapproved or stale-token send requests."""
    if not payload.approved_by_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user approval (approved_by_user=true) is mandatory before sending any email.",
        )

    draft = db.query(ResponseDraft).filter(ResponseDraft.id == draft_id, ResponseDraft.user_id == current_user.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found.")
    if draft.status == "sent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This draft has already been sent.")
    if payload.confirmation_token != draft.confirmation_token:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft was modified since approval token was issued. Please review and approve again.",
        )

    email = db.query(Email).filter(Email.id == draft.email_id, Email.user_id == current_user.id).first()
    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    token = await get_valid_graph_token(db, conn)

    reply_subject = email.subject if email.subject.lower().startswith("re:") else f"Re: {email.subject}"
    clean_cc = [c.strip() for c in payload.cc_emails if c.strip()]
    send_res = await provider.send_approved_message(
        mailbox_address=current_user.email,
        to_email=email.sender_email,
        subject=reply_subject,
        body_text=draft.edited_body,
        reply_to_external_id=email.external_id,
        cc_emails=clean_cc,
        reply_all=payload.reply_all,
        access_token=token or None,
    )

    now = datetime.now(timezone.utc)
    draft.status = "sent"
    draft.approved_at = now
    draft.sent_at = now
    email.requires_reply = False

    # Record sent copy locally for immediate thread continuity
    db.add(
        Email(
            user_id=current_user.id,
            external_id=f"sent-draft-{draft.id}",
            conversation_id=email.conversation_id,
            folder="sent",
            subject=reply_subject,
            sender_name=current_user.full_name,
            sender_email=current_user.email,
            recipients_json=[{"name": email.sender_name, "email": email.sender_email}],
            cc_json=[{"name": "", "email": addr} for addr in clean_cc],
            body_raw=draft.edited_body,
            body_cleaned=draft.edited_body,
            received_at=now,
            is_read=True,
            priority="normal",
            category=email.category,
            sentiment="neutral",
            intent="reply_sent",
            ai_summary=f"Approved reply sent to {email.sender_name or email.sender_email}.",
            urgency_score=20,
        )
    )
    db.commit()

    record_audit_event(
        db,
        action="EMAIL_SENT_APPROVED",
        resource_type="response_draft",
        resource_id=draft.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={
            "to": email.sender_email,
            "cc": clean_cc,
            "reply_all": payload.reply_all,
            "subject": reply_subject,
            "provider": provider.provider_name,
        },
    )
    return {"status": "sent", "draft_id": draft.id, "delivery": send_res}


@router.patch("/messages/{email_id}/read")
async def set_message_read_status(
    email_id: str,
    payload: MarkReadRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marks an email read/unread locally and syncs directly back to Exchange Online via Graph."""
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")

    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    token = await get_valid_graph_token(db, conn)

    sync_res = {"status": "local_only"}
    if not email.external_id.startswith("sent-draft-"):
        try:
            sync_res = await provider.set_read_status(
                external_id=email.external_id,
                is_read=payload.is_read,
                access_token=token or None,
            )
        except Exception as exc:
            sync_res = {"status": "sync_warning", "detail": str(exc)}

    email.is_read = payload.is_read
    db.commit()
    return {"id": email.id, "is_read": email.is_read, "sync": sync_res}


@router.get("/messages/{email_id}/attachments")
async def get_message_attachments(
    email_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lists non-inline file attachments from Exchange Online via Microsoft Graph."""
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")

    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    token = await get_valid_graph_token(db, conn)

    try:
        items = await provider.list_attachments(external_id=email.external_id, access_token=token or None)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Unable to fetch attachments from {provider.provider_name}: {exc}",
        ) from exc
    return {"email_id": email.id, "attachments": items}


@router.get("/messages/{email_id}/attachments/{attachment_id}/download")
async def download_message_attachment(
    email_id: str,
    attachment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Streams an attachment securely through the authenticated backend."""
    email = db.query(Email).filter(Email.id == email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found.")

    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    token = await get_valid_graph_token(db, conn)

    try:
        content, filename, content_type = await provider.download_attachment(
            external_id=email.external_id,
            attachment_id=attachment_id,
            access_token=token or None,
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Attachment download failed: {exc}") from exc

    safe_name = filename.replace('"', "").replace("\r", "").replace("\n", "")
    return Response(
        content=content,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@router.post("/drafts/{draft_id}/save-to-outlook")
async def save_draft_to_outlook(
    draft_id: str,
    payload: SaveOutlookDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Saves an edited AI reply directly into the user's Outlook Drafts folder via Microsoft Graph."""
    draft = db.query(ResponseDraft).filter(ResponseDraft.id == draft_id, ResponseDraft.user_id == current_user.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found.")

    email = db.query(Email).filter(Email.id == draft.email_id, Email.user_id == current_user.id).first()
    if not email:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source email not found.")

    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    provider = get_mailbox_provider(conn.provider if conn else None)
    token = await get_valid_graph_token(db, conn)

    reply_subject = email.subject if email.subject.lower().startswith("re:") else f"Re: {email.subject}"
    clean_cc = [c.strip() for c in payload.cc_emails if c.strip()]
    try:
        res = await provider.create_draft(
            mailbox_address=current_user.email,
            to_email=email.sender_email,
            subject=reply_subject,
            body_text=draft.edited_body,
            reply_to_external_id=email.external_id,
            cc_emails=clean_cc,
            reply_all=payload.reply_all,
            access_token=token or None,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to save draft to Outlook ({provider.provider_name}): {exc}",
        ) from exc

    record_audit_event(
        db,
        action="DRAFT_SAVED_TO_OUTLOOK",
        resource_type="response_draft",
        resource_id=draft.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"provider": provider.provider_name, "reply_all": payload.reply_all, "cc": clean_cc},
    )
    return res
