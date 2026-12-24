#!/usr/bin/env bash
# deploy/install.sh — provision Student Records on a fresh Kali Linux host.
#
# Usage:
#   sudo bash deploy/install.sh
#
# After it finishes:
#   1. Edit /opt/student_records/.env with real SECRET_KEY / DB password /
#      ADMIN_REGISTRATION_KEY.
#   2. Run: sudo systemctl restart student-records
#   3. Visit https://<your-domain>/ and log in.

set -euo pipefail

APP_DIR=/opt/student_records
LOG_DIR=/var/log/student-records
SOCK_DIR=/run/student-records
WEB_USER=www-data

# ── 1. System packages ────────────────────────────────────────
echo ">>> Installing system packages…"
apt-get update
apt-get install -y python3 python3-pip python3-venv \
                   postgresql postgresql-contrib nginx certbot \
                   python3-certbot-nginx

# ── 2. Copy project into /opt ─────────────────────────────────
echo ">>> Copying project into $APP_DIR…"
mkdir -p "$APP_DIR"
cp -r app migrations sql tests requirements.txt wsgi.py run.py .env.example "$APP_DIR"/
chown -R "$WEB_USER:$WEB_USER" "$APP_DIR"

# ── 3. Virtualenv + deps ──────────────────────────────────────
echo ">>> Creating virtualenv…"
sudo -u "$WEB_USER" bash -c "
  cd $APP_DIR
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
"

# ── 4. .env (copy template; admin must edit) ──────────────────
if [ ! -f "$APP_DIR/.env" ]; then
  cp "$APP_DIR/.env.example" "$APP_DIR/.env"
  chown "$WEB_USER:$WEB_USER" "$APP_DIR/.env"
  chmod 640 "$APP_DIR/.env"
  echo ">>> .env created from .env.example — EDIT IT BEFORE STARTING THE SERVICE."
fi

# ── 5. Logs + runtime directory ───────────────────────────────
mkdir -p "$LOG_DIR"
chown "$WEB_USER:$WEB_USER" "$LOG_DIR"

# ── 6. systemd unit ───────────────────────────────────────────
echo ">>> Installing systemd unit…"
cp deploy/student-records.service /etc/systemd/system/student-records.service
systemctl daemon-reload

# ── 7. Nginx site ─────────────────────────────────────────────
echo ">>> Installing Nginx site (edit server_name and TLS paths)…"
cp deploy/nginx.conf /etc/nginx/sites-available/student-records
ln -sf /etc/nginx/sites-available/student-records /etc/nginx/sites-enabled/student-records
nginx -t || echo ">>> nginx -t failed — fix deploy/nginx.conf before reloading Nginx."

echo
echo "═══════════════════════════════════════════════════════════════"
echo "Install complete. Next steps:"
echo
echo "  1. Edit $APP_DIR/.env — set SECRET_KEY, DATABASE_URL, ADMIN_REGISTRATION_KEY."
echo "  2. Create the PostgreSQL user + database (see README)."
echo "  3. Run migrations:"
echo "       sudo -u $WEB_USER bash -c 'cd $APP_DIR && source .venv/bin/activate && FLASK_APP=run.py FLASK_ENV=production flask db upgrade'"
echo "  4. Create the first administrator:"
echo "       sudo -u $WEB_USER bash -c 'cd $APP_DIR && source .venv/bin/activate && FLASK_APP=run.py FLASK_ENV=production flask create-admin'"
echo "  5. Edit /etc/nginx/sites-available/student-records — set server_name and TLS cert paths."
echo "  6. sudo systemctl enable --now student-records"
echo "  7. sudo certbot --nginx -d <your-domain>"
echo "  8. sudo systemctl reload nginx"
echo "═══════════════════════════════════════════════════════════════"
