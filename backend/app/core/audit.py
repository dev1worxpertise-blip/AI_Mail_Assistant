"""Immutable audit logging service."""
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    user_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    status: str = "success",
    details: Optional[dict[str, Any]] = None,
    ip_address: str = "",
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        status=status,
        details_json=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
