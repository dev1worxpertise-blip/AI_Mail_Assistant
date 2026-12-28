"""Daily Email Briefing Generator."""
from datetime import datetime, timezone

from app.ai.commitment_extractor import get_pending_reply_emails


def generate_daily_briefing_payload(
    *,
    user_name: str,
    emails: list,
    follow_ups: list,
    commitments: list,
) -> dict:
    now = datetime.now(timezone.utc)
    inbox = [e for e in emails if e.folder == "inbox" and not e.is_automated]
    important = [e for e in inbox if e.priority in ("critical", "high")]
    escalations = [e for e in inbox if e.is_escalation]
    pending_replies = get_pending_reply_emails(emails)
    open_followups = [f for f in follow_ups if f.status == "open"]
    overdue_followups = [
        f for f in open_followups
        if (f.due_date.replace(tzinfo=timezone.utc) if f.due_date.tzinfo is None else f.due_date) < now
    ]
    open_commitments = [c for c in commitments if c.status in ("open", "in_progress", "overdue")]
    approvals = [c for c in open_commitments if c.direction == "approval_pending"]

    headline = (
        f"Good day, {user_name.split()[0]} — {len(escalations)} escalation(s), "
        f"{len(approvals)} approval(s), and {len(pending_replies)} urgent replies need attention."
    )

    summary = (
        f"Across {len(emails)} synced messages ({len(inbox)} actionable inbox items), "
        f"you currently have {len(important)} high-priority threads, {len(open_followups)} open follow-ups "
        f"({len(overdue_followups)} overdue), and {len(open_commitments)} active commitments. "
        f"Addressing the active escalations and pending sign-offs first will clear the highest-risk items on your plate today."
    )

    highlights = []
    for e in sorted(escalations, key=lambda x: x.urgency_score, reverse=True)[:3]:
        highlights.append({
            "type": "escalation",
            "title": e.subject,
            "sender": e.sender_name or e.sender_email,
            "summary": e.ai_summary,
            "email_id": e.id,
        })
    for c in approvals[:2]:
        highlights.append({
            "type": "approval",
            "title": c.title,
            "sender": c.counterparty_name,
            "summary": c.evidence_snippet,
            "email_id": c.email_id,
        })

    actions = []
    if escalations:
        actions.append(f"Respond to {escalations[0].sender_name} on '{escalations[0].subject}' using Diplomatic or Assertive tone.")
    if approvals:
        actions.append(f"Review and clear {len(approvals)} pending approval request(s) before end of day.")
    if open_followups:
        actions.append(f"Send follow-up nudge to {open_followups[0].contact_name} regarding '{open_followups[0].subject}'.")
    if not actions:
        actions.append("Inbox is clear of urgent escalations. Review upcoming commitments for the week.")

    return {
        "headline": headline,
        "executive_summary": summary,
        "highlights": highlights,
        "actions": actions,
        "metrics": {
            "total_emails": len(emails),
            "important_emails": len(important),
            "pending_responses": len(pending_replies),
            "follow_ups_due": len(open_followups),
            "overdue_follow_ups": len(overdue_followups),
            "open_commitments": len(open_commitments),
            "escalations": len(escalations),
        },
    }
