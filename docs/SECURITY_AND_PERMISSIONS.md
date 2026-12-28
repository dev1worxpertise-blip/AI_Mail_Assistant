# Security, Authentication & Least-Privilege Permissions

## 1. Microsoft Entra ID OAuth 2.0 Authentication

- Protocol: **OAuth 2.0 Authorization Code Flow with PKCE (S256)** + OpenID Connect.
- Tenant configuration: Single-tenant recommended for enterprise deployments (`ENTRA_TENANT_ID`).
- Server validates `id_token` signatures against Microsoft Entra ID JWKS endpoint (`iss`, `aud`, `exp`, `tid`).
- Refresh/access tokens are **never** sent to the browser; they are encrypted server-side with Fernet (authenticated AES-128-CBC + HMAC-SHA256) derived from `ENCRYPTION_KEY`.
- Local Demo Auth (`ALLOW_DEMO_AUTH=true`) exists solely for local development and evaluation when Entra ID credentials are not yet provisioned. Set `ALLOW_DEMO_AUTH=false` in production.

## 2. Least-Privilege Microsoft Graph Permissions (Delegated)

| Scope | Justification | Risk Mitigation |
|---|---|---|
| `openid`, `profile`, `email` | Authenticate user identity & map Entra `oid` | Standard OIDC |
| `offline_access` | Refresh tokens silently for delta sync | Encrypted at rest |
| `User.Read` | Read authenticated user's display name, department & email | Own profile only |
| `Mail.Read` | Read Inbox, Sent Items, and conversation history for analysis & style learning | User-specific delegated scope only |
| `Mail.ReadWrite` | Create drafts when requested by user | Never deletes existing mail |
| `Mail.Send` | Send a reply **only after explicit user approval** | Gated by confirmation flag + audit log |

**Explicitly NOT Requested:**
- No `Mail.Read.Shared` or application-wide `Mail.ReadWrite` (prevents cross-mailbox access).
- No `Directory.ReadWrite.All`.
- No automatic delete or forward permissions/actions in application logic.

## 3. Data Isolation Guarantees

1. **API Layer:** Every query injects `current_user.id` derived solely from the signed JWT—never from request body/query parameters.
2. **Database Layer (PostgreSQL 16):** Row-Level Security (RLS) policies on all mailbox, writing profile, sample, draft, follow-up, commitment, and briefing tables.
3. **Team Dashboard Isolation:** `/api/v1/admin/team-dashboard` returns **aggregated counts only** (total emails, pending responses, overdue follow-ups, open commitments per user). Email subjects, bodies, recipients, and writing profiles are never exposed to other users or admins.

## 4. Human-in-the-Loop Safety Controls

- `POST /api/v1/mail/drafts/{draft_id}/send` rejects requests unless `approved_by_user == true` AND `confirmation_token` matches the draft review state.
- Sending records an immutable `audit_logs` entry containing `user_id`, `draft_id`, `recipient`, `subject`, `tone`, `provider`, and timestamp.
- No background worker or AI agent can invoke `send_message`, `delete_message`, or `forward_message`.

## 5. Encryption & Secret Management

- Symmetric encryption key sourced from `ENCRYPTION_KEY` env / Azure Key Vault in production.
- Secrets are write-only on `/api/v1/admin/ai-config` and masked in all API responses.
- CORS restricted to configured `CORS_ORIGINS`.
