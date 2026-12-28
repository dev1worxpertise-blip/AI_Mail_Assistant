# Database Schema — PostgreSQL 16

The authoritative DDL is maintained at [`database/migrations/001_initial_schema.sql`](../database/migrations/001_initial_schema.sql).

## Core Tables & Isolation Strategy

Every user-owned table carries `user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE` and enforces Row-Level Security (RLS) in PostgreSQL using `current_setting('app.current_user_id', true)`.

| Table | Purpose | Sensitive / Encrypted Fields |
|---|---|---|
| `organizations` | Enterprise tenant registry (supports Entra Tenant ID) | `entra_tenant_id` |
| `users` | Authenticated users, RBAC role (`admin`, `manager`, `member`), department, Entra OID | `entra_oid`, `password_hash` (dev-only) |
| `mailbox_connections` | User-specific mailbox provider binding (Graph / EWS / Mock), sync cursor | `encrypted_access_token`, `encrypted_refresh_token` |
| `emails` | Synced Inbox & Sent Items metadata, raw & cleaned body, AI intelligence fields | `body_raw` (encrypted option in prod) |
| `email_threads` | Conversation rollups, sender context, latest status | — |
| `writing_profiles` | Per-user named writing style profiles (greetings, closings, formality, tone, vocabulary, instructions, use/avoid phrases) | — |
| `style_sample_emails` | Uploaded or selected Sent Items used for training/relearning, cleaned text & exclusion flags | — |
| `response_drafts` | Generated replies with pipeline trace, tone option, profile ID, edit diff, explicit approval & send status | — |
| `response_feedback` | User corrections, ratings (1–5), edit distance notes feeding back into writing style learning | — |
| `follow_ups` | Emails awaiting replies, due dates, priority, snooze/resolved status, suggested draft | — |
| `commitments` | Promised delivery dates, pending approvals, user commitments, owner direction, status | — |
| `daily_briefings` | Persisted AI daily executive briefings per user/date with KPI snapshot | — |
| `audit_logs` | Immutable append-only audit log of auth, reads, AI runs, sends, admin actions | `ip_address`, `metadata_json` |
| `system_ai_configs` | Configurable LLM provider/model settings per organization (no secrets returned in API) | `encrypted_api_key` |

## Indexing Highlights

- Composite index on `emails(user_id, folder, received_at DESC)` for fast inbox/sent pagination.
- Composite index on `emails(user_id, conversation_id)` for instant thread retrieval.
- Composite index on `follow_ups(user_id, status, due_date)` and `commitments(user_id, status, due_date)` for dashboard & briefing aggregation.
- GIN index (PostgreSQL) on `emails` subject/sender/body search vector for fast hybrid search.
