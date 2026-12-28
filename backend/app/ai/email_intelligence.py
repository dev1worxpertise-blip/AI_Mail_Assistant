"""Email Intelligence Service: urgency scoring, sentiment, intent, summary, escalations, and action items."""
import re
from dataclasses import dataclass


@dataclass
class IntelligenceResult:
    priority: str
    category: str
    sentiment: str
    intent: str
    ai_summary: str
    urgency_score: int
    requires_reply: bool
    is_escalation: bool
    action_items: list[str]


ESCALATION_TERMS = (
    "escalation",
    "sla breach",
    "outage",
    "degradation",
    "blocking",
    "urgent",
    "critical",
    "discrepancy",
    "executive update today",
)

APPROVAL_TERMS = (
    "approval",
    "approve",
    "sign-off",
    "sign off",
    "final confirmation",
    "release the offer",
)

QUESTION_OR_REPLY_TERMS = (
    "?",
    "could you",
    "can you",
    "please confirm",
    "let me know",
    "waiting for",
    "please share",
    "please approve",
)

POSITIVE_TERMS = ("great progress", "thank you", "strong hire", "appreciate", "discount", "partnership", "happy to")
NEGATIVE_TERMS = ("breach", "degradation", "delayed", "blocking", "discrepancy", "issue", "impacted", "urgent")


def analyze_email_intelligence(subject: str, cleaned_body: str, folder: str, is_automated: bool) -> IntelligenceResult:
    if is_automated:
        return IntelligenceResult(
            priority="low",
            category="automated",
            sentiment="neutral",
            intent="notification",
            ai_summary=f"Automated notification: {subject}",
            urgency_score=10,
            requires_reply=False,
            is_escalation=False,
            action_items=[],
        )

    combined = f"{subject}\n{cleaned_body}".lower()
    is_escalation = folder == "inbox" and any(t in combined for t in ESCALATION_TERMS)
    needs_approval = any(t in combined for t in APPROVAL_TERMS)
    requires_reply = folder == "inbox" and any(t in combined for t in QUESTION_OR_REPLY_TERMS)

    urgency = 35
    if is_escalation:
        urgency += 45
    if needs_approval:
        urgency += 25
    if any(w in combined for w in ("today", "tomorrow", "by thursday", "end of week", "eta", "due")):
        urgency += 15
    if requires_reply:
        urgency += 10
    if folder == "sent":
        urgency = min(urgency, 50)
    urgency = max(5, min(98, urgency))

    if urgency >= 80:
        priority = "critical"
    elif urgency >= 60:
        priority = "high"
    elif urgency >= 35:
        priority = "normal"
    else:
        priority = "low"

    if is_escalation:
        category = "escalation"
    elif needs_approval:
        category = "approval"
    elif any(k in combined for k in ("invoice", "budget", "opex", "tds", "pricing", "proposal", "discount")):
        category = "finance_commercial"
    elif any(k in combined for k in ("audit", "iso 27001", "compliance", "security", "soc 2", "encryption")):
        category = "security_compliance"
    elif any(k in combined for k in ("rollout", "migration", "timeline", "workshop", "kickoff")):
        category = "project_delivery"
    else:
        category = "general"

    pos_hits = sum(1 for t in POSITIVE_TERMS if t in combined)
    neg_hits = sum(1 for t in NEGATIVE_TERMS if t in combined)
    if is_escalation or neg_hits > pos_hits + 1:
        sentiment = "urgent_negative" if is_escalation else "concerned"
    elif pos_hits > neg_hits:
        sentiment = "positive"
    else:
        sentiment = "neutral"

    if is_escalation:
        intent = "escalation_resolution"
    elif needs_approval:
        intent = "approval_request"
    elif "proposal" in combined or "pricing" in combined:
        intent = "commercial_proposal"
    elif "reminder" in combined or "due" in combined:
        intent = "deadline_reminder"
    elif requires_reply:
        intent = "information_request"
    else:
        intent = "status_update"

    # Extract concise summary from first 2 meaningful content sentences
    body_lines = [
        ln.strip()
        for ln in cleaned_body.splitlines()
        if ln.strip() and not re.match(r"^(hi|hello|dear|best|warm|kind|regards|thanks|thank you|sincerely|cheers)\b", ln.strip(), re.I)
    ]
    prose = " ".join(body_lines)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if len(s.strip()) > 15]
    ai_summary = " ".join(sentences[:2]) if sentences else subject
    if len(ai_summary) > 280:
        ai_summary = ai_summary[:277].rstrip() + "..."

    # Extract action items
    action_items: list[str] = []
    for s in sentences:
        sl = s.lower()
        if any(k in sl for k in ("please ", "could you", "can you", "waiting for", "requires ", "confirm ", "approve ")):
            item = s.strip()
            if len(item) > 140:
                item = item[:137] + "..."
            action_items.append(item)
    if not action_items and requires_reply:
        action_items.append(f"Respond to sender regarding: {subject}")

    return IntelligenceResult(
        priority=priority,
        category=category,
        sentiment=sentiment,
        intent=intent,
        ai_summary=ai_summary,
        urgency_score=urgency,
        requires_reply=requires_reply,
        is_escalation=is_escalation,
        action_items=action_items[:4],
    )
