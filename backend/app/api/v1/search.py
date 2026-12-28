"""Natural-language Email Search Assistant routes."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.search_assistant import search_emails_assistant
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import Email, User
from app.schemas.api_schemas import SearchQueryRequest

router = APIRouter(prefix="/search", tags=["Email Search Assistant"])


@router.post("/ask")
def ask_search_assistant(
    payload: SearchQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emails = db.query(Email).filter(Email.user_id == current_user.id).all()
    result = search_emails_assistant(payload.query, emails, folder=payload.folder, priority=payload.priority)
    record_audit_event(
        db,
        action="EMAIL_SEARCH_QUERY",
        resource_type="email_search",
        resource_id=current_user.id,
        user_id=current_user.id,
        organization_id=current_user.organization_id,
        details={"query": payload.query, "match_count": result["match_count"]},
    )
    return result
