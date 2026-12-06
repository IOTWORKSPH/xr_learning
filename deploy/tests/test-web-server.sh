#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../web-server.sh"
test "$(select_web_server '')" = nginx
test "$(select_web_server 'LISTEN *:80 users:(("apache2",pid=1,fd=1))')" = apache
test "$(select_web_server 'LISTEN *:443 users:(("httpd",pid=1,fd=1))')" = apache
test "$(select_web_server 'LISTEN *:80 users:(("nginx",pid=1,fd=1))')" = nginx
if select_web_server $'LISTEN *:80 users:(("apache2",pid=1))\nLISTEN [::]:443 users:(("nginx",pid=2))' >/dev/null 2>&1; then
    echo 'Mixed public listeners must fail.' >&2
    exit 1
fi
if select_web_server 'LISTEN *:80 users:(("caddy",pid=1))' >/dev/null 2>&1; then
    echo 'Unknown public listeners must fail.' >&2
    exit 1
fi
if select_web_server $'LISTEN *:80 users:(("apache2",pid=1))\nLISTEN [::]:443 users:(("caddy",pid=2))' >/dev/null 2>&1; then
    echo 'A recognized listener must not hide an unknown listener.' >&2
    exit 1
fi
echo 'Web-server selection checks passed.'
