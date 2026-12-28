"""Thread-aware extractor for Pending Replies, Follow-ups awaiting reply, and Commitments / Approvals."""
import re
from datetime import datetime, timedelta, timezone


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _estimate_due(text: str, base_dt: datetime) -> datetime:
    low = text.lower()
    base = _aware(base_dt)
    if any(k in low for k in ("today", "eod", "end of day", "asap")):
        return base + timedelta(hours=6)
    if "tomorrow" in low:
        return base + timedelta(days=1)
    if "friday" in low:
        return base + timedelta(days=2)
    if any(k in low for k in ("next tuesday", "wednesday", "thursday", "this week", "end of week")):
        return base + timedelta(days=3)
    if "january" in low or "next week" in low:
        return base + timedelta(days=5)
    return base + timedelta(days=2)


def get_pending_reply_emails(emails: list) -> list:
    """
    Returns actionable inbound emails that require a reply and do NOT yet have a newer
    Sent email in the same conversation thread (handles already-read Outlook messages!).
    """
    latest_sent_by_conv: dict[str, datetime] = {}
    for e in emails:
        if e.folder == "sent" and not e.is_automated:
            dt = _aware(e.received_at)
            prev = latest_sent_by_conv.get(e.conversation_id)
            if prev is None or dt > prev:
                latest_sent_by_conv[e.conversation_id] = dt

    pending = []
    for e in emails:
        if e.folder != "inbox" or e.is_automated or not e.requires_reply:
            continue
        last_sent = latest_sent_by_conv.get(e.conversation_id)
        if last_sent and last_sent >= _aware(e.received_at):
            continue
        pending.append(e)
    return pending


def extract_follow_ups_from_emails(emails: list) -> list[dict]:
    results: list[dict] = []
    now = datetime.now(timezone.utc)

    latest_inbox_by_conv: dict[str, datetime] = {}
    for e in emails:
        if e.folder == "inbox" and not e.is_automated:
            dt = _aware(e.received_at)
            prev = latest_inbox_by_conv.get(e.conversation_id)
            if prev is None or dt > prev:
                latest_inbox_by_conv[e.conversation_id] = dt

    pending_inbound_ids = {e.id for e in get_pending_reply_emails(emails)}

    for e in emails:
        if e.is_automated:
            continue
        low = f"{e.subject} {e.body_cleaned}".lower()

        if e.folder == "sent" and any(
            k in low
            for k in (
                "still awaiting",
                "please share",
                "could you please confirm",
                "waiting for",
                "action required",
                "kindly confirm",
                "please confirm",
                "please provide",
                "looking forward to your",
                "let me know",
            )
        ):
            last_in = latest_inbox_by_conv.get(e.conversation_id)
            if last_in and last_in > _aware(e.received_at):
                continue
            recip = (e.recipients_json or [{}])[0]
            due = _estimate_due(low, e.received_at)
            results.append(
                {
                    "email_id": e.id,
                    "contact_name": recip.get("name") or recip.get("email", "External Contact"),
                    "contact_email": recip.get("email", ""),
                    "subject": e.subject,
                    "reason": "Sent email awaiting response from recipient.",
                    "due_date": min(due, now + timedelta(hours=18)) if "still awaiting" in low else due,
                    "priority": "high" if any(k in low for k in ("still awaiting", "urgent", "action required")) else "normal",
                }
            )
        elif e.id in pending_inbound_ids and (e.is_escalation or e.priority in ("critical", "high")):
            due = _estimate_due(low, now)
            results.append(
                {
                    "email_id": e.id,
                    "contact_name": e.sender_name or e.sender_email,
                    "contact_email": e.sender_email,
                    "subject": e.subject,
                    "reason": "Actionable high-priority email awaiting your reply.",
                    "due_date": due,
                    "priority": e.priority,
                }
            )
    return results


MADE_BY_ME_PATTERNS = (
    "i will send",
    "i will review",
    "i will circulate",
    "i will finalize",
    "i will share",
    "i will check",
    "i will update",
    "i will get back",
    "i will provide",
    "i'll share",
    "i'll send",
    "i'll review",
    "i'll update",
    "i'll revert",
    "we will share",
    "we will send",
    "we will provide",
    "will share the",
    "will revert",
    "will get back to you",
)

APPROVAL_PATTERNS = (
    "approval",
    "approve the",
    "please approve",
    "final sign-off",
    "sign off",
    "waiting for your final",
    "need your sign",
    "for your approval",
)

OWED_TO_ME_PATTERNS = (
    "credit note",
    "please share the updated",
    "could you share",
    "awaiting your",
    "share the report",
    "share the timeline",
    "eta for",
    "confirm when",
    "requires signed",
    "compliance matrix by",
)


def extract_commitments_from_emails(emails: list) -> list[dict]:
    results: list[dict] = []
    now = datetime.now(timezone.utc)
    for e in emails:
        if e.is_automated:
            continue
        sentences = re.split(r"(?<=[.!?])\s+", (e.body_cleaned or "").replace("\n", " "))
        added_for_email = 0
        for s in sentences:
            if added_for_email >= 2:
                break
            sl = s.lower().strip()
            if len(sl) < 16 or len(sl) > 300:
                continue

            if e.folder == "sent" and any(p in sl for p in MADE_BY_ME_PATTERNS):
                recip = (e.recipients_json or [{}])[0]
                results.append(
                    {
                        "email_id": e.id,
                        "title": s.strip()[:140],
                        "direction": "made_by_me",
                        "counterparty_name": recip.get("name") or recip.get("email", ""),
                        "counterparty_email": recip.get("email", ""),
                        "due_date": _estimate_due(sl, e.received_at),
                        "evidence_snippet": s.strip()[:220],
                    }
                )
                added_for_email += 1
            elif e.folder == "inbox" and any(p in sl for p in APPROVAL_PATTERNS):
                results.append(
                    {
                        "email_id": e.id,
                        "title": f"Approval needed: {e.subject}"[:140],
                        "direction": "approval_pending",
                        "counterparty_name": e.sender_name or e.sender_email,
                        "counterparty_email": e.sender_email,
                        "due_date": _estimate_due(sl, now),
                        "evidence_snippet": s.strip()[:220],
                    }
                )
                added_for_email += 1
            elif e.folder == "inbox" and any(p in sl for p in OWED_TO_ME_PATTERNS):
                results.append(
                    {
                        "email_id": e.id,
                        "title": s.strip()[:140],
                        "direction": "owed_to_me" if any(k in sl for k in ("credit note", "eta", "awaiting your", "confirm when")) else "made_by_me",
                        "counterparty_name": e.sender_name or e.sender_email,
                        "counterparty_email": e.sender_email,
                        "due_date": _estimate_due(sl, now),
                        "evidence_snippet": s.strip()[:220],
                    }
                )
                added_for_email += 1
    return results
