"""Authentication routes: Microsoft Entra ID OAuth 2.0 + gated dev demo login."""
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    build_entra_authorize_url,
    create_access_token,
    encrypt_secret,
    generate_pkce_pair,
    get_current_user,
)
from app.integrations.email.token_service import exchange_entra_auth_code, fetch_graph_user_profile
from app.models.entities import MailboxConnection, Organization, User
from app.schemas.api_schemas import DemoLoginRequest, EntraCallbackRequest
from app.services.graph_sync_service import sync_user_mailbox

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/config")
def get_auth_config():
    s = get_settings()
    return {
        "app_name": s.app_name,
        "allow_demo_auth": s.allow_demo_auth,
        "entra_configured": s.is_entra_configured,
        "email_provider": s.email_provider,
        "llm_provider": s.llm_provider,
        "llm_model": s.llm_model,
        "least_privilege_scopes": s.least_privilege_scopes,
        "database_mode": "postgresql" if s.database_url.startswith("postgresql") else "sqlite_dev_fallback",
    }


@router.get("/entra/login")
def entra_login():
    verifier, challenge = generate_pkce_pair()
    state = secrets.token_urlsafe(24)
    authorize_url = build_entra_authorize_url(state=state, code_challenge=challenge)
    return {
        "authorize_url": authorize_url,
        "state": state,
        "code_verifier": verifier,
        "note": "Store code_verifier securely in session storage and submit to /auth/entra/callback.",
    }


@router.post("/entra/callback")
async def entra_callback(payload: EntraCallbackRequest, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    if not s.is_entra_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Microsoft Entra ID tenant credentials are not yet configured in backend/.env.",
        )

    tok = await exchange_entra_auth_code(code=payload.code, code_verifier=payload.code_verifier)
    access_token = tok["access_token"]
    refresh_token = tok.get("refresh_token", "")
    expires_in = int(tok.get("expires_in", 3600))
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    profile = await fetch_graph_user_profile(access_token)
    email = (profile.get("mail") or profile.get("userPrincipalName") or "").strip().lower()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Microsoft Graph did not return an email address for this account.",
        )
    entra_oid = profile.get("id")
    full_name = profile.get("displayName") or email.split("@")[0]
    job_title = profile.get("jobTitle") or ""
    department = profile.get("department") or ""
    domain = email.split("@")[-1] if "@" in email else "worxpertise.com"

    # Find or create organization
    org = db.query(Organization).filter(Organization.entra_tenant_id == s.entra_tenant_id).first()
    if not org:
        org = db.query(Organization).filter(Organization.domain == domain).first()
    if not org:
        org = db.query(Organization).first()
    if not org:
        org = Organization(name=domain.split(".")[0].title(), domain=domain, entra_tenant_id=s.entra_tenant_id)
        db.add(org)
        db.flush()
    elif not org.entra_tenant_id and s.entra_tenant_id not in ("common", "organizations"):
        org.entra_tenant_id = s.entra_tenant_id

    # Upsert user (first real Entra user becomes admin if no Entra users exist yet)
    user = db.query(User).filter((User.entra_oid == entra_oid) | (User.email == email)).first()
    now = datetime.now(timezone.utc)
    if user:
        user.entra_oid = entra_oid
        user.full_name = full_name or user.full_name
        user.job_title = job_title or user.job_title
        user.department = department or user.department
        user.last_login_at = now
    else:
        existing_entra_count = db.query(User).filter(User.entra_oid.is_not(None)).count()
        user = User(
            organization_id=org.id,
            email=email,
            full_name=full_name,
            job_title=job_title,
            department=department,
            role="admin" if existing_entra_count == 0 else "member",
            entra_oid=entra_oid,
            last_login_at=now,
        )
        db.add(user)
        db.flush()

    # Store encrypted Graph OAuth tokens in MailboxConnection
    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == user.id).first()
    if conn:
        conn.provider = "graph"
        conn.mailbox_address = email
        conn.encrypted_access_token = encrypt_secret(access_token)
        if refresh_token:
            conn.encrypted_refresh_token = encrypt_secret(refresh_token)
        conn.token_expires_at = expires_at
        conn.status = "connected"
    else:
        conn = MailboxConnection(
            user_id=user.id,
            provider="graph",
            mailbox_address=email,
            encrypted_access_token=encrypt_secret(access_token),
            encrypted_refresh_token=encrypt_secret(refresh_token),
            token_expires_at=expires_at,
            status="connected",
        )
        db.add(conn)
    db.commit()
    db.refresh(user)
    db.refresh(conn)

    # Initial sync of Inbox & Sent Items + bootstrap Personal Writing Style profile
    sync_summary = {"new_messages": 0, "provider": "graph"}
    try:
        sync_summary = await sync_user_mailbox(db, user, limit_per_folder=50)
    except Exception as exc:
        record_audit_event(
            db,
            action="INITIAL_GRAPH_SYNC_WARNING",
            resource_type="mailbox_connection",
            resource_id=email,
            user_id=user.id,
            organization_id=user.organization_id,
            status="warning",
            details={"error": str(exc)},
            ip_address=request.client.host if request.client else "",
        )

    app_jwt = create_access_token(user.id, user.email, user.role, user.organization_id)
    record_audit_event(
        db,
        action="USER_LOGIN_ENTRA",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        organization_id=user.organization_id,
        details={"email": email, "synced_messages": sync_summary.get("new_messages", 0)},
        ip_address=request.client.host if request.client else "",
    )
    return {
        "access_token": app_jwt,
        "token_type": "bearer",
        "sync_summary": sync_summary,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "job_title": user.job_title,
            "department": user.department,
            "role": user.role,
            "mailbox_provider": "graph",
            "last_synced_at": conn.last_synced_at.isoformat() if conn.last_synced_at else None,
        },
    }


@router.get("/demo/users")
def list_demo_users(db: Session = Depends(get_db)):
    if not get_settings().allow_demo_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo auth is disabled.")
    users = db.query(User).filter(User.is_active.is_(True)).order_by(User.full_name.asc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "job_title": u.job_title,
            "department": u.department,
            "role": u.role,
        }
        for u in users
    ]


@router.post("/demo/login")
def demo_login(payload: DemoLoginRequest, request: Request, db: Session = Depends(get_db)):
    if not get_settings().allow_demo_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo auth is disabled.")
    user = db.query(User).filter(User.email == payload.email.strip().lower(), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user not found.")

    user.last_login_at = datetime.now(timezone.utc)
    token = create_access_token(user.id, user.email, user.role, user.organization_id)
    record_audit_event(
        db,
        action="USER_LOGIN_DEMO",
        resource_type="user",
        resource_id=user.id,
        user_id=user.id,
        organization_id=user.organization_id,
        details={"email": user.email},
        ip_address=request.client.host if request.client else "",
    )
    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == user.id).first()
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "job_title": user.job_title,
            "department": user.department,
            "role": user.role,
            "mailbox_provider": conn.provider if conn else "mock",
            "last_synced_at": conn.last_synced_at.isoformat() if conn and conn.last_synced_at else None,
        },
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conn = db.query(MailboxConnection).filter(MailboxConnection.user_id == current_user.id).first()
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "job_title": current_user.job_title,
        "department": current_user.department,
        "role": current_user.role,
        "mailbox": {
            "provider": conn.provider if conn else "mock",
            "address": conn.mailbox_address if conn else current_user.email,
            "status": conn.status if conn else "disconnected",
            "last_synced_at": conn.last_synced_at.isoformat() if conn and conn.last_synced_at else None,
        },
    }
