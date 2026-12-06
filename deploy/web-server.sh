#!/usr/bin/env bash
# Pure selection function, shared by bootstrap and its regression checks.
select_web_server() {
    local listeners="${1-}" apache=false nginx=false line
    while IFS= read -r line; do
        if test -n "$line" && [[ "$line" != *'"apache2"'* && "$line" != *'"httpd"'* && "$line" != *'"nginx"'* ]]; then
            echo 'An unrecognized process owns port 80/443. Inspect it before installing a proxy.' >&2
            return 1
        fi
    done <<< "$listeners"
    [[ "$listeners" != *'"apache2"'* && "$listeners" != *'"httpd"'* ]] || apache=true
    [[ "$listeners" != *'"nginx"'* ]] || nginx=true
    if test "$apache" = true && test "$nginx" = true; then
        echo 'Apache and Nginx both own public listeners. Inspect IPv4/IPv6 routing before setup.' >&2
        return 1
    elif test "$apache" = true; then
        echo apache
    elif test "$nginx" = true || test -z "$listeners"; then
        echo nginx
    else
        echo 'An unrecognized process owns port 80/443. Inspect it before installing a proxy.' >&2
        return 1
    fi
}
