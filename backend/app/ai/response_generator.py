"""8-Step Smart Response Engine with tone options, writing profile injection, and LLM gateway."""
from dataclasses import dataclass
from typing import Optional

from app.ai.llm_gateway import LLMGateway

TONE_LABELS = {
    "professional": "Professional",
    "friendly": "Friendly",
    "assertive": "Assertive",
    "diplomatic": "Diplomatic",
    "short_and_direct": "Short and Direct",
}


@dataclass
class GeneratedReplyResult:
    body: str
    purpose: str
    tone: str
    engine_used: str
    pipeline_trace: list[dict]


def _pick_greeting(profile, sender_first: str, tone: str) -> str:
    patterns = (profile.greeting_patterns_json if profile else None) or ["Hi [Name],"]
    base = patterns[0]
    if tone == "short_and_direct":
        return f"Hi {sender_first},"
    if tone == "friendly":
        return f"Hi {sender_first},"
    if tone == "diplomatic" and "Dear" in base:
        return f"Dear {sender_first},"
    return base.replace("[Name]", sender_first).replace("Team", sender_first)


def _pick_closing(profile, user_name: str, tone: str) -> str:
    patterns = (profile.closing_patterns_json if profile else None) or ["Best regards,"]
    closing = patterns[0]
    if tone == "short_and_direct":
        closing = "Thanks,"
    elif tone == "friendly":
        closing = "Warm regards,"
    return f"{closing}\n{user_name}"


def _build_heuristic_reply(
    *,
    sender_name: str,
    subject: str,
    cleaned_body: str,
    intent: str,
    action_items: list[str],
    thread_count: int,
    tone: str,
    purpose: str,
    user_name: str,
    profile,
    custom_instruction: str,
) -> str:
    sender_first = (sender_name.split()[0] if sender_name else "there").strip(",")
    greeting = _pick_greeting(profile, sender_first, tone)
    closing = _pick_closing(profile, user_name, tone)
    short_subject = subject.replace("Re:", "").replace("URGENT:", "").strip()

    use_phrases = list((profile.phrases_to_use_json if profile else None) or [])
    avoid_phrases = [p.lower() for p in ((profile.phrases_to_avoid_json if profile else None) or [])]
    extra_cue = f" {custom_instruction.strip()}" if custom_instruction.strip() else ""

    if intent == "escalation_resolution":
        core_by_tone = {
            "professional": (
                f"Thank you for escalating the matter regarding {short_subject}. "
                "I have reviewed the latest status with our operations team and we are prioritizing immediate stabilization alongside a documented root-cause review."
            ),
            "friendly": (
                f"Thanks for flagging {short_subject} right away — I really appreciate your quick heads-up. "
                "Our team is already digging in so we can get things smoothly back on track."
            ),
            "assertive": (
                f"I am acknowledging the escalation on {short_subject}. "
                "We expect a concrete remediation timeline, confirmed SLA impact note, and preventive controls by end of business today."
            ),
            "diplomatic": (
                f"Thank you for bringing {short_subject} to my attention promptly. "
                "I understand the operational impact this creates for your team, and I would like us to align on a practical remediation plan that protects both reliability and schedule."
            ),
            "short_and_direct": (
                f"Noted on {short_subject}. We are actively addressing this and need the confirmed ETA and remediation plan today."
            ),
        }
        next_step = (
            "Please share the updated incident timeline and confirm your availability for a brief alignment call so we can sign off on the next steps."
        )
    elif intent == "approval_request":
        core_by_tone = {
            "professional": (
                f"Thank you for sharing {short_subject} for review. "
                "I am completing the final evaluation of the key dependencies and will provide my formal sign-off before the deadline."
            ),
            "friendly": (
                f"Thanks for putting {short_subject} together so cleanly! "
                "I'm reviewing the final details now and will get my sign-off back to you shortly."
            ),
            "assertive": (
                f"Received {short_subject}. Please confirm there are no outstanding budget or compliance exceptions so I can issue final approval today."
            ),
            "diplomatic": (
                f"Thank you for preparing {short_subject}. I appreciate the thorough groundwork — once I confirm one quick alignment point, I will be glad to approve circulation."
            ),
            "short_and_direct": (
                f"Received {short_subject}. Reviewing now and will confirm sign-off shortly."
            ),
        }
        next_step = "Let me know if any figures changed since the last draft."
    else:
        primary_action = action_items[0] if action_items else f"your note regarding {short_subject}"
        core_by_tone = {
            "professional": (
                f"Thank you for your email regarding {short_subject}. "
                f"Regarding your request ({primary_action.rstrip('.')}), I will coordinate the required details and follow up with a consolidated response."
            ),
            "friendly": (
                f"Hope your week is going well! Thanks for reaching out on {short_subject}. "
                "I'll pull the details together and circle back shortly."
            ),
            "assertive": (
                f"Thank you for the update on {short_subject}. "
                "I will finalize our position and confirm the concrete deliverable date shortly."
            ),
            "diplomatic": (
                f"Thank you for your thoughtful note on {short_subject}. "
                "I appreciate your patience while we verify the relevant details with our stakeholders."
            ),
            "short_and_direct": (
                f"Got your note on {short_subject}. I'll follow up with the confirmed details shortly."
            ),
        }
        next_step = (
            "As a next step, please let me know if there are any additional priorities I should factor in."
            if tone != "short_and_direct"
            else "Let me know if anything else is urgent."
        )

    body_core = core_by_tone.get(tone, core_by_tone["professional"])
    if purpose and tone != "short_and_direct":
        body_core = f"{body_core} (Purpose: {purpose}.)"
    if extra_cue:
        body_core = f"{body_core}{extra_cue}"

    # Incorporate preferred phrase naturally if available
    if use_phrases and tone != "short_and_direct":
        phrase = use_phrases[0].strip()
        if phrase and phrase.lower() not in body_core.lower() and phrase.lower() not in avoid_phrases:
            if not next_step.lower().startswith(phrase.lower()):
                next_step = f"{phrase.rstrip('.')}. {next_step}"

    # Ensure avoided phrases are omitted
    draft = f"{greeting}\n\n{body_core}\n\n{next_step}\n\n{closing}" if tone != "short_and_direct" else f"{greeting}\n\n{body_core} {next_step}\n\n{closing}"
    for avoided in avoid_phrases:
        if avoided and avoided in draft.lower():
            draft = draft.replace(avoided, "").replace(avoided.capitalize(), "")

    return draft.strip()


