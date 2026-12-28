# Deploying Worxpertise AI Mail Assistant on `10.130.9.246`

Matches the exact hosting convention used by your existing projects on `10.130.9.246`:

| Project | Database (PostgreSQL 18 `:5432`) | Port | Launcher |
|---|---|---|---|
| **E-Learning** | `elearning_db` | `5000` (API + UI) | `start.bat` + `database\setup_db.bat` |
| **Bhashini** | — | `5001` API / `3000` UI | `start.bat` |
| **FlowBuilder** | `flowbuilder_db` | `5055` API / `5173` UI | `start.bat` |
| **AI Mail Assistant** | **`worxpertise_mail_db`** | **`8080`** (API + UI) | `start_server.bat` + `database\setup_db.bat` |

## First-Time Setup Steps on `10.130.9.246`

1. **Clone the repository:**
   ```powershell
   cd C:\Projects   # (or wherever elearning / flowbuilder live)
   git clone https://github.com/dev1worxpertise-blip/AI_Mail_Assistant.git
   cd AI_Mail_Assistant
   ```

2. **Initialize PostgreSQL 18 database (`worxpertise_mail_db`):**
   Double-click `database\setup_db.bat` (creates `worxpertise_mail_db` and applies `001_initial_schema.sql`).

3. **Install Backend & Frontend:**
   ```powershell
   cd backend
   uv venv --python 3.12   # or 3.13 / 3.14
   uv pip install -e ".[postgres]"
   cd ..\frontend
   npm install
   npm run build
   cd ..
   ```

4. **Create `backend\.env`** (copy from `.env.example`):
   ```env
   ALLOW_DEMO_AUTH=false
   EMAIL_PROVIDER=graph
   DATABASE_URL=postgresql+psycopg://postgres:YOUR_PG_PASSWORD@localhost:5432/worxpertise_mail_db
   JWT_SECRET_KEY=generate-a-strong-random-secret
   ENCRYPTION_KEY=generate-a-strong-random-secret
   ENTRA_TENANT_ID=your-tenant-id
   ENTRA_CLIENT_ID=your-client-id
   ENTRA_CLIENT_SECRET=your-NEW-rotated-client-secret
   ENTRA_REDIRECT_URI=http://localhost:8080/auth/callback
   CORS_ORIGINS=http://localhost:8080,http://10.130.9.246:8080
   ```

   > **Important Microsoft Entra ID Rule:** Microsoft allows `http://localhost:8080/auth/callback` **without HTTPS**, but for access from *other laptops* on your LAN/internet, Microsoft Entra ID **requires HTTPS** (e.g., `https://mailai.worxpertise.com/auth/callback` behind IIS/Nginx/Caddy). Plain `http://10.130.9.246:8080/auth/callback` will be rejected by Microsoft Sign-In.

5. **Open Windows Firewall port `8080` (if needed):**
   ```powershell
   New-NetFirewallRule -DisplayName "Worxpertise AI Mail Assistant (8080)" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
   ```

6. **Start the Server:**
   Double-click `start_server.bat`! It automatically checks/starts PostgreSQL 18 on `5432`, builds `frontend\dist` if missing, and launches FastAPI serving both `/api/v1/*` and the React UI on port `8080`.
