"""Personal Writing Style Intelligence: statistical & linguistic analyzer over Sent Items and samples."""
import re
from collections import Counter
from dataclasses import dataclass

from app.ai.email_cleaner import clean_email_text

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "have", "from", "will", "your", "are",
    "was", "were", "has", "had", "our", "all", "can", "also", "been", "into", "more",
    "about", "would", "could", "should", "there", "their", "they", "them", "when", "what",
    "which", "some", "very", "just", "over", "after", "before", "once", "then", "than",
    "here", "well", "good", "going", "need", "needs", "like", "make", "stay", "only",
    "please", "thanks", "thank", "regards", "hello", "attached", "below", "above", "mailto",
    "https", "http", "email", "message", "sent", "subject", "dear", "team", "kindly",
}

GREETING_RE = re.compile(
    r"^(hi|hello|dear|good morning|good afternoon|hey|greetings)[^\n,!]{0,40}[,:]?",
    re.IGNORECASE,
)
CLOSING_RE = re.compile(
    r"^(best regards|warm regards|kind regards|regards|sincerely|best|thanks|thank you|cheers),?\s*$",
    re.IGNORECASE,
)

FORMAL_MARKERS = (
    "best regards", "warm regards", "sincerely", "dear ", "kindly", "please find",
    "i would like", "please ensure", "prior to", "accordingly", "finalize", "confirm",
)
CONVERSATIONAL_MARKERS = (
    "hi ", "hey ", "hope the week", "great progress", "happy to", "cheers", "thanks ", "quick ", "let us",
)
DIRECT_MARKERS = (
    "please share", "please confirm", "please ensure", "action required", "by noon",
    "by tomorrow", "as a next step", "going forward", "still awaiting", "confirmed for",
)
DIPLOMATIC_MARKERS = (
    "appreciate", "thank you for", "whenever convenient", "happy to walk", "i hope",
    "please let me know", "would like to", "transparent", "partnership",
)

COMMON_BIGRAMS_OF_INTEREST = (
    "thank you", "best regards", "warm regards", "going forward", "as a next step",
    "next step", "please let me know", "let me know", "could you please", "please share",
    "please confirm", "i will review", "i will send", "once sign-off", "i appreciate",
    "hope the week", "moving this forward", "please ensure", "in advance",
)


@dataclass
class StyleAnalysisReport:
    analyzed_count: int
    excluded_count: int
    excluded_items: list[dict]
    greeting_patterns: list[str]
    closing_patterns: list[str]
    avg_sentence_length: float
    avg_paragraphs: float
    formality_score: int
    conversational_score: int
    directness_score: int
    diplomatic_score: int
    frequent_phrases: list[str]
    vocabulary_prefs: list[str]
    paragraph_structure: str
    style_summary: str


def _normalize_greeting(line: str) -> str:
    low = line.strip().lower().rstrip(",:")
    if low.startswith("dear "):
        return "Dear [Name],"
    if low.startswith("hi team"):
        return "Hi Team,"
    if low.startswith("hi "):
        return "Hi [Name],"
    if low.startswith("hello "):
        return "Hello [Name],"
    if low.startswith("good morning"):
        return "Good morning [Name],"
    if low.startswith("good afternoon"):
        return "Good afternoon [Name],"
    return line.strip().rstrip(",:") + ","


