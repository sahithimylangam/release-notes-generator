#!/bin/bash
# ============================================================
# Update script — pull latest code and restart the service
# Run on EC2: sudo ./update.sh
# ============================================================
set -euo pipefail

APP_DIR="/opt/release-notes"

echo "==> Pulling latest code"
cd "$APP_DIR" && git pull

echo "==> Installing any new dependencies"
source venv/bin/activate
pip install -r requirements.txt

echo "==> Restarting service"
systemctl restart release-notes

echo "✅ Update complete — $(systemctl is-active release-notes)"
