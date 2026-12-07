#!/usr/bin/env bash
# Run once as root from the uploaded xr-learning-deploy directory.
set -euo pipefail
test "$(id -u)" -eq 0 || { echo 'Run with sudo bash bootstrap.sh' >&2; exit 1; }
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
base=/srv/xr_learning
# Detect the server that actually owns public ports, not merely installed packages.
source "$source_dir/web-server.sh"
listeners="$(ss -ltnpH '( sport = :80 or sport = :443 )')"
web_server="$(select_web_server "$listeners")"
echo "Public web server: $web_server"
test -s "$source_dir/xr_learning_actions.pub" || { echo 'Missing deployment public key.' >&2; exit 1; }
test -s "$source_dir/release-id" || { echo 'Missing initial release ID.' >&2; exit 1; }
release_id="$(tr -d '\r\n' < "$source_dir/release-id")"
[[ "$release_id" =~ ^[a-f0-9]{40}-[0-9]+-[0-9]+$ ]]
test -s "$source_dir/release.tar.gz"
if test -e /etc/nginx/sites-available/xr-learning || test -e /etc/apache2/sites-available/xr-learning-http.conf || test -e /etc/systemd/system/xr-learning.service || test -e "$base"; then
    echo 'An XR Learning installation already exists. Inspect it before applying setup again.' >&2
    exit 1
fi
if id xrdeploy >/dev/null 2>&1; then
    echo 'xrdeploy already exists; inspect the account and follow the partial-setup instructions.' >&2
    exit 1
fi
if ss -ltnH 'sport = :8011' | grep -q .; then
    echo 'Port 8011 is already in use. Choose a different port in both templates.' >&2
    exit 1
fi
apt-get update
apt-get install -y python3.12-venv curl
if test "$web_server" = nginx; then
    apt-get install -y nginx python3-certbot-nginx
else
    apt-get install -y apache2
fi
if ! command -v certbot >/dev/null; then
    apt-get install -y certbot
fi
useradd --create-home --shell /bin/bash --gid www-data xrdeploy
install -d -o xrdeploy -g www-data -m 0750 "$base" "$base/releases" "$base/incoming" "$base/shared" "$base/shared/media" "$base/shared/backups"
install -d -o xrdeploy -g www-data -m 0700 /home/xrdeploy/.ssh
{ printf 'restrict '; cat "$source_dir/xr_learning_actions.pub"; } > /home/xrdeploy/.ssh/authorized_keys
chown xrdeploy:www-data /home/xrdeploy/.ssh/authorized_keys
chmod 0600 /home/xrdeploy/.ssh/authorized_keys
bash "$source_dir/configure-deploy-ssh.sh"
printf '%s\n' 'xrdeploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart xr-learning.service' > /etc/sudoers.d/xr-learning
chmod 0440 /etc/sudoers.d/xr-learning
visudo -cf /etc/sudoers.d/xr-learning
install -o xrdeploy -g www-data -m 0600 "$source_dir/production.env.example" "$base/shared/.env"
python3 - "$base/shared/.env" <<'PY'
from pathlib import Path
import secrets
import sys
env = Path(sys.argv[1])
env.write_text(env.read_text().replace('REPLACE_WITH_A_LONG_RANDOM_SECRET', secrets.token_urlsafe(64)))
PY
install -m 0644 "$source_dir/systemd/xr-learning.service" /etc/systemd/system/xr-learning.service
systemctl daemon-reload
systemctl enable xr-learning.service
install -o xrdeploy -g www-data -m 0640 "$source_dir/release.tar.gz" "$base/incoming/$release_id.tar.gz"
# Initial release before exposing a domain-specific virtual host.
cd "$base"
sudo -u xrdeploy bash -s -- "$release_id" < "$source_dir/remote-deploy.sh"
install -d -m 0755 /var/www/xr-learning-acme/.well-known/acme-challenge
if test "$web_server" = apache; then
    install -m 0644 "$source_dir/apache/immersive-http.conf" /etc/apache2/sites-available/xr-learning-http.conf
    a2enmod rewrite
    a2ensite xr-learning-http.conf
    apache2ctl configtest
    systemctl reload apache2
else
    install -m 0644 "$source_dir/nginx/immersive.conf" /etc/nginx/sites-available/xr-learning
    ln -s /etc/nginx/sites-available/xr-learning /etc/nginx/sites-enabled/xr-learning
    nginx -t
    systemctl reload nginx
fi
echo 'XR Learning is installed. Complete HTTPS with:'
if test "$web_server" = apache; then
    echo 'sudo certbot certonly --webroot -w /var/www/xr-learning-acme -d immersive.ptcsibugay.online'
    echo 'Then follow the Apache HTTPS activation and renewal steps in deploy/README.md.'
else
    echo 'sudo certbot --nginx -d immersive.ptcsibugay.online --redirect'
fi
echo 'Then configure GitHub Actions secrets and DEPLOY_ENABLED=true as documented.'
