"""Email cleaning utility: strips signatures, quoted reply chains, disclaimers, and flags automated/promotional mail."""
import re
from dataclasses import dataclass


AUTOMATED_SENDER_PATTERNS = (
    "no-reply",
    "noreply",
    "do-not-reply",
    "donotreply",
    "notifications@",
    "mailer-daemon",
    "automated@",
    "alert@",
    "alerting-",
    "newsletter@",
    "marketing@",
    "promotions@",
    "promo@",
    "digest@",
    "updates@",
    "news@",
    "mailer@",
    "events@",
    "webinar@",
    "bounces@",
)

AUTOMATED_BODY_PATTERNS = (
    "this is an automated notification",
    "this is an automated message",
    "do not reply to this email",
    "automatic reply: out of office",
    "unsubscribe or manage alert",
    "please verify your device",
    "one-time password",
    "verification code",
    "view in browser",
    "manage your email preferences",
    "you are receiving this email because",
)

PROMO_SUBJECT_PATTERNS = (
    "nominate for",
    "nomination",
    "opportunity to stand among",
    "awards 202",
    "webinar",
    "register now",
    "limited time offer",
    "exclusive offer",
    "early bird",
    "save up to",
    "last chance to",
    "weekly digest",
    "daily digest",
    "monthly newsletter",
    "[resolved - warning]",
    "[firing",
    "please verify your device",
)

PROMO_BODY_STRONG_SIGNALS = (
    "unsubscribe",
    "nominate now",
    "register today",
    "book your seat",
    "early bird pricing",
    "sponsor",
    "special discount",
    "click here to opt out",
    "economic times",
    "award entry",
    "submit your nomination",
)

QUOTE_SPLIT_PATTERNS = [
    re.compile(r"\n\s*On .{5,120} wrote:\s*$", re.IGNORECASE | re.MULTILINE),
    re.compile(r"\n\s*From:\s+.+\n\s*Sent:\s+.+", re.IGNORECASE),
    re.compile(r"\n\s*-{3,}\s*Original Message\s*-{3,}", re.IGNORECASE),
    re.compile(r"\n\s*-{3,}\s*\n\s*CONFIDENTIALITY NOTICE", re.IGNORECASE),
]

SIGNATURE_LINE_PATTERNS = [
    re.compile(r"^--\s*$"),
    re.compile(r"^sent from my (iphone|ipad|android|outlook|mobile)", re.IGNORECASE),
    re.compile(r"^confidentiality notice:", re.IGNORECASE),
    re.compile(r"^this email.*intended only for", re.IGNORECASE),
]


@dataclass
class CleanedEmailResult:
    cleaned_body: str
    is_automated: bool
    excluded_reason: str
    stripped_sections: list[str]


def clean_email_text(
    raw_body: str,
    sender_email: str = "",
    subject: str = "",
) -> CleanedEmailResult:
    text = (raw_body or "").replace("\r\n", "\n").strip()
    stripped: list[str] = []

    sender_l = (sender_email or "").lower()
    subject_l = (subject or "").lower()
    body_l = text.lower()

    if any(p in sender_l for p in AUTOMATED_SENDER_PATTERNS):
        return CleanedEmailResult(
            cleaned_body=text,
            is_automated=True,
            excluded_reason="Automated or bulk sender address",
            stripped_sections=["automated_message"],
        )
    if any(p in subject_l for p in ("automatic reply:", "out of office", "undeliverable:")):
        return CleanedEmailResult(
            cleaned_body=text,
            is_automated=True,
            excluded_reason="Automated subject pattern (OOO / Bounce)",
            stripped_sections=["automated_message"],
        )
    if any(p in body_l for p in AUTOMATED_BODY_PATTERNS):
        return CleanedEmailResult(
            cleaned_body=text,
            is_automated=True,
            excluded_reason="Automated notification or bulk footer detected",
            stripped_sections=["automated_message"],
        )
    if any(p in subject_l for p in PROMO_SUBJECT_PATTERNS):
        return CleanedEmailResult(
            cleaned_body=text,
            is_automated=True,
            excluded_reason="Promotional, alert, or event marketing subject detected",
            stripped_sections=["promotional_message"],
        )
    promo_hits = sum(1 for p in PROMO_BODY_STRONG_SIGNALS if p in body_l)
    if promo_hits >= 2 or ("unsubscribe" in body_l and any(k in body_l for k in ("offer", "webinar", "award", "nominate", "register", "newsletter", "digest"))):
        return CleanedEmailResult(
            cleaned_body=text,
            is_automated=True,
            excluded_reason="Newsletter / marketing campaign detected",
            stripped_sections=["promotional_message"],
        )

    # Strip quoted reply chains
    for pattern in QUOTE_SPLIT_PATTERNS:
        match = pattern.search(text)
        if match:
            text = text[: match.start()].rstrip()
            stripped.append("quoted_chain_or_disclaimer")

    # Remove inline '>' quoted lines
    lines = text.split("\n")
    filtered_lines: list[str] = []
    removed_gt = False
    for line in lines:
        if line.lstrip().startswith(">"):
            removed_gt = True
            continue
        if any(p.search(line.strip()) for p in SIGNATURE_LINE_PATTERNS):
            stripped.append("signature_or_footer")
            break
        filtered_lines.append(line)

    if removed_gt:
        stripped.append("inline_quotes")

    # Trim trailing signature block (name + title/company lines after closing)
    cleaned_lines = list(filtered_lines)
    closing_idx = None
    closing_re = re.compile(
        r"^(best regards|warm regards|kind regards|regards|best|thanks|thank you|sincerely|cheers),?\s*$",
        re.IGNORECASE,
    )
    for i in range(len(cleaned_lines) - 1, max(-1, len(cleaned_lines) - 8), -1):
        if closing_re.match(cleaned_lines[i].strip()):
            closing_idx = i
            break

    # Keep closing phrase for writing style analysis, strip trailing title/contact lines
    if closing_idx is not None and closing_idx + 2 < len(cleaned_lines):
        cleaned_lines = cleaned_lines[: closing_idx + 2]
        stripped.append("signature_title_block")

    final_text = "\n".join(cleaned_lines).strip()
    return CleanedEmailResult(
        cleaned_body=final_text or text,
        is_automated=False,
        excluded_reason="",
        stripped_sections=sorted(set(stripped)),
    )
