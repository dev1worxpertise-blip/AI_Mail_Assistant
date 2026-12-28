# Worxpertise AI Mail Assistant — System Architecture

## 1. Executive Overview

**Worxpertise AI Mail Assistant** is an enterprise-grade, multi-user AI email intelligence and response workspace built to integrate with **Microsoft 365 / Exchange Online** via the **Microsoft Graph API** and **Microsoft Entra ID (OAuth 2.0 / OIDC)**.

> **Exchange Integration Principle:** Outlook 2016 desktop is strictly a client application and is never treated as a backend API. All mailbox access runs server-side against the authenticated Exchange mailbox via supported APIs (Microsoft Graph API for Exchange Online, with a modular `MailboxProvider` interface allowing Exchange Server / Hybrid EWS evaluation independently).

## 2. High-Level Architecture

```mermaid
flowchart LR
    User["User Browser\n(React + TypeScript)"] -->|HTTPS / Bearer JWT| API["FastAPI Backend\n(REST API + RBAC + Audit)"]
    API --> Auth["Microsoft Entra ID\nOAuth 2.0 / PKCE\n(+ Demo JWT in dev)"]
    API --> Sec["Encryption Layer\n(Fernet AES-128-CBC + HMAC)"]
    API --> DB[("PostgreSQL 16\n(RLS Per-User Isolation)")]
    API --> MailPort["MailboxProvider Interface\n(Modular Integration Layer)"]
    MailPort --> Graph["MicrosoftGraphProvider\n(Exchange Online / Graph v1.0)"]
    MailPort --> EWS["ExchangeEwsAdapter\n(Future Evaluation Stub)"]
    MailPort --> Mock["MockMailboxProvider\n(Unconfigured Dev / Demo)"]
    API --> AIOrch["AI Agent Orchestrator\n(LLMGateway)"]
    AIOrch --> Cleaner["Email Cleaner\n(Sig/Quote/Auto Stripper)"]
    AIOrch --> Intel["Email Intelligence\n& Briefing Agent"]
    AIOrch --> Style["Writing Style Analyzer\n(Sent Items Profiler)"]
    AIOrch --> Resp["Smart Response Engine\n(8-Step Pipeline)"]
    AIOrch --> Commit["Follow-up & Commitment\nExtractor"]
    AIOrch --> Search["Email Search Assistant"]
    AIOrch --> LLM["Configurable LLM Backend\n(OpenAI / Azure OpenAI /\nAnthropic / Ollama / Local)"]
```

## 3. Core Architectural Principles

1. **Strict Per-User Isolation:** Every mailbox record, thread, writing profile, sample email, draft, follow-up, commitment, and search result is scoped to `user_id`. PostgreSQL Row-Level Security (RLS) policies enforce isolation at the database layer in addition to FastAPI dependency guards. Team dashboards expose **only aggregate counts**—never another user's email content or writing profile.
2. **Human-in-the-Loop Safety:** No email is ever sent automatically. Sending requires an explicit user-approved draft (`approved_by_user = true` + confirmation token). No auto-delete or auto-forward operations exist anywhere in the API or provider interface.
3. **Zero Vendor Lock-In:**
   - Email provider abstracted behind `MailboxProvider`.
   - LLM provider abstracted behind `LLMProvider` (Azure OpenAI, OpenAI, Anthropic, self-hosted Ollama/vLLM, or deterministic local heuristic engine).
   - Database layer uses SQLAlchemy 2.0 targeting PostgreSQL 16 (with automatic SQLite local dev fallback when PostgreSQL is unavailable).
4. **Data Minimization & Encryption at Rest:** OAuth refresh/access tokens, provider credentials, and sensitive configuration secrets are encrypted at rest before persistence. Full audit trail logs every security-relevant event.
5. **Incremental Delivery:** Designed cleanly across Phases 1–5 so enterprise teams can onboard Microsoft 365 tenant credentials and LLM keys via environment configuration without code changes.

## 4. Modular Folder Structure

```text
worxpertise-mail-assistant/
├── docker-compose.yml              # PostgreSQL 16 + FastAPI Backend + React Frontend
├── .env.example                    # Complete configuration template
├── README.md                       # Setup, architecture & verification guide
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── API_SPEC.md
│   ├── SECURITY_AND_PERMISSIONS.md
│   └── IMPLEMENTATION_PLAN.md
├── database/
│   └── migrations/
│       └── 001_initial_schema.sql  # PostgreSQL 16 DDL + indexes + RLS policies
├── backend/
│   ├── pyproject.toml              # FastAPI, SQLAlchemy, Cryptography, MSAL/httpx deps
│   ├── Dockerfile
│   └── app/
│       ├── main.py                 # FastAPI app factory, CORS, lifespan seeding
│       ├── core/
│       │   ├── config.py           # Pydantic Settings (env-driven)
│       │   ├── database.py         # SQLAlchemy engine/session (PG + SQLite fallback)
│       │   ├── security.py         # JWT, Entra ID hook, Fernet encryption, RBAC
│       │   └── audit.py            # Immutable audit logger
│       ├── models/
│       │   └── entities.py         # Complete relational ORM models
│       ├── schemas/
│       │   └── api_schemas.py      # Pydantic v2 request/response DTOs
│       ├── integrations/
│       │   └── email/
│       │       ├── base.py         # Abstract MailboxProvider protocol
│       │       ├── graph_provider.py
│       │       ├── exchange_ews_stub.py
│       │       ├── mock_provider.py
│       │       └── factory.py
│       ├── ai/
│       │   ├── llm_gateway.py      # Configurable LLM adapter + local fallback
│       │   ├── email_cleaner.py    # Signature, quote chain & auto-mail filter
│       │   ├── email_intelligence.py
│       │   ├── style_analyzer.py   # Sent Items statistical & linguistic profiler
│       │   ├── response_generator.py
│       │   ├── commitment_extractor.py
│       │   ├── briefing_service.py
│       │   └── search_assistant.py
│       ├── services/
│       │   └── seed_service.py     # Multi-user realistic enterprise demo seed
│       └── api/
│           └── v1/
│               ├── router.py
│               ├── auth.py
│               ├── dashboard.py
│               ├── mail.py
│               ├── writing_style.py
│               ├── training.py
│               ├── followups.py
│               ├── commitments.py
│               ├── search.py
│               └── admin.py
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── Dockerfile
    ├── index.html
    └── src/
        ├── main.tsx
        ├── index.css
        ├── App.tsx
        ├── types/index.ts
        ├── lib/api.ts
        ├── context/AuthContext.tsx
        ├── components/
        │   ├── Layout.tsx
        │   ├── StatusBadge.tsx
        │   ├── ConfirmSendModal.tsx
        │   └── StyleRadarBars.tsx
        └── pages/
            ├── DashboardPage.tsx
            ├── SmartInboxPage.tsx
            ├── EmailIntelligencePage.tsx
            ├── WritingStylePage.tsx
            ├── TrainingCentrePage.tsx
            ├── FollowUpManagerPage.tsx
            ├── CommitmentTrackerPage.tsx
            ├── DailyBriefingPage.tsx
            ├── SearchAssistantPage.tsx
            └── AdminPage.tsx
```
