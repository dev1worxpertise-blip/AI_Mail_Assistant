module.exports = {
  apps: [
    {
      name: 'mail-assistant-backend',
      cwd: '/home/administrator/apps/mail-assistant/backend',
      script: '/home/administrator/apps/mail-assistant/backend/.venv/bin/uvicorn',
      args: 'app.main:app --host 127.0.0.1 --port 8080 --workers 2',
      interpreter: 'none',
      autorestart: true,
      max_restarts: 10,
      restart_delay: 3000,
      env: {
        PYTHONUNBUFFERED: '1',
      },
    },
  ],
};
