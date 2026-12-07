# Deploy XR Learning to Ubuntu

These instructions target Ubuntu 24.04 and Python 3.12. The default domain is `immersive.ptcsibugay.online`, application directory `/srv/xr_learning`, account `xrdeploy`, service `xr-learning.service`, and Gunicorn address `127.0.0.1:8011`.

**Current server:** Apache handles public HTTP/HTTPS. Nginx also runs on this machine for other applications. Use the Apache path here. A successful `nginx -t` does not mean public traffic reaches Nginx.

## 1. Inspect a new server before installing anything

In the Ubuntu SSH terminal:

```bash
cat /etc/os-release
python3 --version
sudo ss -ltnp '( sport = :80 or sport = :443 or sport = :8011 )'
sudo systemctl is-active apache2 nginx
```

An inactive or missing service may return a nonzero exit code; that is information, not a setup failure. Read the process names in `ss` to identify which server actually owns ports 80/443, on both IPv4 and IPv6. Do not stop another site's web server or install a competing listener. If Apache and Nginx split the public listeners, or a tunnel/CDN terminates TLS, map that routing before using these templates.

Check existing installation state:

```bash
sudo ls -ld /srv/xr_learning
id xrdeploy
sudo systemctl status xr-learning.service --no-pager
```

Missing files/accounts are expected on a fresh machine. If any XR Learning components already exist, use **Partial setup recovery** below. Do not rerun bootstrap or overwrite `.env`/SSH keys blindly.

For a different domain, first update both Apache templates, the Nginx template, `production.env.example`, the health-check Host header in `remote-deploy.sh`, and the public URLs in `.github/workflows/deploy.yml`. Commit those changes before preparing the bundle. The paths/account/port are shared configuration across these files; changing them requires updating the service and scripts together. This procedure provisions one XR Learning instance per server.

## 2. Prepare DNS and SSH

Point the domain's A record to this server's reachable public IPv4 address. If an AAAA record exists, its IPv6 address must reach the same application and challenge route. Compare it with `ip -6 address show scope global`. Remove an AAAA record only when IPv6 is intentionally unsupported, not merely because certificate validation reports an IPv6 address.

Allow HTTP/HTTPS TCP 80/443 and SSH through the server firewall/router as needed. DNS, HTTPS, and the SSH hostname must work from GitHub-hosted runners outside your local network. Do not expose Gunicorn port 8011. For migrations to another server, plan the DNS cutover and move application data deliberately; these instructions do not migrate an existing database or uploads.

Generate a dedicated automation key in **local Windows PowerShell** (once per destination):

```powershell
ssh-keygen -t ed25519 -C "xr-learning-github-actions" -f "$env:USERPROFILE/.ssh/xr_learning_actions"
```

Use an empty passphrase for this automation key. Do not overwrite an existing key. The private key goes into GitHub's `DEPLOY_SSH_KEY`; its matching `.pub` goes to the server. Keep personal login keys separate.

For the original server, the matching private/public pair was generated in `.tmp/xr_learning_actions` and `.tmp/xr_learning_actions.pub`. Continue using that pair for this server. Generating another key does not update an already installed public key.

## 3. Prepare and upload one committed bundle

From the project folder in **local Windows PowerShell**, after committing your changes:

```powershell
.\.venv\Scripts\python.exe deploy/prepare_bundle.py --public-key "$env:USERPROFILE/.ssh/xr_learning_actions.pub" --output .tmp/xr-learning-deploy
```

For the original `.tmp` key, use `--public-key .tmp/xr_learning_actions.pub` instead. The output folder must be new or empty. If it already contains an earlier bundle, choose another output name. The command packages the exact committed source, setup templates, a matching release ID, and only the public key. It writes the release ID as LF bytes, avoiding Windows CRLF errors. It refuses a dirty working tree and does not include untracked `.env`, database, virtual environment, or private keys.

Upload to an **unused staging folder** on the destination. For the current server, the original staging folder is `~/xr-learning-deploy`. For a fresh deployment, this PowerShell command creates the same name from the prepared local folder; replace the admin login/hostname for another server:

```powershell
scp -r .tmp/xr-learning-deploy rpalvarez@ptcsibugay.online:~/
```

Avoid copying a folder onto an existing folder of the same name: SCP may nest directories. If staging already exists, use a new local folder name and its corresponding remote path. Do not upload the private key.

## 4. Fresh installation only

In **Ubuntu**, run the prepared script:

