# Worxpertise AI Mail Assistant

Enterprise-grade, multi-user AI email management workspace designed for **Microsoft 365 / Exchange Online** via **Microsoft Graph API** and **Microsoft Entra ID (OAuth 2.0 / PKCE)**.

## Documentation

| Document | Contents |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, Mermaid diagram, modular folder structure |
| [DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | PostgreSQL 16 schema, encryption strategy, RLS isolation |
| [API_SPEC.md](docs/API_SPEC.md) | Complete REST API contract (`/api/v1`) |
| [SECURITY_AND_PERMISSIONS.md](docs/SECURITY_AND_PERMISSIONS.md) | Entra ID OAuth 2.0, least-privilege Graph scopes, approval gates |
| [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) | Phases 1–5 delivery status & enterprise rollout checklist |
| [001_initial_schema.sql](database/migrations/001_initial_schema.sql) | Authoritative PostgreSQL 16 DDL + Row-Level Security policies |

## Quickstart (Local Development — Mock Exchange Mode)

No Microsoft 365 credentials or external API keys are required to explore the working application locally. It starts with two isolated enterprise demo mailboxes (`ananya.sharma@worxpertise.com` — VP Operations / Admin, and `rahul.mehta@worxpertise.com` — Head of Finance / Manager).

### 1. Start FastAPI Backend
```bash
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --reload --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Start React + TypeScript Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Production / Docker Compose (with PostgreSQL 16)
```bash
cp .env.example .env
# Populate ENTRA_*, EMAIL_PROVIDER=graph, LLM_*, JWT_SECRET_KEY, ENCRYPTION_KEY, ALLOW_DEMO_AUTH=false
docker compose up --build -d
```

## Exchange Integration Note

Outlook 2016 desktop is **not** used as a backend integration layer. All mailbox operations run through the modular `MailboxProvider` interface (`backend/app/integrations/email/`):
- `MicrosoftGraphProvider` — Recommended Exchange Online / Microsoft 365 integration.
- `ExchangeEwsAdapterStub` — Isolated stub reserved for separate on-prem/hybrid Exchange evaluation.
- `MockMailboxProvider` — Multi-user realistic mock mailboxes for dev/demo.
