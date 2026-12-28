"""Environment-driven application configuration."""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Worxpertise AI Mail Assistant"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = True
    allow_demo_auth: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Database: PostgreSQL in production; falls back to local SQLite if unset
    database_url: str = ""

    # Security keys (override via env / Key Vault in production)
    jwt_secret_key: str = "worxpertise-dev-jwt-secret-change-in-production-9f8e7d6c"
    encryption_key: str = "worxpertise-dev-fernet-seed-change-in-production-1a2b3c4d"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Email Integration: mock | graph | exchange_ews
    email_provider: str = "mock"

    # Microsoft Entra ID OAuth 2.0
    entra_tenant_id: str = ""
    entra_client_id: str = ""
    entra_client_secret: str = ""
    entra_redirect_uri: str = "http://localhost:5173/auth/callback"
    graph_base_url: str = "https://graph.microsoft.com/v1.0"

    # Configurable LLM Provider: local_heuristic | openai | azure_openai | anthropic | ollama
    llm_provider: str = "local_heuristic"
    llm_model: str = "worxpertise-local-agent-v1"
    llm_api_key: str = ""
    llm_endpoint_url: str = ""

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.strip():
            return self.database_url.strip()
        data_dir = Path(__file__).resolve().parents[2] / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{data_dir / 'worxpertise_mail.db'}"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_entra_configured(self) -> bool:
        return bool(self.entra_tenant_id and self.entra_client_id)

    @property
    def least_privilege_scopes(self) -> List[str]:
        return [
            "openid",
            "profile",
            "email",
            "offline_access",
            "User.Read",
            "Mail.Read",
            "Mail.ReadWrite",
            "Mail.Send",
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
