#!/usr/bin/env bash
set -euo pipefail
umask 027

release_id="${1:?Release ID is required}"
[[ "$release_id" =~ ^[a-f0-9]{40}-[0-9]+-[0-9]+$ ]] || { echo 'Invalid release ID' >&2; exit 1; }
base=/srv/xr_learning
release="$base/releases/$release_id"
archive="$base/incoming/$release_id.tar.gz"
shared="$base/shared"
test -s "$shared/.env"
test -s "$archive"
mkdir -p "$base/releases" "$shared/media" "$shared/backups"
exec 9>"$base/.deploy.lock"
flock -w 60 9
test ! -e "$release" || { echo 'Release already exists; rerun with a new run attempt.' >&2; exit 1; }
mkdir "$release"
tar --extract --gzip --file "$archive" --directory "$release" --no-same-owner
ln -s "$shared/.env" "$release/.env"
python3 -m venv "$release/.venv"
python="$release/.venv/bin/python"
"$python" -m pip install --disable-pip-version-check -r "$release/requirements.production.txt"
cd "$release"
"$python" manage.py check --deploy --fail-level ERROR
# SQLite online backup is consistent even if the previous app is serving users.
if test -f "$shared/db.sqlite3"; then
    "$python" - "$shared/db.sqlite3" "$shared/backups/$release_id.sqlite3" <<'PY'
import sqlite3
import sys
with sqlite3.connect(sys.argv[1]) as source, sqlite3.connect(sys.argv[2]) as destination:
    source.backup(destination)
PY
fi
"$python" manage.py migrate --noinput
"$python" manage.py collectstatic --noinput
previous="$(readlink -f "$base/current" || true)"
rollback() {
    code=$?
    if test -n "$previous" && test -d "$previous"; then
        ln -s "$previous" "$base/current.rollback"
        mv -Tf "$base/current.rollback" "$base/current"
        sudo -n /usr/bin/systemctl restart xr-learning.service || true
        echo 'Restored previous code release. Database migrations were NOT reversed.' >&2
    else
        echo 'First release failed; inspect journalctl -u xr-learning.service.' >&2
    fi
    exit "$code"
}
ln -s "$release" "$base/current.next"
mv -Tf "$base/current.next" "$base/current"
trap rollback ERR
sudo -n /usr/bin/systemctl restart xr-learning.service
healthy=false
for attempt in {1..20}; do
    if curl --fail --silent --show-error --max-time 3 \
        -H 'Host: immersive.ptcsibugay.online' -H 'X-Forwarded-Proto: https' \
        http://127.0.0.1:8011/health/; then
        healthy=true
        break
    fi
    sleep 2
done
test "$healthy" = true
trap - ERR
echo "Deployed $release_id"
# Releases and database backups are retained for review and manual recovery.