async def generate_smart_reply(
    *,
    llm_gateway: LLMGateway,
    user_name: str,
    sender_name: str,
    sender_email: str,
    subject: str,
    cleaned_body: str,
    intent: str,
    action_items: list[str],
    thread_history: list[str],
    tone: str,
    profile,
    custom_instruction: str = "",
    purpose: str = "",
) -> GeneratedReplyResult:
    norm_tone = tone.lower().strip().replace(" ", "_")
    if norm_tone not in TONE_LABELS:
        norm_tone = "professional"

    inferred_purpose = purpose.strip() or {
        "escalation_resolution": "De-escalate issue and align on remediation ETA",
        "approval_request": "Review and respond to sign-off request",
        "commercial_proposal": "Acknowledge commercial proposal and schedule review",
        "deadline_reminder": "Confirm deadline status and next action",
        "information_request": "Answer sender questions accurately",
    }.get(intent, "Acknowledge email and confirm next steps")

    fallback_body = _build_heuristic_reply(
        sender_name=sender_name,
        subject=subject,
        cleaned_body=cleaned_body,
        intent=intent,
        action_items=action_items,
        thread_count=len(thread_history),
        tone=norm_tone,
        purpose=inferred_purpose,
        user_name=user_name,
        profile=profile,
        custom_instruction=custom_instruction,
    )

    profile_name = profile.name if profile else "Default Enterprise Profile"
    style_instructions = (
        f"Style profile: {profile_name}. "
        f"Formality={getattr(profile, 'formality_score', 70)}/100, "
        f"Directness={getattr(profile, 'directness_score', 65)}/100, "
        f"Greetings={getattr(profile, 'greeting_patterns_json', ['Hi [Name],'])}, "
        f"Closings={getattr(profile, 'closing_patterns_json', ['Best regards,'])}, "
        f"Phrases to use={getattr(profile, 'phrases_to_use_json', [])}, "
        f"Phrases to avoid={getattr(profile, 'phrases_to_avoid_json', [])}. "
        f"Manual instructions: {getattr(profile, 'writing_instructions', '')}"
    )
    system_prompt = (
        "You are Worxpertise AI Mail Assistant. Draft an accurate, concise business email reply "
        f"matching the user's personal writing style. Requested tone: {TONE_LABELS[norm_tone]}. "
        "Never fabricate commitments not implied by the context. Output only the email reply body. "
        + style_instructions
    )
    user_prompt = (
        f"Incoming email from {sender_name} <{sender_email}>\n"
        f"Subject: {subject}\n"
        f"Thread context messages: {len(thread_history)}\n"
        f"Purpose: {inferred_purpose}\n"
        f"Custom instruction: {custom_instruction or 'None'}\n\n"
        f"Email body:\n{cleaned_body}"
    )

    final_body, engine_used = await llm_gateway.complete(system_prompt, user_prompt, fallback_body)

    pipeline_trace = [
        {"step": 1, "name": "Understand incoming email", "detail": f"Intent classified as '{intent}', {len(action_items)} action item(s) detected."},
        {"step": 2, "name": "Retrieve conversation history", "detail": f"Loaded {len(thread_history)} related message(s) from the authenticated user's thread."},
        {"step": 3, "name": "Identify sender context", "detail": f"Sender: {sender_name or sender_email} ({sender_email})."},
        {"step": 4, "name": "Identify response purpose", "detail": inferred_purpose},
        {"step": 5, "name": "Retrieve writing style profile", "detail": f"Applied profile '{profile_name}' with tone '{TONE_LABELS[norm_tone]}'."},
        {"step": 6, "name": "Generate contextual reply", "detail": f"Generated via {engine_used}. Signatures & quotes excluded from context."},
        {"step": 7, "name": "Ready for user review & edit", "detail": "Explicit user approval required before sending (human-in-the-loop gate)."},
        {"step": 8, "name": "Feedback capture enabled", "detail": "Edits and ratings feed back into your isolated writing profile."},
    ]

    return GeneratedReplyResult(
        body=final_body,
        purpose=inferred_purpose,
        tone=norm_tone,
        engine_used=engine_used,
        pipeline_trace=pipeline_trace,
    )
