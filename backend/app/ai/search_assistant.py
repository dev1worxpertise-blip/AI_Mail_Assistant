"""Natural-language Email Search Assistant with semantic keyword scoring and answer synthesis."""
import re


STOP = {"show", "find", "me", "all", "emails", "email", "from", "about", "what", "which", "are", "the", "with", "that", "have", "any", "open", "need", "my", "to", "in", "on", "of", "for"}


def search_emails_assistant(query: str, emails: list, folder: str | None = None, priority: str | None = None) -> dict:
    ql = query.lower().strip()
    tokens = [t for t in re.findall(r"[a-z0-9@._-]{2,}", ql) if t not in STOP]

    inferred_filters: list[str] = []
    if any(k in ql for k in ("urgent", "critical", "escalation", "escalated")):
        inferred_filters.append("escalations/high-priority")
    if any(k in ql for k in ("approval", "approve", "sign-off", "sign off")):
        inferred_filters.append("approvals")
    if any(k in ql for k in ("sent", "i sent", "i promised")):
        inferred_filters.append("sent")
    if any(k in ql for k in ("compliance", "audit", "iso", "soc", "security")):
        inferred_filters.append("security/compliance")

    ranked = []
    for e in emails:
        if folder and e.folder != folder:
            continue
        if priority and e.priority != priority:
            continue

        haystack = f"{e.subject} {e.sender_name} {e.sender_email} {e.body_cleaned} {e.category} {e.intent} {e.ai_summary}".lower()
        score = 0
        for t in tokens:
            if t in e.subject.lower():
                score += 18
            elif t in e.sender_name.lower() or t in e.sender_email.lower():
                score += 15
            elif t in haystack:
                score += 8

        if "escalations/high-priority" in inferred_filters and (e.is_escalation or e.priority in ("critical", "high")):
            score += 20
        if "approvals" in inferred_filters and e.intent == "approval_request":
            score += 24
        if "sent" in inferred_filters and e.folder == "sent":
            score += 14
        if "security/compliance" in inferred_filters and e.category == "security_compliance":
            score += 20

        if score > 0:
            ranked.append((min(99, score), e))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    matches = [
        {
            "id": e.id,
            "subject": e.subject,
            "sender_name": e.sender_name,
            "sender_email": e.sender_email,
            "folder": e.folder,
            "priority": e.priority,
            "category": e.category,
            "received_at": e.received_at.isoformat(),
            "ai_summary": e.ai_summary,
            "is_escalation": e.is_escalation,
            "relevance_score": sc,
        }
        for sc, e in ranked[:12]
    ]

    if matches:
        top_titles = "; ".join(f"'{m['subject']}'" for m in matches[:3])
        answer = (
            f"Found {len(matches)} relevant email(s) in your isolated mailbox matching \"{query}\". "
            f"Top matches: {top_titles}."
        )
    else:
        answer = f"No emails in your mailbox directly matched \"{query}\". Try searching by sender name, project keyword, 'approval', 'SLA', or 'audit'."

    return {
        "query": query,
        "answer": answer,
        "inferred_filters": inferred_filters,
        "match_count": len(matches),
        "matches": matches,
    }
