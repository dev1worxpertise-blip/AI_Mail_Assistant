"""Mock enterprise mailbox provider with multi-user realistic datasets for dev/demo."""
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.integrations.email.base import MailboxProvider, ProviderEmailMessage


def _dt(hours_ago: float) -> datetime:
    return datetime.now(timezone.utc) - timedelta(hours=hours_ago)


def build_demo_messages_for_user(mailbox_address: str) -> list[ProviderEmailMessage]:
    """Returns distinct, isolated mailbox datasets per enterprise user."""
    if mailbox_address == "rahul.mehta@worxpertise.com":
        return _rahul_messages(mailbox_address)
    return _ananya_messages(mailbox_address)


def _ananya_messages(me: str) -> list[ProviderEmailMessage]:
    return [
        # --- INBOX ---
        ProviderEmailMessage(
            external_id="ananya-in-001",
            conversation_id="conv-vendor-sla",
            folder="inbox",
            subject="URGENT: Cloud Hosting SLA Breach Escalation — Tier-1 Cluster",
            sender_name="Vikram Nair",
            sender_email="vikram.nair@meridiancloud.io",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hi Ananya,\n\n"
                "We experienced a 42-minute latency degradation on the Mumbai primary cluster this morning, "
                "which impacted two enterprise SLA thresholds. Our SRE team has mitigated the incident and "
                "restored nominal response times.\n\n"
                "Could you please confirm by tomorrow 5 PM whether Worxpertise accepts the proposed root-cause "
                "remediation schedule and approve the revised failover maintenance window for Saturday?\n\n"
                "Regards,\nVikram Nair\nVP Reliability, Meridian Cloud\n\n"
                "On Dec 27, 2026 at 6:10 PM Ananya Sharma <ananya.sharma@worxpertise.com> wrote:\n"
                "> Thanks Vikram, please share the incident timeline and proposed credit note."
            ),
            received_at=_dt(1.5),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-002",
            conversation_id="conv-q1-board",
            folder="inbox",
            subject="Q1 Operations Readiness Deck — Approval Needed",
            sender_name="Meera Krishnan",
            sender_email="meera.krishnan@worxpertise.com",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hello Ananya,\n\n"
                "I have updated the Q1 Operations Readiness slide deck with the latest hiring ramp, "
                "automation savings forecast (18% reduction in manual triage), and security audit timeline.\n\n"
                "Waiting for your final sign-off before I circulate this to the Board Committee on Wednesday.\n\n"
                "Best,\nMeera Krishnan\nDirector of Operations\nSent from my iPhone"
            ),
            received_at=_dt(3.2),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-003",
            conversation_id="conv-client-acuity",
            folder="inbox",
            subject="Re: Enterprise Rollout Timeline — Acuity Health",
            sender_name="Daniel Brooks",
            sender_email="d.brooks@acuityhealth.org",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hi Ananya,\n\n"
                "Our compliance team reviewed the SSO architecture document and had two quick follow-up questions "
                "regarding data residency and token encryption rotation. Can we lock a 30-minute review call "
                "on Friday and share the updated compliance matrix by January 4?\n\n"
                "Thanks for your partnership.\n\n"
                "Best regards,\nDaniel Brooks\nCIO, Acuity Health\n\n"
                "-----\nCONFIDENTIALITY NOTICE: This email is intended only for the named recipient."
            ),
            received_at=_dt(6.0),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-004",
            conversation_id="conv-hiring-ops",
            folder="inbox",
            subject="Final Offer Approval: Senior Site Reliability Manager",
            sender_name="Priya Desai",
            sender_email="priya.desai@worxpertise.com",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hi Ananya,\n\n"
                "All four interview panels gave a strong hire recommendation for Karthik Subramanian. "
                "Compensation band fits within approved FY27 Operations budget. Please approve the offer letter "
                "so Talent Acquisition can release it before end of week.\n\n"
                "Warm regards,\nPriya Desai\nHead of People Ops"
            ),
            received_at=_dt(10.5),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-005",
            conversation_id="conv-sec-audit",
            folder="inbox",
            subject="ISO 27001 Surveillance Audit — Evidence Checklist Due",
            sender_name="Sandeep Rao",
            sender_email="sandeep.rao@worxpertise.com",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Dear Ananya,\n\n"
                "As a reminder, the external auditor requires signed access-review logs and vendor risk attestations "
                "by next Tuesday. Let me know if you need our GRC team to pre-populate the control workbook.\n\n"
                "Thanks,\nSandeep Rao\nInformation Security Lead"
            ),
            received_at=_dt(19.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-006",
            conversation_id="conv-vendor-pricing",
            folder="inbox",
            subject="Updated Proposal: Enterprise Microsoft 365 Governance Add-on",
            sender_name="Neha Kapoor",
            sender_email="neha.kapoor@nexustech.co",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hi Ananya,\n\n"
                "Following our conversation last week, please find the revised annual licensing proposal "
                "with a 12% volume discount valid until January 15. Happy to walk through the ROI model "
                "with Finance whenever convenient.\n\n"
                "Cheers,\nNeha Kapoor\nEnterprise Account Executive"
            ),
            received_at=_dt(28.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-007",
            conversation_id="conv-customer-fintech",
            folder="inbox",
            subject="Escalation: Delayed Webhook Delivery Affecting Settlement Batch",
            sender_name="Arjun Verma",
            sender_email="arjun.verma@kinetixpay.com",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "Hi Ananya,\n\n"
                "We are still seeing intermittent retries on our settlement webhook feed since yesterday evening. "
                "This is blocking our reconciliation team and I need an executive update today along with an ETA "
                "for permanent resolution. Please treat this as urgent.\n\n"
                "Regards,\nArjun Verma\nCOO, KinetixPay"
            ),
            received_at=_dt(2.0),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="ananya-in-008",
            conversation_id="conv-auto-digest",
            folder="inbox",
            subject="Automated Weekly Azure Service Health Digest",
            sender_name="Microsoft Notifications",
            sender_email="no-reply@microsoft.com",
            recipients=[{"name": "Ananya Sharma", "email": me}],
            body_raw=(
                "This is an automated notification. Do not reply to this email.\n"
                "Summary: 0 active outages, 2 scheduled maintenance notices.\n"
                "To unsubscribe or manage alert preferences visit your portal."
            ),
            received_at=_dt(36.0),
            is_read=True,
        ),
        # --- SENT ITEMS (rich consistent writing style for Ananya Sharma) ---
        ProviderEmailMessage(
            external_id="ananya-sent-001",
            conversation_id="conv-vendor-sla",
            folder="sent",
            subject="Re: Cloud Hosting SLA Breach Escalation — Tier-1 Cluster",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "Vikram Nair", "email": "vikram.nair@meridiancloud.io"}],
            body_raw=(
                "Hi Vikram,\n\n"
                "Thank you for flagging this early. I appreciate the transparency, and I would like to review "
                "the complete incident timeline alongside the proposed SLA credit note before signing off.\n\n"
                "Please share the RCA draft by noon tomorrow. Going forward, let us align on automated failover "
                "thresholds so we avoid repeat impact on customer-facing workloads.\n\n"
                "Best regards,\nAnanya Sharma\nVP Operations, Worxpertise\n"
                "--\nWorxpertise Enterprise | www.worxpertise.com\n\n"
                "On Dec 27, 2026 Vikram Nair wrote:\n> We are investigating latency alerts."
            ),
            received_at=_dt(14.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-sent-002",
            conversation_id="conv-client-acuity",
            folder="sent",
            subject="Enterprise Rollout Timeline — Acuity Health",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "Daniel Brooks", "email": "d.brooks@acuityhealth.org"}],
            body_raw=(
                "Hi Daniel,\n\n"
                "I hope the week is going well. I will send over the finalized compliance matrix and encryption "
                "rotation schedule by Friday afternoon so your security reviewers have everything in one place.\n\n"
                "As a next step, let us confirm attendees for the kickoff workshop once sign-off is complete. "
                "Please let me know if anything else needs attention.\n\n"
                "Best regards,\nAnanya Sharma\nVP Operations, Worxpertise"
            ),
            received_at=_dt(44.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-sent-003",
            conversation_id="conv-partner-sync",
            folder="sent",
            subject="Follow-up: Q1 Capacity Planning & Vendor Milestones",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "Meera Krishnan", "email": "meera.krishnan@worxpertise.com"}],
            body_raw=(
                "Hi Meera,\n\n"
                "Great progress on the readiness tracker. I will review the revised staffing assumptions tonight "
                "and share my feedback before our stand-up tomorrow.\n\n"
                "Going forward, please highlight any dependency with more than two days of slippage in red so we "
                "can unblock it promptly.\n\n"
                "Best regards,\nAnanya Sharma\nVP Operations, Worxpertise"
            ),
            received_at=_dt(56.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-sent-004",
            conversation_id="conv-exec-update",
            folder="sent",
            subject="Executive Summary: December Operations Review",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "Board Operations", "email": "board@worxpertise.com"}],
            body_raw=(
                "Hi Team,\n\n"
                "Sharing a concise update on December operational performance. Service uptime closed at 99.94%, "
                "and ticket resolution cycle time improved by 14% across enterprise accounts.\n\n"
                "As a next step, I will circulate the Q1 risk register and automation roadmap next Wednesday. "
                "Please let me know if you would like a deeper walkthrough of any metric.\n\n"
                "Best regards,\nAnanya Sharma\nVP Operations, Worxpertise\nSent from my Outlook"
            ),
            received_at=_dt(72.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-sent-005",
            conversation_id="conv-vendor-followup",
            folder="sent",
            subject="Action Required: Pending Security Questionnaire — CloudVault",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "Rohan Kulkarni", "email": "rohan@cloudvault.io"}],
            body_raw=(
                "Hi Rohan,\n\n"
                "Thank you for sending the initial architecture overview. We are still awaiting the completed "
                "SOC 2 bridge letter and pen-test summary before moving to procurement approval.\n\n"
                "Could you please confirm when your team can share those documents? Moving this forward promptly "
                "will help us stay on schedule for the January renewal.\n\n"
                "Best regards,\nAnanya Sharma\nVP Operations, Worxpertise"
            ),
            received_at=_dt(96.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="ananya-sent-006",
            conversation_id="conv-auto-ooo",
            folder="sent",
            subject="Automatic reply: Out of Office",
            sender_name="Ananya Sharma",
            sender_email=me,
            recipients=[{"name": "External Sender", "email": "sender@example.com"}],
            body_raw=(
                "This is an automated message. I am currently out of office with limited access to email."
            ),
            received_at=_dt(120.0),
            is_read=True,
        ),
    ]


