#!/usr/bin/env bash
# One-off server tuning for production (see docs/OPERATIONS.md, nginx section).
#   MODE=inspect (default): read only, prints what would change.
#   MODE=apply: backs up, then
#     - adds /etc/nginx/conf.d/jeterp-tuning.conf (server_tokens off, gzip, 30d cache for CSS/JS/fonts)
#       only for directives the live config does not already set; removed again if `nginx -t` fails
#     - sets SESSION_SECURE_COOKIE=true in .env (only when APP_URL is https and http redirects to https)
#       and re-caches config
#   opcache is only reported, never changed.
# Never prints secret values from .env.
set -uo pipefail
APP_DIR="${APP_DIR:-/var/www/jeterp}"
MODE="${MODE:-inspect}"
TS="$(date +%Y%m%d-%H%M%S)"
SNIPPET=/etc/nginx/conf.d/jeterp-tuning.conf
r() { echo "RESULT $1=$2"; }
fail() { r error "$1"; exit 1; }

cd "$APP_DIR" || fail "APP_DIR not found"

SUDO=""
if [ "$(id -u)" != 0 ]; then
  if sudo -n true 2>/dev/null; then SUDO="sudo -n"; else SUDO="nosudo"; fi
fi
r user "$(id -un) sudo=${SUDO:-root}"

# ---------- nginx ----------
NGINX_OK=1
command -v nginx >/dev/null || NGINX_OK=0
if [ "$NGINX_OK" = 1 ] && [ "$SUDO" != nosudo ]; then
  # nginx -T without our own snippet, so a re-run sees the original config.
  LIVE="$($SUDO nginx -T 2>/dev/null | awk -v s="$SNIPPET" '/^# configuration file /{skip=($4==s":")} !skip' | sed 's/#.*//')"
  has() { grep -Eq "(^|[;{[:space:]])$1[[:space:]]" <<<"$LIVE"; }
  r nginx_version "$(nginx -v 2>&1 | sed 's/.*\///')"
  r nginx_confd_included "$(grep -Eq 'include[[:space:]]+/etc/nginx/conf.d/\*\.conf' <<<"$LIVE" && echo yes || echo no)"
  r nginx_existing "$(for d in server_tokens gzip gzip_vary gzip_min_length gzip_types expires; do has "$d" && printf '%s ' "$d"; done)"

  {
    echo "# Managed by scripts/ops/server-tune.sh ($TS). Remove this file and reload nginx to undo."
    has server_tokens   || echo "server_tokens off;"
    has gzip            || echo "gzip on;"
    has gzip_vary       || echo "gzip_vary on;"
    has gzip_min_length || echo "gzip_min_length 1024;"
    has gzip_types      || echo "gzip_types text/css application/javascript text/javascript application/json image/svg+xml;"
    if ! has expires; then
      # Cache only versioned asset types; HTML/JSON from PHP stay uncached (map default off).
      echo 'map $sent_http_content_type $jeterp_static_expires {'
      echo '    default                 off;'
      echo '    text/css                30d;'
      echo '    application/javascript  30d;'
      echo '    text/javascript         30d;'
      echo '    font/woff2              30d;'
      echo '    font/woff               30d;'
      echo '}'
      echo 'expires $jeterp_static_expires;'
    fi
  } > /tmp/jeterp-tuning.conf
  r nginx_planned "$(grep -v '^#' /tmp/jeterp-tuning.conf | grep -Eo '^[a-z_]+' | sort -u | tr '\n' ' ')"
else
  r nginx_planned "skipped (nginx missing or no sudo)"
fi

# ---------- session cookie ----------
APP_URL="$(grep -E '^APP_URL=' .env | tail -1 | cut -d= -f2- | tr -d '"'"'"' \r')"
CUR_SECURE="$(grep -E '^SESSION_SECURE_COOKIE=' .env | tail -1 | cut -d= -f2- | tr -d '"'"'"' \r')"
r app_url_scheme "${APP_URL%%://*}"
r session_secure_cookie "${CUR_SECURE:-unset}"
HOST="${APP_URL#*://}"; HOST="${HOST%%/*}"
HTTP_REDIRECT="$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 10 "http://$HOST/login" 2>/dev/null || true)"
r http_login "$HTTP_REDIRECT"
COOKIE_OK=0
if [[ "$APP_URL" == https://* ]] && [[ "$HTTP_REDIRECT" =~ ^30[178]\ https:// ]]; then COOKIE_OK=1; fi
r cookie_change "$([ "$CUR_SECURE" = true ] && echo already || { [ "$COOKIE_OK" = 1 ] && echo planned || echo 'blocked (site not https-only)'; })"

# ---------- opcache (report only) ----------
for ini in /etc/php/*/fpm/php.ini; do
  [ -f "$ini" ] || continue
  dir="$(dirname "$ini")"
  vals="$(cat "$ini" "$dir"/conf.d/*.ini 2>/dev/null | sed 's/;.*//' | grep -E '^[[:space:]]*opcache\.(enable|memory_consumption|validate_timestamps|max_accelerated_files)[[:space:]]*=' | tr -d ' ' | tr '\n' ' ')"
  loaded="$(ls "$dir"/conf.d 2>/dev/null | grep -c opcache)"
  r "opcache_$(echo "$dir" | cut -d/ -f4)" "module_ini=$loaded ${vals:-defaults}"
done

[ "$MODE" = apply ] || { r mode "inspect only, nothing changed"; exit 0; }

# ================= apply =================
if [ "${NGINX_OK}" = 1 ] && [ "$SUDO" != nosudo ]; then
  if ! grep -Eq "include[[:space:]]+/etc/nginx/conf.d/*.conf" <<<"$LIVE"; then
    r nginx_apply "skipped: conf.d is not included by nginx.conf"
  elif [ "$(grep -vc "^#" /tmp/jeterp-tuning.conf)" -gt 0 ]; then
    $SUDO tar -czf "/root/nginx-backup-$TS.tgz" /etc/nginx 2>/dev/null || $SUDO tar -czf "/tmp/nginx-backup-$TS.tgz" /etc/nginx
    $SUDO install -m 644 /tmp/jeterp-tuning.conf "$SNIPPET"
    if $SUDO nginx -t 2>/tmp/nginx-t.txt; then
      $SUDO systemctl reload nginx && r nginx_apply "ok (reloaded)" || r nginx_apply "reload failed"
    else
      $SUDO rm -f "$SNIPPET"
      r nginx_apply "nginx -t failed, snippet removed: $(tr '\n' ' ' </tmp/nginx-t.txt | cut -c1-300)"
    fi
  else
    r nginx_apply "nothing to add"
  fi
fi

if [ "$CUR_SECURE" != true ] && [ "$COOKIE_OK" = 1 ]; then
  cp -p .env ".env.bak-$TS"
  if grep -qE '^SESSION_SECURE_COOKIE=' .env; then
    sed -i 's/^SESSION_SECURE_COOKIE=.*/SESSION_SECURE_COOKIE=true/' .env
  else
    printf '\nSESSION_SECURE_COOKIE=true\n' >> .env
  fi
  if php artisan config:cache >/dev/null 2>&1; then
    r cookie_apply "ok (backup .env.bak-$TS)"
  else
    cp -p ".env.bak-$TS" .env; php artisan config:cache >/dev/null 2>&1
    r cookie_apply "config:cache failed, .env restored"
  fi
fi
r mode "apply done"
