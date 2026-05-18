#!/bin/bash
# ============================================================
# EC2 Bootstrap Script for Release Notes Generator (Streamlit)
# Run once on a fresh Ubuntu 22.04 EC2 instance:
#   chmod +x deploy.sh && sudo ./deploy.sh
# ============================================================
set -euo pipefail

APP_DIR="/opt/release-notes"
APP_USER="ubuntu"
REPO_URL="https://github.com/YOUR-USERNAME/release-notes-generator-python.git"
OPENAI_API_KEY="${OPENAI_API_KEY:-}"   # pass as env var or edit below
PORT=8501

echo "==> Updating system packages"
apt-get update -y && apt-get upgrade -y

echo "==> Installing Python 3, pip, nginx, git"
apt-get install -y python3 python3-pip python3-venv nginx git

echo "==> Cloning repo to $APP_DIR"
if [ -d "$APP_DIR" ]; then
  if git -C "$APP_DIR" rev-parse --is-inside-work-tree &>/dev/null; then
    git -C "$APP_DIR" pull
  else
    echo "WARNING: $APP_DIR exists but is not a git repo — skipping pull"
  fi
else
  git clone "$REPO_URL" "$APP_DIR"
fi

cd "$APP_DIR"

echo "==> Creating Python virtual environment"
python3 -m venv venv
source venv/bin/activate

echo "==> Installing Python dependencies"
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Writing .env file"
cat > "$APP_DIR/.env" << ENVEOF
OPENAI_API_KEY="${OPENAI_API_KEY}"
ENVEOF
chmod 600 "$APP_DIR/.env"

echo "==> Creating systemd service"
cat > /etc/systemd/system/release-notes.service << SVCEOF
[Unit]
Description=Release Notes Generator (Streamlit)
After=network.target

[Service]
User=${APP_USER}
WorkingDirectory=${APP_DIR}
ExecStart=${APP_DIR}/venv/bin/streamlit run app.py --server.port ${PORT} --server.address 127.0.0.1 --server.headless true
Restart=always
RestartSec=5
EnvironmentFile=${APP_DIR}/.env

[Install]
WantedBy=multi-user.target
SVCEOF

systemctl daemon-reload
systemctl enable release-notes
systemctl restart release-notes

echo "==> Configuring nginx reverse proxy"
cat > /etc/nginx/sites-available/release-notes << NGINXEOF
server {
    listen 80;
    server_name _;          # Replace _ with your domain or EC2 public IP

    location / {
        proxy_pass         http://127.0.0.1:${PORT};
        proxy_http_version 1.1;

        # Required for Streamlit WebSocket
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_read_timeout 86400;
    }
}
NGINXEOF

ln -sf /etc/nginx/sites-available/release-notes /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx

echo ""
echo "✅ Deployment complete!"
echo "   App running at: http://$(curl -s ifconfig.me)"
echo "   Streamlit port: $PORT (internal, proxied via nginx on :80)"
echo ""
echo "   Useful commands:"
echo "   sudo systemctl status release-notes   # check app status"
echo "   sudo journalctl -u release-notes -f   # live logs"
echo "   sudo systemctl restart release-notes  # restart app"
