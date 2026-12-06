# Ubuntu deployment · immersive.ptcsibugay.online

## This server: Apache is the public web server

Inspection of the existing server confirmed that Apache serves public ports 80/443 and hosts other applications. For this server, use the domain-specific Apache templates in `deploy/apache/` instead of the Nginx templates below. Gunicorn, systemd, shared storage, and GitHub Actions are unchanged. Do not stop Apache or replace its other sites.

If the XR Learning Nginx site was enabled, unlink only `/etc/nginx/sites-enabled/xr-learning`, validate Nginx, then reload it. Leave other Nginx configuration intact. Install `apache/immersive-http.conf` as `/etc/apache2/sites-available/xr-learning-http.conf`, create `/var/www/xr-learning-acme/.well-known/acme-challenge`, enable `rewrite`, and enable that site. Run `apache2ctl configtest` before reloading Apache.

Request the certificate using `sudo certbot certonly --webroot -w /var/www/xr-learning-acme -d immersive.ptcsibugay.online`. This serves challenges as files through Apache, avoiding application redirects. After issuance, install `apache/immersive-https.conf` as `/etc/apache2/sites-available/xr-learning-https.conf`, enable modules `ssl proxy proxy_http headers`, enable the HTTPS site, validate Apache, and reload. Verify `/health/` and `/static/css/site.css` over public HTTPS. Add a Certbot deploy hook to reload Apache after renewals, then test renewal with `sudo certbot renew --dry-run`.

The DNS AAAA address was confirmed to belong to the Ubuntu server. The observed challenge failure was caused by configuring Nginx while Apache handled the request; removing the AAAA record is not the first fix for this server.

The original Nginx setup below remains an alternative for servers where Nginx directly handles public HTTP/HTTPS. Do not run `bootstrap.sh` on this partially provisioned server; it intentionally refuses existing installations.

## Deployment flow

Pushes to `main` run Django checks, migration drift detection, tests, static-file collection, and a shell syntax check on GitHub Actions. If repository variable `DEPLOY_ENABLED` is `true`, a successful run uploads the exact commit over SSH to Ubuntu. Pull requests run checks without deploying. You can also run the workflow manually on `main`.

The server uses `/srv/xr_learning/releases/<commit>-<run>-<attempt>` and an atomic `current` symlink. Each release has its own virtual environment. SQLite, uploaded media, backups, and `.env` stay in `/srv/xr_learning/shared/`, outside all releases. Gunicorn listens on loopback port **8011**; Nginx serves static files and proxies the application. Certbot configures TLS on the supplied domain.

Deployment is initially disabled until server provisioning, secrets, DNS, and HTTPS are ready. Never open port 8011 to the internet.

## 1. Verify server access and DNS

From your own computer:

```powershell
ssh rpalvarez@ptcsibugay.online
```

Confirm the Ubuntu version with `cat /etc/os-release`. The commands below target **Ubuntu 24.04 with Python 3.12**. Adapt package installation for other versions instead of replacing the system Python. Check for existing sites/services before making changes. Port 8011 and the `xr-learning` names must be free.

Set the `immersive` DNS **A record** to the public IP that actually routes to this server. Remove stale AAAA records if IPv6 is not configured. With a router, forward TCP 22 to SSH and TCP 80/443 to Nginx. If using a CDN or tunnel, configure its routing and TLS separately; this template assumes Nginx is the public HTTPS endpoint. DNS and SSH must be reachable from GitHub-hosted runners, not just from the local network.

## 2. One-time server provisioning

For this initial handoff, `bootstrap.sh`, templates, a release bundle, and a deployment public key can be uploaded together to `~/xr-learning-deploy`. If that prepared folder is present, run `sudo bash ~/xr-learning-deploy/bootstrap.sh` instead of manually repeating sections 2–4. It refuses to overwrite an existing XR Learning installation, generates a production Django secret on the server, installs the first release, and adds the Nginx site. Then run Certbot as shown in section 4 and configure GitHub secrets in section 5. This script leaves other Nginx sites in place. If it fails partway through, inspect the changes before rerunning; it deliberately does not undo administrator changes automatically.

On Ubuntu, as an administrator:

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv nginx certbot python3-certbot-nginx curl rsync
sudo useradd --create-home --shell /bin/bash --gid www-data xrdeploy
sudo install -d -o xrdeploy -g www-data -m 0750 /srv/xr_learning
sudo install -d -o xrdeploy -g www-data -m 0750 /srv/xr_learning/{releases,incoming,shared}
sudo install -d -o xrdeploy -g www-data -m 0750 /srv/xr_learning/shared/{media,backups}
sudo install -d -o xrdeploy -g www-data -m 0700 /home/xrdeploy/.ssh
```

If `xrdeploy` already exists, inspect it rather than recreating it. This account should be dedicated to this application. The service runs as this user with `www-data` group access to static files.

## 3. Dedicated GitHub Actions SSH key

Generate a **new deployment-only key**, separate from your personal SSH key, on your trusted computer:

```powershell
ssh-keygen -t ed25519 -C "xr-learning-github-actions" -f "$env:USERPROFILE/.ssh/xr_learning_actions"
```

Use an empty passphrase for this dedicated automation key. Keep it outside the repository. Add its `.pub` contents as a single line to `/home/xrdeploy/.ssh/authorized_keys` on the server, prefixed with `restrict ` to disable forwarding and PTY while preserving noninteractive command and SCP access. Then set ownership and permissions:

For the prepared initial handoff on this computer, the dedicated key is already generated in `.tmp/xr_learning_actions` (private) and `.tmp/xr_learning_actions.pub` (public), both ignored by Git. A verified known_hosts entry is saved in `.tmp/xr_learning_known_hosts`. Only the public key is uploaded with the bootstrap files. Use these existing files for the GitHub secrets instead of generating a second key. Move the private key to your secure SSH-key storage after completing setup; do not delete it before saving the GitHub secret.

```bash
sudo chown xrdeploy:www-data /home/xrdeploy/.ssh/authorized_keys
sudo chmod 600 /home/xrdeploy/.ssh/authorized_keys
```

Allow only this service restart through sudo:

```bash
echo 'xrdeploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart xr-learning.service' | sudo tee /etc/sudoers.d/xr-learning
sudo chmod 440 /etc/sudoers.d/xr-learning
sudo visudo -cf /etc/sudoers.d/xr-learning
```

The deployment key grants execution as the application user. Protect edits to workflows and deployment code, and restrict pushes to `main` appropriately.

## 4. Install configuration files

From your computer, copy the tracked deployment templates to your admin account:

```powershell
scp -r deploy rpalvarez@ptcsibugay.online:~/xr-learning-deploy
```

On Ubuntu:

```bash
sudo install -o xrdeploy -g www-data -m 0600 ~/xr-learning-deploy/production.env.example /srv/xr_learning/shared/.env
sudo -u xrdeploy nano /srv/xr_learning/shared/.env
```

Replace `DJANGO_SECRET_KEY` with a long random secret (generate using `python3 -c 'import secrets; print(secrets.token_urlsafe(64))'`). Keep database and media paths from the template. Add Google credentials if ready, with production callback URI `https://immersive.ptcsibugay.online/accounts/google/login/callback/`. Never paste secrets into workflow YAML or commit them.

