#!/bin/bash
# Worxpertise AI Mail Assistant Auto-Deploy Watcher (matches ~/apps/auto-deploy.sh pattern)
set -e
cd /home/administrator/apps/mail-assistant

git fetch origin main -q
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

if [ "$LOCAL" != "$REMOTE" ]; then
    echo "=============================================="
    echo "[$(date)] Updating Worxpertise AI Mail Assistant..."
    git pull origin main
    cd backend && ./.venv/bin/pip install -q -e ".[postgres]" && cd ..
    cd frontend && npm ci --silent && npm run build && cd ..
    pm2 restart mail-assistant-backend
    echo "[$(date)] AI Mail Assistant updated and restarted!"
    echo "=============================================="
fi