```bash
sudo bash ~/xr-learning-deploy/bootstrap.sh
```

The script detects the public web server before installing packages. It uses Apache if Apache owns public ports, Nginx if Nginx owns them, or Nginx on an otherwise unused server. Unknown or mixed public listeners cause it to stop for inspection. It refuses an existing XR Learning installation, account, occupied app port, or invalid bundle before provisioning.

It creates the account/storage, installs the matching public key, grants only the service-restart sudo command, generates a Django secret on the server, installs the systemd unit, deploys the initial release, and creates the selected web server's HTTP site. It preserves other sites. It does not request a certificate automatically or accept certificate-provider terms for you.

If setup fails partway, inspect the failure and continue only the missing steps below. Bootstrap intentionally does not delete partial state or undo administrator changes. Do not delete the application directory to force a retry.

## 5A. Apache: certificate, HTTPS, and renewal

This is the path for the current `ptcsibugay.online` server. **Do not use `certbot --nginx` when Apache handles the requests.**

If bootstrap already enabled the Apache HTTP site, skip directly to the challenge probe. Otherwise, run these commands individually in Ubuntu:

```bash
sudo mkdir -p /var/www/xr-learning-acme/.well-known/acme-challenge
sudo install -m 0644 ~/xr-learning-deploy/apache/immersive-http.conf /etc/apache2/sites-available/xr-learning-http.conf
sudo a2enmod rewrite
sudo a2ensite xr-learning-http.conf
sudo apache2ctl configtest
sudo systemctl reload apache2
```

Reload only if the configuration test succeeds. The HTTP virtual host serves `/.well-known/acme-challenge/` directly as files and redirects other requests to HTTPS. This keeps certificate validation out of Django and avoids the old fallback-site redirect/400 error.

Create a harmless probe:

```bash
echo xr-learning-acme-ok | sudo tee /var/www/xr-learning-acme/.well-known/acme-challenge/probe
```

From a computer outside the server, open `http://immersive.ptcsibugay.online/.well-known/acme-challenge/probe`. It must return `xr-learning-acme-ok` directly, without redirecting to HTTPS. Test IPv4 and IPv6 separately when both DNS records exist. A server calling its own public IPv4 may fail due to router hairpin routing; an external check is the relevant result.

Request the certificate in Ubuntu:

```bash
sudo certbot certonly --webroot -w /var/www/xr-learning-acme -d immersive.ptcsibugay.online
```

After issuance succeeds, activate HTTPS (certificate files must exist first):

```bash
sudo a2enmod ssl proxy proxy_http headers
sudo install -m 0644 ~/xr-learning-deploy/apache/immersive-https.conf /etc/apache2/sites-available/xr-learning-https.conf
sudo a2ensite xr-learning-https.conf
sudo apache2ctl configtest
sudo systemctl reload apache2
```

Install a renewal deploy hook so Apache loads renewed certificates:

```bash
sudo install -d -m 0755 /etc/letsencrypt/renewal-hooks/deploy
printf '%s\n' '#!/bin/sh' '/usr/sbin/apache2ctl configtest && /usr/bin/systemctl reload apache2' | sudo tee /etc/letsencrypt/renewal-hooks/deploy/xr-learning-apache >/dev/null
sudo chmod 0755 /etc/letsencrypt/renewal-hooks/deploy/xr-learning-apache
sudo /etc/letsencrypt/renewal-hooks/deploy/xr-learning-apache
sudo certbot renew --cert-name immersive.ptcsibugay.online --dry-run
```

Verify the existing Certbot scheduler is enabled (`systemctl list-timers --all` and/or `/etc/cron.d/certbot`). Snap installations may use a snap-specific timer. Use the existing Certbot installation rather than mixing apt and snap. The dry run checks renewal; the explicit hook command checks the reload separately.

If the earlier incorrect XR Learning Nginx site is still enabled, unlink **only that site's symlink** and validate/reload Nginx. Do not stop Nginx or modify its other sites:

```bash
sudo test ! -L /etc/nginx/sites-enabled/xr-learning || sudo unlink /etc/nginx/sites-enabled/xr-learning
sudo nginx -t
sudo systemctl reload nginx
```

## 5B. Nginx: only when Nginx owns public HTTP/HTTPS

Skip this section on the current server. Bootstrap installs the HTTP proxy site on a fresh Nginx destination. Then request/install TLS through the matching plugin:

