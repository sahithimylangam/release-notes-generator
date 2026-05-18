#!/bin/bash
# ============================================================
# EC2 Bootstrap Script for Release Notes Generator
# Installs: Streamlit app + Ollama (local LLM) + nginx
#
# Recommended EC2 instance:
#   CPU only : t3.large  (2 vCPU, 8GB RAM)  — llama3.2 3B model
#   GPU      : g4dn.xlarge (NVIDIA T4)       — faster inference
#
# Run once on a fresh Ubuntu 22.04 instance:
#   chmod +x deploy.sh && sudo -E bash deploy.sh
# ============================================================
set -euo pipefail

APP_DIR="/opt/release-notes"
APP_USER="ubuntu"
REPO_URL="https://github.com/sahithimylangam/release-notes-generator.git"
OPENAI_API_KEY="${OPENAI_API_KEY:-}"   # optional — leave empty to use Ollama only
OLLAMA_MODEL="${OLLAMA_MODEL:-llama3.2}"
PORT=8501

echo "==> Updating system packages"
apt-get update -y && apt-get upgrade -y

echo "==> Installing Python 3, pip, nginx, git, curl"
apt-get install -y python3 python3-pip python3-venv nginx git curl

# ── Install Ollama ─────────────────────────────────────────────────────────────
echo "==> Installing Ollama"
curl -fsSL https://ollama.com/install.sh | sh

echo "==> Creating ollama systemd service"
cat > /etc/systemd/system/ollama.service << 'OLLAMASVC'
[Unit]
Description=Ollama Local LLM Server
After=network.target

[Service]
User=ubuntu
ExecStart=/usr/local/bin/ollama serve
Restart=always
RestartSec=5
Environment=OLLAMA_HOST=127.0.0.1:11434

[Install]
WantedBy=multi-user.target
OLLAMASVC

systemctl daemon-reload
systemctl enable ollama
systemctl start ollama

echo "==> Waiting for Ollama to start..."
sleep 5

echo "==> Pulling Ollama model: $OLLAMA_MODEL (this may take a few minutes)"
sudo -u ubuntu ollama pull "$OLLAMA_MODEL" || echo "WARNING: Model pull failed — run 'ollama pull $OLLAMA_MODEL' manually"

# ── Clone / update app ─────────────────────────────────────────────────────────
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
OLLAMA_MODEL=${OLLAMA_MODEL}
ENVEOF
chmod 600 "$APP_DIR/.env"

# ── Streamlit systemd service ──────────────────────────────────────────────────
echo "==> Creating Streamlit systemd service"
cat > /etc/systemd/system/release-notes.service << SVCEOF
[Unit]
Description=Release Notes Generator (Streamlit)
After=network.target ollama.service
Requires=ollama.service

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

# ── nginx reverse proxy ────────────────────────────────────────────────────────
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

PUBLIC_IP=$(curl -s ifconfig.me)
echo ""
echo "✅ Deployment complete!"
echo ""
echo "   App URL   : http://$PUBLIC_IP"
echo "   Ollama    : running locally on 127.0.0.1:11434"
echo "   Model     : $OLLAMA_MODEL"
echo ""
echo "   In the app sidebar:"
echo "   • Select '🦙 Ollama (local)' to use the free local model"
echo "   • Select '🤖 OpenAI' and enter your API key to use GPT-4o"
echo ""
echo "   Useful commands:"
echo "   sudo systemctl status release-notes     # Streamlit status"
echo "   sudo systemctl status ollama            # Ollama status"
echo "   sudo journalctl -u release-notes -f     # Streamlit logs"
echo "   sudo journalctl -u ollama -f            # Ollama logs"
echo "   ollama list                             # Installed models"
echo "   ollama pull mistral                     # Pull another model"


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