Configure real SMTP and `ACCOUNT_EMAIL_VERIFICATION=mandatory` before public registration. The template's console email backend and no verification are pilot settings, not working email delivery. Allauth's fallback rate-limit cache is process-local; use a shared cache before scaling workers or relying on rate limiting for a public launch.

```bash
sudo install -m 0644 ~/xr-learning-deploy/systemd/xr-learning.service /etc/systemd/system/xr-learning.service
sudo systemctl daemon-reload
sudo systemctl enable xr-learning.service
sudo install -m 0644 ~/xr-learning-deploy/nginx/immersive.conf /etc/nginx/sites-available/xr-learning
sudo ln -s /etc/nginx/sites-available/xr-learning /etc/nginx/sites-enabled/xr-learning
sudo nginx -t
sudo systemctl reload nginx
```

Do not overwrite another site's Nginx configuration. This adds a domain-specific virtual host. Gunicorn will not start successfully until the first code release exists.

Once DNS reaches this Nginx and TCP 80/443 are open:

```bash
sudo certbot --nginx -d immersive.ptcsibugay.online --redirect
sudo certbot renew --dry-run
```

Certbot adds the HTTPS listener and HTTP redirect to the site. Keep `X-Forwarded-Proto $scheme` in the HTTPS proxy block. Django trusts that header only because Gunicorn is bound to loopback. If TLS terminates at a different proxy, review the header and certificate setup rather than copying it unchanged.

## 5. Configure GitHub secrets and enable deployment

In repository **Settings → Secrets and variables → Actions**, add these secrets (or add them to the `production` environment):

| Secret | Value |
| --- | --- |
| `DEPLOY_HOST` | The reachable SSH hostname, normally `ptcsibugay.online` |
| `DEPLOY_PORT` | `22` |
| `DEPLOY_USER` | `xrdeploy` |
| `DEPLOY_SSH_KEY` | Entire private deployment key, including BEGIN/END lines |
| `DEPLOY_KNOWN_HOSTS` | Verified OpenSSH known_hosts entry for the deployment hostname and port |

Obtain the host key fingerprint directly from the server console or an already trusted SSH connection:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Collect a candidate entry from your computer with `ssh-keyscan -t ed25519 ptcsibugay.online`, compare its fingerprint to the trusted value, then store the verified entry as `DEPLOY_KNOWN_HOSTS`. For custom ports, use `ssh-keyscan -p PORT`. Do not disable host checking or blindly trust a scan performed in CI.

Add a **repository variable** `DEPLOY_ENABLED` with value `true` after completing setup. The `production` environment can restrict deployment to `main`; do not configure required manual approvals if you want fully automatic deployment.

Push to `main` or open **Actions → Test and deploy XR Learning → Run workflow** on `main`. Repository source is uploaded from the runner; the server does not need a GitHub token or a GitHub deploy key to clone private repositories.

## 6. Verify and operate

```bash
sudo systemctl status xr-learning.service
sudo journalctl -u xr-learning.service -n 100 --no-pager
curl --fail https://immersive.ptcsibugay.online/health/
sudo -u xrdeploy /srv/xr_learning/current/.venv/bin/python /srv/xr_learning/current/manage.py createsuperuser
```

The health response should be `{"status":"ok"}`. Deployment runs a database backup, migrations, and static collection before switching code. It automatically switches back to the previous code if service restart or the loopback health check fails. **It does not reverse database migrations.** Use backward-compatible migrations while the previous release is serving requests; for destructive migrations, plan maintenance and restoration explicitly. A first-deploy failure has no previous release to restore.

Release directories and backups are retained. Monitor disk usage and establish a retention policy after successful deployments. SQLite is appropriate for a small initial deployment; choose PostgreSQL and a separate backup policy as concurrency and data volume grow. Media remains inaccessible through Nginx until validation and access controls are built.

Changing tracked Nginx/systemd templates does not automatically replace root-owned server configuration. Apply those changes as an administrator, validate Nginx, and reload the relevant service.

The deployment check reports HSTS preload guidance as a warning: HSTS starts at one hour, applies to this hostname and its subdomains, and is not submitted for browser preload. Increase its duration after HTTPS is stable.
