# Ubuntu Deployment Guide — Server `10.130.9.246` (PM2 + Nginx + PostgreSQL)

Matches the exact pattern of `elearning`, `flowchart`, and `voicebot` under `/home/administrator/apps/`.

## 1. Clone into `~/apps/mail-assistant`
```bash
cd ~/apps
git clone https://github.com/dev1worxpertise-blip/AI_Mail_Assistant.git mail-assistant
cd ~/apps/mail-assistant
```

## 2. Create PostgreSQL Database & Apply Schema
```bash
sudo -u postgres psql -c "CREATE DATABASE worxpertise_mail_db;"
sudo -u postgres psql -d worxpertise_mail_db -f database/migrations/001_initial_schema.sql
```
*(If `postgres` user doesn't have a password yet, set one: `sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'YOUR_STRONG_PASSWORD';"`)*

## 3. Install Backend (Python 3.12 venv) & Build Frontend
```bash
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip
cd ~/apps/mail-assistant/backend
python3 -m venv .venv
./.venv/bin/pip install --upgrade pip
./.venv/bin/pip install -e ".[postgres]"

cd ~/apps/mail-assistant/frontend
npm install
npm run build
```

## 4. Configure `backend/.env`
```bash
cp ~/apps/mail-assistant/.env.example ~/apps/mail-assistant/backend/.env
nano ~/apps/mail-assistant/backend/.env
```
Set:
```env
ALLOW_DEMO_AUTH=false
EMAIL_PROVIDER=graph
DATABASE_URL=postgresql+psycopg://postgres:YOUR_STRONG_PASSWORD@127.0.0.1:5432/worxpertise_mail_db
JWT_SECRET_KEY=<generate-random-hex>
ENCRYPTION_KEY=<generate-random-hex>
ENTRA_TENANT_ID=your-tenant-id
ENTRA_CLIENT_ID=your-client-id
ENTRA_CLIENT_SECRET=your-NEW-rotated-client-secret
ENTRA_REDIRECT_URI=https://mailai.worxpertise.com/auth/callback
CORS_ORIGINS=https://mailai.worxpertise.com
```
*(Tip: generate strong keys with `python3 -c "import secrets; print(secrets.token_hex(32))"`)*

## 5. Start with PM2 (Same as `elearning-backend`, `flowchart-backend`, `voicebot-backend`)
```bash
cd ~/apps/mail-assistant
pm2 start deploy/ubuntu/ecosystem.config.cjs
pm2 save
pm2 status
```

## 6. Enable Nginx Reverse Proxy
```bash
sudo cp ~/apps/mail-assistant/deploy/ubuntu/nginx-mail-assistant.conf /etc/nginx/sites-available/mail-assistant
sudo ln -sf /etc/nginx/sites-available/mail-assistant /etc/nginx/sites-enabled/mail-assistant
sudo nginx -t && sudo systemctl reload nginx
```

## 7. Optional: Add HTTPS (Required by Microsoft Entra ID for non-localhost URLs)
Once DNS points `mailai.worxpertise.com` → `10.130.9.246`:
```bash
sudo certbot --nginx -d mailai.worxpertise.com
```
And add `https://mailai.worxpertise.com/auth/callback` under **Web Redirect URIs** in Microsoft Entra ID.

*(For internal-only testing on `10.130.9.246` right now without DNS/HTTPS, you can temporarily use an SSH tunnel from your Windows laptop: `ssh -L 8080:127.0.0.1:8080 administrator@10.130.9.246`, then open `http://localhost:8080`!)*
