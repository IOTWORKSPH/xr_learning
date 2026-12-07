#!/usr/bin/env bash
# Ubuntu: allow key-only automation even when sshd has UsePAM no.
set -euo pipefail
test "$(id -u)" -eq 0 || { echo 'Run this script with sudo.' >&2; exit 1; }
id xrdeploy >/dev/null
test -s /home/xrdeploy/.ssh/authorized_keys
config=/etc/ssh/sshd_config.d/10-xr-learning-key-only.conf
temporary="$(mktemp)"
trap 'rm -f "$temporary"' EXIT
cat > "$temporary" <<'EOF'
Match User xrdeploy
    AuthenticationMethods publickey
    PasswordAuthentication no
    KbdInteractiveAuthentication no
Match all
EOF
if test -e "$config" && ! cmp -s "$temporary" "$config"; then
    echo "Inspect existing $config before changing its SSH policy." >&2
    exit 1
fi
created=false
if test ! -e "$config"; then
    install -m 0644 "$temporary" "$config"
    created=true
fi
if ! /usr/sbin/sshd -t; then
    if test "$created" = true; then rm -f "$config"; fi
    echo 'SSH configuration validation failed; no reload was performed.' >&2
    exit 1
fi
# Verify the effective policy, including any earlier Match/Include directives.
policy="$(/usr/sbin/sshd -T -C user=xrdeploy,host=localhost,addr=127.0.0.1)"
grep -qx 'authenticationmethods publickey' <<< "$policy"
grep -qx 'passwordauthentication no' <<< "$policy"
grep -qx 'kbdinteractiveauthentication no' <<< "$policy"
systemctl reload ssh
state="$(passwd -S xrdeploy | awk '{print $2}')"
if test "$state" = L || test "$state" = NP; then
    # A valid random hash unlocks the account; its password is not retained.
    # Password and interactive authentication are disabled above.
    usermod --password "$(openssl rand -base64 48 | openssl passwd -6 -stdin)" xrdeploy
fi
echo 'xrdeploy is configured for public-key-only SSH authentication.'
