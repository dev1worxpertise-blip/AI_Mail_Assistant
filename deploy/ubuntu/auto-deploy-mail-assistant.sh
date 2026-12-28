#!/bin/bash
# Worxpertise AI Mail Assistant Auto-Deploy Watcher (matches ~/apps/auto-deploy.sh pattern)
set -euo pipefail

export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export PM2_HOME="/home/administrator/.pm2"

APP_DIR="/home/administrator/apps/mail-assistant"
LOCK_FILE="/tmp/mail-assistant-autodeploy.lock"

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    exit 0
fi

cd "$APP_DIR"

git fetch origin main -q
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)

if [ "$LOCAL" != "$REMOTE" ]; then
    echo "=============================================="
    echo "[$(date)] New commit detected ($LOCAL -> $REMOTE). Updating..."

    CHANGED=$(git diff --name-only "$LOCAL" "$REMOTE")
    git pull --ff-only origin main

    if echo "$CHANGED" | grep -q "^backend/pyproject.toml"; then
        echo "[$(date)] Updating Python backend dependencies..."
        "$APP_DIR/backend/.venv/bin/pip" install -q -e "$APP_DIR/backend[postgres]"
    fi

    if echo "$CHANGED" | grep -q "^frontend/"; then
        echo "[$(date)] Rebuilding React frontend bundle..."
        cd "$APP_DIR/frontend"
        npm ci --silent
        npm run build
        cd "$APP_DIR"
    fi

    /usr/bin/pm2 restart mail-assistant-backend
    echo "[$(date)] Worxpertise AI Mail Assistant updated and restarted!"
    echo "=============================================="
fi