def analyze_writing_style(raw_emails: list[dict]) -> StyleAnalysisReport:
    """
    raw_emails items: {"id": str, "title": str, "body_raw": str, "sender_email": str, "subject": str}
    Automatically excludes signatures, quoted chains, and automated messages.
    """
    cleaned_docs: list[str] = []
    excluded_items: list[dict] = []

    greetings: Counter[str] = Counter()
    closings: Counter[str] = Counter()
    sentence_lengths: list[int] = []
    paragraph_counts: list[int] = []
    vocab: Counter[str] = Counter()
    phrase_counts: Counter[str] = Counter()

    formal_hits = 0
    conv_hits = 0
    direct_hits = 0
    diplo_hits = 0

    for item in raw_emails:
        cleaned = clean_email_text(
            raw_body=item.get("body_raw", ""),
            sender_email=item.get("sender_email", ""),
            subject=item.get("subject", item.get("title", "")),
        )
        if cleaned.is_automated:
            excluded_items.append(
                {
                    "id": item.get("id", ""),
                    "title": item.get("title") or item.get("subject") or "Automated Message",
                    "reason": cleaned.excluded_reason,
                }
            )
            continue

        body = cleaned.cleaned_body.strip()
        if len(body.split()) < 8:
            excluded_items.append(
                {
                    "id": item.get("id", ""),
                    "title": item.get("title") or item.get("subject") or "Too Short",
                    "reason": "Insufficient body text after stripping signature/quotes",
                }
            )
            continue

        cleaned_docs.append(body)
        lines = [ln.strip() for ln in body.splitlines() if ln.strip()]

        # Greetings
        if lines:
            m = GREETING_RE.match(lines[0])
            if m:
                greetings[_normalize_greeting(m.group(0))] += 1

        # Closings
        for ln in reversed(lines[-4:]):
            if CLOSING_RE.match(ln):
                closings[ln.rstrip(",").strip() + ","] += 1
                break

        # Paragraphs (excluding greeting/closing lines)
        paras = [p.strip() for p in re.split(r"\n\s*\n", body) if len(p.strip().split()) >= 5]
        paragraph_counts.append(max(1, len(paras)))

        # Sentences (strip greeting & closing)
        prose_lines = [
            ln for ln in lines
            if not GREETING_RE.match(ln) and not CLOSING_RE.match(ln) and len(ln.split()) >= 3
        ]
        prose = " ".join(prose_lines)
        sents = [s.strip() for s in re.split(r"[.!?]+", prose) if len(s.strip().split()) >= 3]
        for s in sents:
            sentence_lengths.append(len(s.split()))

        # Vocabulary (exclude stopwords, sender's own name tokens, and long technical identifiers)
        sender_name_tokens = set(re.findall(r"[a-zA-Z]+", (item.get("sender_email", "").split("@")[0]).lower()))
        for token in re.findall(r"[a-zA-Z]{5,15}", prose.lower()):
            if token not in STOPWORDS and token not in sender_name_tokens:
                vocab[token] += 1

        low = body.lower()
        for phrase in COMMON_BIGRAMS_OF_INTEREST:
            cnt = low.count(phrase)
            if cnt:
                phrase_counts[phrase.capitalize() if phrase.startswith("i ") else phrase] += cnt

        formal_hits += sum(1 for m in FORMAL_MARKERS if m in low)
        conv_hits += sum(1 for m in CONVERSATIONAL_MARKERS if m in low)
        direct_hits += sum(1 for m in DIRECT_MARKERS if m in low)
        diplo_hits += sum(1 for m in DIPLOMATIC_MARKERS if m in low)

    n = max(1, len(cleaned_docs))
    avg_sent_len = round(sum(sentence_lengths) / max(1, len(sentence_lengths)), 1)
    avg_paras = round(sum(paragraph_counts) / n, 1)

    total_tone = max(1, formal_hits + conv_hits)
    formality_score = max(25, min(95, int(45 + ((formal_hits - conv_hits) / total_tone) * 40 + (10 if avg_sent_len >= 16 else 0))))
    conversational_score = max(10, min(90, 100 - formality_score + 10))

    total_style = max(1, direct_hits + diplo_hits)
    directness_score = max(20, min(95, int(52 + ((direct_hits - diplo_hits) / total_style) * 38)))
    diplomatic_score = max(10, min(95, 100 - directness_score + 15))

    top_greetings = [g for g, _ in greetings.most_common(4)] or ["Hi [Name],"]
    top_closings = [c for c, _ in closings.most_common(4)] or ["Best regards,"]
    top_phrases = [p for p, _ in phrase_counts.most_common(8)]
    top_vocab = [w for w, _ in vocab.most_common(12)]

    if avg_paras <= 2.2:
        para_desc = "Concise 1–2 paragraph updates optimized for fast executive reading."
    elif avg_paras <= 3.6:
        para_desc = "Structured 2–3 paragraph format: acknowledgment, core action/context, and clear next step."
    else:
        para_desc = "Detailed multi-paragraph structure breaking out context, rationale, and follow-ups."

    tone_label = "Formal & Executive" if formality_score >= 68 else "Balanced Professional" if formality_score >= 50 else "Warm & Conversational"
    comm_label = "Direct & Action-oriented" if directness_score >= 60 else "Diplomatic & Collaborative"

    summary = (
        f"{tone_label} communicator with a {comm_label.lower()} cadence. "
        f"Typically opens with '{top_greetings[0]}' and closes with '{top_closings[0]}'. "
        f"Averages {avg_sent_len} words per sentence across {avg_paras} paragraphs."
    )

    return StyleAnalysisReport(
        analyzed_count=len(cleaned_docs),
        excluded_count=len(excluded_items),
        excluded_items=excluded_items,
        greeting_patterns=top_greetings,
        closing_patterns=top_closings,
        avg_sentence_length=avg_sent_len,
        avg_paragraphs=avg_paras,
        formality_score=formality_score,
        conversational_score=conversational_score,
        directness_score=directness_score,
        diplomatic_score=diplomatic_score,
        frequent_phrases=top_phrases,
        vocabulary_prefs=top_vocab,
        paragraph_structure=para_desc,
        style_summary=summary,
    )
