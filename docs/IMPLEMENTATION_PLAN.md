# Implementation Plan (Incremental Phases)

| Phase | Scope | Status in This Delivery |
|---|---|---|
| **Phase 1: Foundation & Auth** | Project scaffolding, PostgreSQL schema + RLS, FastAPI core, Entra ID OAuth 2.0 hook + Dev JWT, modular `MailboxProvider` (`MicrosoftGraphProvider`, `ExchangeEwsAdapterStub`, `MockMailboxProvider`), mailbox reading & sync, audit logging | Implemented & runnable |
| **Phase 2: Email Intelligence & Smart Inbox** | Signature/quote/auto-mail cleaner, urgency/sentiment/intent scoring, executive summarization, escalation detection, Smart Inbox 3-pane UI, Email Intelligence view | Implemented & runnable |
| **Phase 3: Personal Writing Style, AI Training & Smart Response** | Automated Sent Items analyzer (9 linguistic dimensions), multi-profile management, AI Training Centre (upload `.txt`/`.eml`, select Sent Items, instructions, use/avoid phrases), 8-step Smart Response Engine with 5 tones, explicit send approval modal, feedback loop | Implemented & runnable |
| **Phase 4: Follow-up, Commitments & Daily Briefing** | Awaiting-response detector, commitment & approval extractor, Follow-up Manager with suggested drafts, Commitment Tracker workflow, AI Daily Email Briefing, Natural-language Email Search Assistant | Implemented & runnable |
| **Phase 5: Multi-User, Team Dashboard & Hardening** | Strict multi-user isolation (two distinct realistic demo users to verify zero leakage), RBAC User & Access Management, Team aggregate dashboard (counts only), Graph permission matrix, LLM provider config UI, Audit Log viewer, Docker Compose deployment | Implemented & runnable (ready for Entra ID & PG credentials plug-in) |

## Next Steps for Enterprise Rollout
1. Register an Enterprise App in **Microsoft Entra ID** and configure Redirect URI + delegated scopes (`User.Read`, `Mail.Read`, `Mail.ReadWrite`, `Mail.Send`, `offline_access`).
2. Populate `.env` with `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, `ENTRA_CLIENT_SECRET`, `EMAIL_PROVIDER=graph`, `ALLOW_DEMO_AUTH=false`, and production `ENCRYPTION_KEY` / `JWT_SECRET_KEY`.
3. Configure `DATABASE_URL` pointing to managed PostgreSQL 16 and apply `database/migrations/001_initial_schema.sql`.
4. Configure enterprise LLM endpoint (`LLM_PROVIDER=azure_openai` or `openai`/`anthropic`/`ollama`).
5. Run security penetration tests, load tests on delta sync webhooks, and optionally evaluate `ExchangeEwsAdapterStub` if on-prem/hybrid Exchange mailboxes require support.