```bash
sudo nginx -t
sudo certbot --nginx -d immersive.ptcsibugay.online --redirect
sudo certbot renew --cert-name immersive.ptcsibugay.online --dry-run
```

The plugin configures Nginx's certificate installation/renewal reload. Do not use Apache's webroot templates on an Nginx destination. If certificate issuance fails, inspect which process serves the domain on each IP family before retrying.

## 6. Verify before enabling automatic deployment

```bash
sudo systemctl status xr-learning.service --no-pager
curl --fail https://immersive.ptcsibugay.online/health/
curl --fail --head https://immersive.ptcsibugay.online/static/css/site.css
```

Expect the health response `{"status":"ok"}` and HTTP 200 for the stylesheet. Certificate issuance alone does not mean the HTTPS app site is enabled. Open the landing page and test registration/login and role selection. Google login needs production credentials and this registered callback: `https://immersive.ptcsibugay.online/accounts/google/login/callback/`.

The pilot environment prints emails to the service console and disables verification. Before public registration, configure SMTP and `ACCOUNT_EMAIL_VERIFICATION=mandatory` in `/srv/xr_learning/shared/.env`, then restart the app. Use shared rate-limit caching before depending on rate limits across multiple workers. Keep real secrets out of Git. HSTS preload guidance is expected: the app starts with one-hour HSTS and is not submitted for preload.

## 7. Configure GitHub Actions for this destination

Before enabling deployment, test the dedicated key from local PowerShell: `ssh -i .tmp/xr_learning_actions -o IdentitiesOnly=yes -o BatchMode=yes xrdeploy@ptcsibugay.online "echo SSH_OK"` (adjust the key path for a new server). The original server has `UsePAM no`, which rejects a newly created locked account before checking its key. If SSH logs report `User xrdeploy not allowed because account is locked`, run `sudo bash ~/xr-learning-deploy/configure-deploy-ssh.sh` as the server administrator. Fresh bootstrap runs this automatically. It validates and reloads a user-specific public-key-only SSH policy, then replaces a locked/missing password with an unretained random hash. It does not enable password login or change personal admin authentication.

Under repository **Settings > Secrets and variables > Actions**, add or update:

| Secret | Contents |
| --- | --- |
| `DEPLOY_HOST` | Reachable SSH hostname, e.g. `ptcsibugay.online` |
| `DEPLOY_PORT` | SSH port, e.g. `22` |
| `DEPLOY_USER` | `xrdeploy` |
| `DEPLOY_SSH_KEY` | Entire matching private key, including BEGIN/END lines; not its path |
| `DEPLOY_KNOWN_HOSTS` | Verified OpenSSH host entry for this hostname and port; not its path |

Verify the server's host fingerprint through a trusted connection (`sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`). Compare a candidate entry from `ssh-keyscan -t ed25519 HOST` before storing it; for a different port, use `ssh-keyscan -p PORT -t ed25519 HOST`. Never disable host checking or reuse the previous server's host entry without verification.

To copy the current server's original key to GitHub from **local PowerShell**:

```powershell
Get-Content -Raw .tmp/xr_learning_actions | Set-Clipboard
```

Paste into the secret field, never chat. Repeat for `.tmp/xr_learning_known_hosts`, or use the verified host entry for the new server. Clear the clipboard with `Set-Clipboard -Value ""` afterward. Keep the private key in secure local storage.

Once external HTTPS and SSH are ready, set **repository variable** `DEPLOY_ENABLED=true`. This is a variable, not a secret. Push to `main` or run **Actions > Test and deploy XR Learning > Run workflow** on `main`. The `production` environment can restrict branches; required manual reviewers would make deployments wait for approval.

Each push runs dependency checks, migration drift detection, Django tests, static collection, and deployment-script checks before uploading the exact commit. PRs only run checks. The server does not need a GitHub clone token. This workflow targets one destination; disable deployment before changing secrets during a migration.

## Partial setup recovery

Use only the missing steps after inspecting files/account/service status. Keep the existing account, public key, Django secret, and data. Do not rerun `useradd`, replace an installed `.env`, or rerun a release ID whose directory already exists.

If only the account/storage exist, finish the key and sudo rule:

```bash
sudo install -d -o xrdeploy -g www-data -m 0700 /home/xrdeploy/.ssh
```

If `authorized_keys` is absent, install the prepared public key:

