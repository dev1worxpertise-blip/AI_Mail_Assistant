"""Microsoft Entra ID OAuth 2.0 token exchange, Graph /me profile fetch, and transparent refresh."""
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decrypt_secret, encrypt_secret
from app.models.entities import MailboxConnection


def _token_endpoint() -> str:
    s = get_settings()
    return f"https://login.microsoftonline.com/{s.entra_tenant_id}/oauth2/v2.0/token"


async def exchange_entra_auth_code(code: str, code_verifier: str) -> dict:
    """Exchanges an Authorization Code + PKCE verifier for Microsoft Graph tokens."""
    s = get_settings()
    if not s.is_entra_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Microsoft Entra ID credentials are not configured in backend/.env.",
        )

    data = {
        "client_id": s.entra_client_id,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": s.entra_redirect_uri,
        "code_verifier": code_verifier,
        "scope": " ".join(s.least_privilege_scopes),
    }
    if s.entra_client_secret:
        data["client_secret"] = s.entra_client_secret

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            _token_endpoint(),
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if resp.status_code >= 400:
            err = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            detail = err.get("error_description") or err.get("error") or resp.text
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Microsoft Entra ID token exchange failed: {detail}",
            )
        return resp.json()


async def fetch_graph_user_profile(access_token: str) -> dict:
    """Reads the signed-in user's profile from Microsoft Graph /me."""
    s = get_settings()
    url = f"{s.graph_base_url.rstrip('/')}/me?$select=id,displayName,mail,userPrincipalName,jobTitle,department"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, headers={"Authorization": f"Bearer {access_token}"})
        if resp.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to read user profile from Microsoft Graph: {resp.text}",
            )
        return resp.json()


async def get_valid_graph_token(db: Session, conn: Optional[MailboxConnection]) -> Optional[str]:
    """Returns a valid decrypted access token for Graph, transparently refreshing if expiring soon."""
    if not conn or conn.provider != "graph":
        return decrypt_secret(conn.encrypted_access_token) if conn else None

    access_token = decrypt_secret(conn.encrypted_access_token)
    refresh_token = decrypt_secret(conn.encrypted_refresh_token)
    now = datetime.now(timezone.utc)

    exp = conn.token_expires_at
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    # Reuse existing token if valid for at least 5 more minutes
    if access_token and exp and exp > now + timedelta(minutes=5):
        return access_token

    if not refresh_token:
        return access_token or None

    s = get_settings()
    data = {
        "client_id": s.entra_client_id,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "scope": " ".join(s.least_privilege_scopes),
    }
    if s.entra_client_secret:
        data["client_secret"] = s.entra_client_secret

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            _token_endpoint(),
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if resp.status_code >= 400:
            conn.status = "reauth_required"
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Microsoft 365 session expired. Please sign in with Microsoft again.",
            )
        tok = resp.json()

    new_access = tok["access_token"]
    new_refresh = tok.get("refresh_token") or refresh_token
    expires_in = int(tok.get("expires_in", 3600))

    conn.encrypted_access_token = encrypt_secret(new_access)
    conn.encrypted_refresh_token = encrypt_secret(new_refresh)
    conn.token_expires_at = now + timedelta(seconds=expires_in)
    conn.status = "connected"
    db.commit()
    return new_access
