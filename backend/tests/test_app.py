"""End-to-end verification tests covering isolation, style intelligence, response engine, and safety gates."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str) -> dict:
    r = client.post("/api/v1/auth/demo/login", json={"email": email})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_config(client):
    assert client.get("/api/v1/health").status_code == 200
    cfg = client.get("/api/v1/auth/config").json()
    assert "Mail.Read" in cfg["least_privilege_scopes"]
    assert "Mail.ReadWrite" in cfg["least_privilege_scopes"]
    assert "Mail.Send" in cfg["least_privilege_scopes"]


def test_strict_per_user_isolation(client):
    ananya = _login(client, "ananya.sharma@worxpertise.com")
    rahul = _login(client, "rahul.mehta@worxpertise.com")

    ananya_msgs = client.get("/api/v1/mail/messages?folder=inbox", headers=ananya).json()
    rahul_msgs = client.get("/api/v1/mail/messages?folder=inbox", headers=rahul).json()
    assert len(ananya_msgs) > 0 and len(rahul_msgs) > 0

    # Rahul must NOT be able to access Ananya's email by ID
    forbidden_read = client.get(f"/api/v1/mail/messages/{ananya_msgs[0]['id']}", headers=rahul)
    assert forbidden_read.status_code == 404

    # Rahul must NOT be able to access or update Ananya's writing profile
    ananya_profiles = client.get("/api/v1/writing-style/profiles", headers=ananya).json()
    cross_patch = client.patch(
        f"/api/v1/writing-style/profiles/{ananya_profiles[0]['id']}",
        headers=rahul,
        json={"writing_instructions": "hacked"},
    )
    assert cross_patch.status_code == 404


def test_writing_style_excludes_automated_and_quotes(client):
    ananya = _login(client, "ananya.sharma@worxpertise.com")
    report = client.post("/api/v1/writing-style/analyse-sent", headers=ananya).json()
    assert report["analyzed_count"] >= 4
    assert report["excluded_count"] >= 1
    assert any("Out of Office" in x["title"] or "Automated" in x["reason"] for x in report["excluded_items"])

    preview = client.post(
        "/api/v1/writing-style/preview",
        headers=ananya,
        json={"tone": "diplomatic"},
    )
    assert preview.status_code == 200
    assert len(preview.json()["preview_body"]) > 40


def test_smart_response_and_explicit_send_approval_gate(client):
    ananya = _login(client, "ananya.sharma@worxpertise.com")
    msgs = client.get("/api/v1/mail/messages?folder=inbox&hide_automated=true", headers=ananya).json()
    target_id = msgs[0]["id"]

    draft = client.post(
        f"/api/v1/mail/messages/{target_id}/generate-reply",
        headers=ananya,
        json={"tone": "assertive", "custom_instruction": "Ask for ETA today."},
    )
    assert draft.status_code == 200
    draft_data = draft.json()
    assert len(draft_data["pipeline_trace"]) == 8

    # Reject unapproved send
    unapproved = client.post(
        f"/api/v1/mail/drafts/{draft_data['id']}/send",
        headers=ananya,
        json={"approved_by_user": False, "confirmation_token": draft_data["confirmation_token"]},
    )
    assert unapproved.status_code == 400

    # Reject stale confirmation token
    stale = client.post(
        f"/api/v1/mail/drafts/{draft_data['id']}/send",
        headers=ananya,
        json={"approved_by_user": True, "confirmation_token": "invalid-token"},
    )
    assert stale.status_code == 409

    # Feedback
    fb = client.post(
        f"/api/v1/mail/drafts/{draft_data['id']}/feedback",
        headers=ananya,
        json={"rating": 5, "comment": "Crisp and accurate."},
    )
    assert fb.status_code == 200

    # Save draft to Outlook Drafts (with CC + Reply-All)
    saved_outlook = client.post(
        f"/api/v1/mail/drafts/{draft_data['id']}/save-to-outlook",
        headers=ananya,
        json={"cc_emails": ["ops@worxpertise.com"], "reply_all": True},
    )
    assert saved_outlook.status_code == 200
    assert saved_outlook.json()["reply_all"] is True

    # Mark unread / read sync
    read_resp = client.patch(
        f"/api/v1/mail/messages/{target_id}/read",
        headers=ananya,
        json={"is_read": False},
    )
    assert read_resp.status_code == 200
    assert read_resp.json()["is_read"] is False

    # Attachments listing
    att_resp = client.get(f"/api/v1/mail/messages/{target_id}/attachments", headers=ananya)
    assert att_resp.status_code == 200
    assert "attachments" in att_resp.json()

    # Explicit approved send succeeds (with CC + Reply-All)
    sent = client.post(
        f"/api/v1/mail/drafts/{draft_data['id']}/send",
        headers=ananya,
        json={
            "approved_by_user": True,
            "confirmation_token": draft_data["confirmation_token"],
            "cc_emails": ["ops@worxpertise.com"],
            "reply_all": True,
        },
    )
    assert sent.status_code == 200
    assert sent.json()["status"] == "sent"


def test_dashboard_search_followups_commitments_and_team_privacy(client):
    ananya = _login(client, "ananya.sharma@worxpertise.com")
    dash = client.get("/api/v1/dashboard/summary", headers=ananya).json()
    assert dash["kpis"]["total_emails"] > 0
    assert dash["kpis"]["escalations"] >= 1

    search = client.post("/api/v1/search/ask", headers=ananya, json={"query": "urgent SLA escalation"}).json()
    assert search["match_count"] >= 1

    followups = client.get("/api/v1/followups", headers=ananya).json()
    assert len(followups) >= 1

    commitments = client.get("/api/v1/commitments", headers=ananya).json()
    assert len(commitments) >= 1

    team = client.get("/api/v1/admin/team-dashboard", headers=ananya).json()
    assert "emails" not in team["members"][0]
    assert "writing_profiles" not in team["members"][0]
    assert len(team["members"]) >= 2

    audits = client.get("/api/v1/admin/audit-logs", headers=ananya).json()
    assert any(a["action"] == "EMAIL_SENT_APPROVED" for a in audits)

    # Free Local Heuristic LLM test connection returns ok=True
    ai_test = client.post(
        "/api/v1/admin/ai-config/test",
        headers=ananya,
        json={"provider": "local_heuristic", "model_name": "worxpertise-local-agent-v1", "temperature": 0.3},
    )
    assert ai_test.status_code == 200
    assert ai_test.json()["ok"] is True