```bash
{ printf 'restrict '; cat ~/xr-learning-deploy/xr_learning_actions.pub; } | sudo tee /home/xrdeploy/.ssh/authorized_keys >/dev/null
sudo chown xrdeploy:www-data /home/xrdeploy/.ssh/authorized_keys
sudo chmod 0600 /home/xrdeploy/.ssh/authorized_keys
```

If it already exists, verify whether the required key is present rather than overwriting it. `authorized_keys` is a file to populate, not a command to execute.

```bash
echo 'xrdeploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart xr-learning.service' | sudo tee /etc/sudoers.d/xr-learning >/dev/null
sudo chmod 0440 /etc/sudoers.d/xr-learning
sudo visudo -cf /etc/sudoers.d/xr-learning
```

Create `.env` only if absent, then replace only the placeholder secret. Existing real secrets are retained:

```bash
sudo test -e /srv/xr_learning/shared/.env || sudo install -o xrdeploy -g www-data -m 0600 ~/xr-learning-deploy/production.env.example /srv/xr_learning/shared/.env
sudo python3 -c 'from pathlib import Path; import secrets; p=Path("/srv/xr_learning/shared/.env"); p.write_text(p.read_text().replace("REPLACE_WITH_A_LONG_RANDOM_SECRET", secrets.token_urlsafe(64)))'
```

Install the service and deploy the initial committed bundle:

```bash
sudo apt-get update
sudo apt-get install -y python3.12-venv curl
sudo install -m 0644 ~/xr-learning-deploy/systemd/xr-learning.service /etc/systemd/system/xr-learning.service
sudo systemctl daemon-reload
sudo systemctl enable xr-learning.service
RELEASE_ID=$(tr -d '\r\n' < ~/xr-learning-deploy/release-id)
sudo install -o xrdeploy -g www-data -m 0640 ~/xr-learning-deploy/release.tar.gz "/srv/xr_learning/incoming/${RELEASE_ID}.tar.gz"
sudo -u xrdeploy bash -s -- "$RELEASE_ID" < ~/xr-learning-deploy/remote-deploy.sh
```

If a failed attempt already created that release directory, preserve it for diagnosis and use a new numeric attempt suffix, such as `-0-2`, for both the uploaded archive filename and script argument. Do not delete the current release or database. Once the app's loopback health check succeeds, continue with the correct web server section above.

## Operations and troubleshooting

| Symptom | Check / resolution |
| --- | --- |
| `Invalid release ID` | Use the bundle helper and `tr -d '\r\n'`; Windows text output previously added a hidden carriage return. |
| ACME challenge redirects or returns 400 | Check the actual listener process and domain virtual host on IPv4/IPv6. On this server, Apache handled requests while Certbot edited Nginx. |
| Certbot succeeds but the site is wrong | Install/enable the domain's HTTPS virtual host and reload the correct web server after configtest. |
| Public health fails but Gunicorn works | Inspect TLS, DNS, proxy routing, Host header, and `X-Forwarded-Proto`; do not disable Django HTTPS security. |
| First loopback connection refused, followed by `status: ok` | Normal startup retry; the final result is what matters. |
| SSH authentication fails | GitHub's private key must match `xrdeploy`'s public key. Check ownership, 0700 `.ssh`, 0600 `authorized_keys`, and host trust. |
| Automatic deployment is skipped | Set repository variable `DEPLOY_ENABLED=true` after readiness checks and run on `main`. |

Use `sudo journalctl -u xr-learning.service -n 100 --no-pager` for app logs. Create a staff account with `sudo -u xrdeploy /srv/xr_learning/current/.venv/bin/python /srv/xr_learning/current/manage.py createsuperuser`.

Database/media/secrets live in `shared/`, outside releases. Before migrations, deployment makes a consistent SQLite backup. After migrations/static collection, it switches the `current` symlink, restarts Gunicorn, and checks loopback health. It restores the previous code if startup fails, but **never reverses database migrations**. Use backward-compatible migrations; plan downtime/restoration for destructive changes. First deployment has no prior release. A failed external HTTPS check reports failure but does not automatically revert an otherwise healthy app release.

Monitor disk usage and define retention for releases, backups, and incoming archives. SQLite is for a small initial deployment; plan PostgreSQL when concurrent usage grows. Media stays blocked until upload validation/access controls are implemented.

Root-owned Apache/Nginx/systemd files are not replaced on normal code pushes. Apply infrastructure-template changes separately as administrator, validate, and reload. Server migrations require database/media transfer and fresh secrets/host verification; a code bundle alone does not transfer users or lessons.