def _rahul_messages(me: str) -> list[ProviderEmailMessage]:
    return [
        ProviderEmailMessage(
            external_id="rahul-in-001",
            conversation_id="conv-fy27-budget",
            folder="inbox",
            subject="FY27 Departmental Budget Revisions — Final Sign-off",
            sender_name="Kavita Joshi",
            sender_email="kavita.joshi@worxpertise.com",
            recipients=[{"name": "Rahul Mehta", "email": me}],
            body_raw=(
                "Hi Rahul,\n\n"
                "Attached are the final cost-centre adjustments for Marketing and Engineering. "
                "Could you review and approve the revised opex envelope by Thursday noon?\n\n"
                "Regards,\nKavita Joshi"
            ),
            received_at=_dt(4.0),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="rahul-in-002",
            conversation_id="conv-invoice-dispute",
            folder="inbox",
            subject="Urgent: Invoice #INV-88412 Tax Deduction Clarification",
            sender_name="Gaurav Sinha",
            sender_email="billing@apexlegal.in",
            recipients=[{"name": "Rahul Mehta", "email": me}],
            body_raw=(
                "Dear Mr. Mehta,\n\n"
                "We noticed a discrepancy in the TDS certificate issued for Invoice #INV-88412. "
                "Please share the updated Form 16A or confirm when Finance can reconcile the amount.\n\n"
                "Sincerely,\nGaurav Sinha\nApex Legal LLP"
            ),
            received_at=_dt(9.0),
            is_read=False,
        ),
        ProviderEmailMessage(
            external_id="rahul-sent-001",
            conversation_id="conv-fy27-budget",
            folder="sent",
            subject="Re: FY27 Budget Guidelines",
            sender_name="Rahul Mehta",
            sender_email=me,
            recipients=[{"name": "Kavita Joshi", "email": "kavita.joshi@worxpertise.com"}],
            body_raw=(
                "Dear Kavita,\n\n"
                "Please ensure every discretionary line item above INR 5L carries an explicit ROI memo. "
                "I will finalize the consolidated board pack once all department heads submit by Wednesday.\n\n"
                "Warm regards,\nRahul Mehta\nHead of Finance, Worxpertise"
            ),
            received_at=_dt(30.0),
            is_read=True,
        ),
        ProviderEmailMessage(
            external_id="rahul-sent-002",
            conversation_id="conv-audit-fin",
            folder="sent",
            subject="Statutory Audit Schedule Confirmation",
            sender_name="Rahul Mehta",
            sender_email=me,
            recipients=[{"name": "Partners", "email": "audit@kpmg-example.in"}],
            body_raw=(
                "Dear Team,\n\n"
                "Confirmed for Monday 10 AM. Kindly send the trial balance request list in advance so our "
                "controllers can prepare complete reconciliations prior to the walkthrough.\n\n"
                "Warm regards,\nRahul Mehta\nHead of Finance, Worxpertise"
            ),
            received_at=_dt(64.0),
            is_read=True,
        ),
    ]


