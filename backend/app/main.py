"""FastAPI entry point for Worxpertise AI Mail Assistant."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.services.seed_service import seed_database_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Enterprise-grade AI-powered email management API integrated with Microsoft Graph & Entra ID.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/api/v1/health", tags=["System"])
    def health():
        return {
            "status": "healthy",
            "app": settings.app_name,
            "version": settings.app_version,
            "email_provider": settings.email_provider,
            "llm_provider": settings.llm_provider,
            "entra_configured": settings.is_entra_configured,
        }

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
