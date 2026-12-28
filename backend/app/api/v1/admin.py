"""User & Access Management, Aggregate Team Dashboard (NO private email exposure), AI Config, Audit Logs."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.llm_gateway import LLMGateway
from app.core.audit import record_audit_event
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decrypt_secret, encrypt_secret, get_current_user, require_roles
from app.integrations.email.factory import get_mailbox_provider
from app.models.entities import AuditLog, Commitment, Email, FollowUp, SystemAIConfig, User
from app.schemas.api_schemas import AIConfigUpdateRequest, RoleUpdateRequest

router = APIRouter(prefix="/admin", tags=["User & Access Management"])


@router.get("/users")
def list_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .filter(User.organization_id == current_user.organization_id)
        .order_by(User.full_name.asc())
        .all()
    )
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "job_title": u.job_title,
            "department": u.department,
            "role": u.role,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id, User.organization_id == admin_user.organization_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    old_role = target.role
    target.role = payload.role
    db.commit()
    record_audit_event(
        db,
        action="USER_ROLE_UPDATED",
        resource_type="user",
        resource_id=target.id,
        user_id=admin_user.id,
        organization_id=admin_user.organization_id,
        details={"old_role": old_role, "new_role": payload.role, "target_email": target.email},
    )
    return {"id": target.id, "role": target.role}


@router.get("/team-dashboard")
def team_aggregate_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns AGGREGATE counts only — NEVER exposes another user's email contents or writing profile."""
    users = db.query(User).filter(User.organization_id == current_user.organization_id).all()
    rows = []
    totals = {"total_emails": 0, "escalations": 0, "open_follow_ups": 0, "open_commitments": 0}
    for u in users:
        total_e = db.query(Email).filter(Email.user_id == u.id).count()
        esc_e = db.query(Email).filter(Email.user_id == u.id, Email.is_escalation.is_(True)).count()
        open_f = db.query(FollowUp).filter(FollowUp.user_id == u.id, FollowUp.status == "open").count()
        open_c = db.query(Commitment).filter(Commitment.user_id == u.id, Commitment.status.in_(["open", "in_progress", "overdue"])).count()
        totals["total_emails"] += total_e
        totals["escalations"] += esc_e
        totals["open_follow_ups"] += open_f
        totals["open_commitments"] += open_c
        rows.append(
            {
                "user_name": u.full_name,
                "department": u.department,
                "role": u.role,
                "total_emails": total_e,
                "escalations": esc_e,
                "open_follow_ups": open_f,
                "open_commitments": open_c,
            }
        )
    return {
        "privacy_guarantee": "Aggregate counts only. Individual mailbox messages and personal writing profiles are strictly isolated.",
        "totals": totals,
        "members": rows,
    }


@router.get("/audit-logs")
def get_audit_logs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(AuditLog)
    if current_user.role == "admin":
        q = q.filter(AuditLog.organization_id == current_user.organization_id)
    else:
        q = q.filter(AuditLog.user_id == current_user.id)
    logs = q.order_by(AuditLog.created_at.desc()).limit(60).all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "status": l.status,
            "details": l.details_json,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/ai-config")
def get_ai_config(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cfg = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == current_user.organization_id).first()
    if not cfg:
        s = get_settings()
        return {"provider": s.llm_provider, "model_name": s.llm_model, "endpoint_url": s.llm_endpoint_url, "temperature": 0.3, "has_api_key": bool(s.llm_api_key)}
    return {
        "provider": cfg.provider,
        "model_name": cfg.model_name,
        "endpoint_url": cfg.endpoint_url,
        "temperature": cfg.temperature,
        "has_api_key": bool(cfg.encrypted_api_key),
        "updated_at": cfg.updated_at.isoformat() if cfg.updated_at else None,
    }


@router.put("/ai-config")
def update_ai_config(
    payload: AIConfigUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    cfg = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == admin_user.organization_id).first()
    if not cfg:
        cfg = SystemAIConfig(organization_id=admin_user.organization_id)
        db.add(cfg)
    cfg.provider = payload.provider
    cfg.model_name = payload.model_name
    cfg.endpoint_url = payload.endpoint_url
    cfg.temperature = payload.temperature
    if payload.clear_api_key:
        cfg.encrypted_api_key = ""
    elif payload.api_key:
        cfg.encrypted_api_key = encrypt_secret(payload.api_key)
    db.commit()
    record_audit_event(
        db,
        action="AI_CONFIG_UPDATED",
        resource_type="system_ai_config",
        resource_id=cfg.id,
        user_id=admin_user.id,
        organization_id=admin_user.organization_id,
        details={
            "provider": payload.provider,
            "model": payload.model_name,
            "api_key_rotated": bool(payload.api_key),
            "api_key_cleared": payload.clear_api_key,
        },
    )
    return {
        "status": "updated",
        "provider": cfg.provider,
        "model_name": cfg.model_name,
        "has_api_key": bool(cfg.encrypted_api_key),
    }


@router.post("/ai-config/test")
async def test_ai_config(
    payload: AIConfigUpdateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Tests connectivity to the chosen LLM provider without persisting or leaking API keys."""
    existing = db.query(SystemAIConfig).filter(SystemAIConfig.organization_id == admin_user.organization_id).first()
    api_key = payload.api_key
    if not api_key and not payload.clear_api_key and existing and existing.encrypted_api_key:
        api_key = decrypt_secret(existing.encrypted_api_key)

    gateway = LLMGateway(
        provider=payload.provider,
        model=payload.model_name,
        endpoint_url=payload.endpoint_url,
        api_key=api_key,
        temperature=payload.temperature,
    )
    return await gateway.test_connection()


@router.get("/graph-permissions")
async def get_graph_permissions():
    s = get_settings()
    mock_health = await get_mailbox_provider("mock").health_check()
    graph_health = await get_mailbox_provider("graph").health_check()
    ews_health = await get_mailbox_provider("exchange_ews").health_check()
    return {
        "active_provider": s.email_provider,
        "entra_configured": s.is_entra_configured,
        "scopes": [
            {"scope": "openid / profile / email", "type": "Delegated", "purpose": "Authenticate user identity via Microsoft Entra ID."},
            {"scope": "offline_access", "type": "Delegated", "purpose": "Silent refresh tokens (encrypted at rest)."},
            {"scope": "User.Read", "type": "Delegated", "purpose": "Read signed-in user profile & department."},
            {"scope": "Mail.Read", "type": "Delegated", "purpose": "Read own Inbox, Sent Items, and conversation threads."},
            {"scope": "Mail.ReadWrite", "type": "Delegated", "purpose": "Save user-requested drafts (no auto-delete)."},
            {"scope": "Mail.Send", "type": "Delegated", "purpose": "Send reply ONLY after explicit user approval."},
        ],
        "excluded_capabilities": [
            "No auto-delete operations",
            "No auto-forward operations",
            "No application-wide Mail.ReadWrite (no cross-mailbox access)",
            "No Outlook 2016 desktop scraping",
        ],
        "adapters": [graph_health, ews_health, mock_health],
    }
