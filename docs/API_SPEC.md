# REST API Specification (`/api/v1`)

All endpoints (except `/health`, `/auth/entra/login`, `/auth/entra/callback`, `/auth/demo/users`, `/auth/demo/login`) require `Authorization: Bearer <JWT>`. Every resource query is strictly scoped to the authenticated user's `user_id` unless an explicit admin aggregate endpoint is called (which never returns email contents or writing profiles).

## 1. Authentication (`/api/v1/auth`)
- `GET /auth/config` — Returns active auth mode, Entra ID configured flag, mailbox provider mode, AI provider mode.
- `GET /auth/entra/login` — Generates Microsoft Entra ID OAuth 2.0 Authorization URL (Authorization Code + PKCE).
- `POST /auth/entra/callback` — Exchanges authorization code, validates ID token, provisions/updates user, encrypts Graph tokens, issues app JWT.
- `GET /auth/demo/users` — Lists demo accounts (only when `ALLOW_DEMO_AUTH=true`).
- `POST /auth/demo/login` — Issues JWT for a selected demo user (only when `ALLOW_DEMO_AUTH=true`).
- `GET /auth/me` — Returns authenticated user profile & mailbox connection summary.

## 2. Dashboard & Daily Briefing (`/api/v1/dashboard`)
- `GET /dashboard/summary` — Live KPI counts (`total_emails`, `important_emails`, `pending_responses`, `follow_ups_due`, `open_commitments`, `escalations`), category & priority breakdowns, latest briefing.
- `GET /dashboard/briefing` — Fetches today's AI Daily Email Briefing (generates if missing).
- `POST /dashboard/briefing/regenerate` — Regenerates Daily Email Briefing from current DB state.

## 3. Smart Inbox, Intelligence & Smart Response (`/api/v1/mail`)
- `GET /mail/messages` — Paginated, filtered messages (`folder=inbox|sent`, `priority`, `unread_only`, `escalations_only`, `awaiting_reply`, `search`).
- `GET /mail/messages/{email_id}` — Full email detail, raw vs cleaned body, AI intelligence breakdown, conversation thread history, linked commitments/follow-ups.
- `POST /mail/messages/{email_id}/analyze` — Runs Email Intelligence analyzer on a message.
- `POST /mail/sync` — Pulls new messages from configured `MailboxProvider` (Graph or Mock).
- `POST /mail/messages/{email_id}/generate-reply` — Executes 8-step Smart Response Engine with selected `tone` (`professional`, `friendly`, `assertive`, `diplomatic`, `short_and_direct`), `writing_profile_id`, and optional `custom_instruction`.
- `GET /mail/drafts` — Lists user's generated drafts.
- `PATCH /mail/drafts/{draft_id}` — Saves user edits to a draft before sending.
- `POST /mail/drafts/{draft_id}/feedback` — Captures rating, feedback comment, and learned corrections.
- `POST /mail/drafts/{draft_id}/send` — **Requires explicit `approved_by_user: true` and `confirmation_phrase` matching.** Sends through `MailboxProvider`, marks draft sent, logs immutable audit entry.

## 4. Personal Writing Style Intelligence (`/api/v1/writing-style`)
- `GET /writing-style/profiles` — Lists authenticated user's writing profiles.
- `POST /writing-style/profiles` — Creates a named writing profile.
- `PATCH /writing-style/profiles/{profile_id}` — Updates manual writing preferences, instructions, tone defaults, phrases to use/avoid.
- `DELETE /writing-style/profiles/{profile_id}` — Deletes a non-default custom writing profile.
- `POST /writing-style/analyse-sent` — Runs automated Sent Items analysis (excluding signatures, quoted chains, automated messages) and returns full style metrics preview.
- `POST /writing-style/train` — Persists learned metrics & sample insights into the selected profile (`Train My AI`).
- `POST /writing-style/relearn` — Re-runs full analysis combining Sent Items + curated sample emails + feedback history (`Relearn Writing Style`).
- `POST /writing-style/preview` — Generates a side-by-side response preview using the selected profile and tone.

## 5. AI Training Centre (`/api/v1/training`)
- `GET /training/samples` — Lists user's sample emails (uploaded & selected sent items).
- `POST /training/samples` — Adds a pasted/uploaded sample email (automatically cleans signatures/quotes).
- `POST /training/samples/upload` — Multipart upload for `.txt`/`.eml` sample email files.
- `POST /training/samples/from-sent` — Selects existing Sent Items into the training set.
- `DELETE /training/samples/{sample_id}` — Removes a sample email.
- `GET /training/feedback` — Lists user's response feedback history.

## 6. Follow-up Manager (`/api/v1/followups`)
- `GET /followups` — Lists follow-ups (`status`, `overdue_only`).
- `POST /followups` — Creates a manual follow-up.
- `PATCH /followups/{followup_id}` — Updates status (`open`, `snoozed`, `completed`), due date, notes.
- `POST /followups/{followup_id}/draft` — Generates a contextual follow-up draft using the user's writing profile.
- `POST /followups/extract` — Scans inbox/sent to auto-identify emails awaiting response.

## 7. Commitment Tracker (`/api/v1/commitments`)
- `GET /commitments` — Lists commitments (`direction=made_by_me|owed_to_me|approval_pending`, `status`).
- `POST /commitments` — Creates a commitment.
- `PATCH /commitments/{commitment_id}` — Updates status (`open`, `in_progress`, `completed`, `overdue`), due date, notes.
- `POST /commitments/extract` — Scans emails to detect promised delivery dates, approvals, and commitments.

## 8. Email Search Assistant (`/api/v1/search`)
- `POST /search/ask` — Natural-language + structured email search returning synthesized AI answer, detected intent/filters, and ranked matching emails (scoped strictly to authenticated user).

## 9. User & Access Management (`/api/v1/admin`)
- `GET /admin/users` — Lists tenant users & roles (Admin/Manager only; no mailbox contents).
- `PATCH /admin/users/{user_id}/role` — Updates RBAC role (Admin only; audited).
- `GET /admin/team-dashboard` — Aggregate team productivity & SLA metrics (counts only; NEVER exposes private emails or writing profiles).
- `GET /admin/audit-logs` — Paginated audit logs (Admin sees org logs; Member sees own logs).
- `GET /admin/ai-config` / `PUT /admin/ai-config` — View/update configurable LLM provider & model metadata (API key write-only & encrypted).
- `GET /admin/graph-permissions` — Displays least-privilege Microsoft Graph scope matrix and Exchange adapter status.
