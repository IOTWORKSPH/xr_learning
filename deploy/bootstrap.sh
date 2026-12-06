#!/usr/bin/env bash
# Run once as root from the uploaded xr-learning-deploy directory.
set -euo pipefail
test "$(id -u)" -eq 0 || { echo 'Run with sudo bash bootstrap.sh' >&2; exit 1; }
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
base=/srv/xr_learning
test -s "$source_dir/xr_learning_actions.pub" || { echo 'Missing deployment public key.' >&2; exit 1; }
test -s "$source_dir/release-id" || { echo 'Missing initial release ID.' >&2; exit 1; }
release_id="$(tr -d '\r\n' < "$source_dir/release-id")"
[[ "$release_id" =~ ^[a-f0-9]{40}-[0-9]+-[0-9]+$ ]]
test -s "$source_dir/release.tar.gz"
if test -e /etc/nginx/sites-available/xr-learning || test -e /etc/systemd/system/xr-learning.service || test -e "$base"; then
    echo 'An XR Learning installation already exists. Inspect it before applying setup again.' >&2
    exit 1
fi
if ss -ltnH 'sport = :8011' | grep -q .; then
    echo 'Port 8011 is already in use. Choose a different port in both templates.' >&2
    exit 1
fi
apt-get update
apt-get install -y python3.12-venv nginx curl
if ! command -v certbot >/dev/null; then
    apt-get install -y certbot python3-certbot-nginx
fi
if id xrdeploy >/dev/null 2>&1; then
    echo 'xrdeploy already exists; inspect the account before proceeding.' >&2
    exit 1
fi
useradd --create-home --shell /bin/bash --gid www-data xrdeploy
install -d -o xrdeploy -g www-data -m 0750 "$base" "$base/releases" "$base/incoming" "$base/shared" "$base/shared/media" "$base/shared/backups"
install -d -o xrdeploy -g www-data -m 0700 /home/xrdeploy/.ssh
{ printf 'restrict '; cat "$source_dir/xr_learning_actions.pub"; } > /home/xrdeploy/.ssh/authorized_keys
chown xrdeploy:www-data /home/xrdeploy/.ssh/authorized_keys
chmod 0600 /home/xrdeploy/.ssh/authorized_keys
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
# Initial release before exposing a new Nginx virtual host.
cd "$base"
sudo -u xrdeploy bash -s -- "$release_id" < "$source_dir/remote-deploy.sh"
install -m 0644 "$source_dir/nginx/immersive.conf" /etc/nginx/sites-available/xr-learning
ln -s /etc/nginx/sites-available/xr-learning /etc/nginx/sites-enabled/xr-learning
nginx -t
systemctl reload nginx
echo 'XR Learning is installed. Complete HTTPS with:'
echo 'sudo certbot --nginx -d immersive.ptcsibugay.online --redirect'
echo 'Then configure GitHub Actions secrets and DEPLOY_ENABLED=true as documented.'