class MockMailboxProvider(MailboxProvider):
    """In-memory mock adapter used when Microsoft 365 credentials are not yet configured."""

    provider_name = "mock"

    async def list_messages(
        self,
        mailbox_address: str,
        folder: str = "inbox",
        limit: int = 50,
        access_token: Optional[str] = None,
    ) -> list[ProviderEmailMessage]:
        msgs = [m for m in build_demo_messages_for_user(mailbox_address) if m.folder == folder]
        return sorted(msgs, key=lambda m: m.received_at, reverse=True)[:limit]

    async def create_draft(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        cc_emails: Optional[list[str]] = None,
        reply_all: bool = False,
        access_token: Optional[str] = None,
    ) -> dict:
        return {
            "status": "draft_saved_locally",
            "provider": "mock",
            "mailbox": mailbox_address,
            "to": to_email,
            "cc": cc_emails or [],
            "reply_all": reply_all,
            "subject": subject,
            "web_link": "",
        }

    async def send_approved_message(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        cc_emails: Optional[list[str]] = None,
        reply_all: bool = False,
        access_token: Optional[str] = None,
    ) -> dict:
        return {
            "status": "sent_simulated",
            "provider": "mock",
            "mailbox": mailbox_address,
            "to": to_email,
            "cc": cc_emails or [],
            "reply_all": reply_all,
            "subject": subject,
            "note": "Simulated send in mock mode. Switch EMAIL_PROVIDER=graph with Entra ID credentials for live Exchange Online delivery.",
        }

    async def set_read_status(
        self,
        external_id: str,
        is_read: bool,
        access_token: Optional[str] = None,
    ) -> dict:
        return {"status": "synced_mock", "provider": "mock", "is_read": bool(is_read)}

    async def health_check(self) -> dict:
        return {
            "provider": "mock",
            "configured": True,
            "status": "ready",
            "note": "Using isolated multi-user enterprise mock mailboxes. Ready to swap to Microsoft Graph API.",
        }
