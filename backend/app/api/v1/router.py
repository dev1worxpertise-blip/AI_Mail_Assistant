"""Aggregated v1 API Router."""
from fastapi import APIRouter

from app.api.v1 import admin, auth, commitments, dashboard, followups, mail, search, training, writing_style

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(mail.router)
api_router.include_router(writing_style.router)
api_router.include_router(training.router)
api_router.include_router(followups.router)
api_router.include_router(commitments.router)
api_router.include_router(search.router)
api_router.include_router(admin.router)
