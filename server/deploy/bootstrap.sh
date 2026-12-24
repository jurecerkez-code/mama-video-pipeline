#!/usr/bin/env bash
# Fresh Ubuntu 24.04 -> running server. Idempotent and non-interactive.
# In Zagreb Jure runs secrets.sh first. CI deliberately substitutes fake Hermes and test settings.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CI=0
[[ "${1:-}" == "--ci" ]] && CI=1
if [[ "$(uname -s)" != Linux ]]; then echo "bootstrap.sh runs only on Ubuntu Linux." >&2; exit 1; fi
if [[ $EUID -ne 0 ]]; then echo "Run: sudo $ROOT/server/deploy/bootstrap.sh" >&2; exit 1; fi
. /etc/os-release
[[ "${VERSION_ID:-}" == 24.04 ]] || echo "WARNING: tested on Ubuntu 24.04, found ${PRETTY_NAME:-unknown}"
export DEBIAN_FRONTEND=noninteractive
OWNER="${MAMA_ADMIN_USER:-${SUDO_USER:-$(stat -c '%U' "$ROOT")}}"
[[ -n "$OWNER" ]] || OWNER=mamaedit
if ! id "$OWNER" >/dev/null 2>&1; then OWNER=mamaedit; fi

if [[ -f /etc/mama-pipeline/.env ]]; then
    :   # install.sh sets owner and mode (root, group of the admin user, 640)
elif [[ -f "$ROOT/.env" && "$CI" -eq 0 ]]; then
    # Used by a test checkout, not by the Zagreb laptop: Jure provides .env via secrets.sh.
    echo "Using $ROOT/.env as the server configuration, permissions kept private."
    install -d -m 0700 /etc/mama-pipeline
    install -m 0600 "$ROOT/.env" /etc/mama-pipeline/.env
elif [[ "$CI" -eq 1 ]]; then
    bash "$ROOT/server/deploy/secrets.sh" --ci
else
    echo "Missing /etc/mama-pipeline/.env. Run secrets.sh --from ~/mama.env first; it must not be read by Hermes." >&2
    exit 1
fi
if ! id mamaedit >/dev/null 2>&1; then
    useradd -m -s /bin/bash mamaedit
fi
MAMA_ADMIN_USER="$OWNER" bash "$ROOT/server/deploy/install.sh"

OWNER_HOME="$(getent passwd "$OWNER" | cut -d: -f6)"

if command -v systemctl >/dev/null 2>&1; then
    # A server never sleeps, whatever the machine or a desktop on it would like.
    systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target >/dev/null
    # A laptop that hangs on its charger for years keeps a healthy battery between 75 and 80 % (FACTS B7). The kernel offers
    # these two switches on ThinkPads and several others; where they are missing this does nothing. Set again at every start.
    cat > /usr/local/sbin/mama-battery <<'SH'
#!/bin/sh
root="${1:-/sys/class/power_supply}"
for b in "$root"/BAT*; do
    [ -w "$b/charge_control_end_threshold" ] || continue
    # a start above the old end is refused, so the end goes first, then the start, then the end once more
    echo 80 > "$b/charge_control_end_threshold" 2>/dev/null
    [ -w "$b/charge_control_start_threshold" ] && echo 75 > "$b/charge_control_start_threshold" 2>/dev/null
    echo 80 > "$b/charge_control_end_threshold" 2>/dev/null
    echo "$(basename "$b"): charges up to $(cat "$b/charge_control_end_threshold") %"
done
exit 0
SH
    chmod 0755 /usr/local/sbin/mama-battery
    printf '%s\n' '[Unit]' 'Description=Mama video pipeline: battery between 75 and 80 %' '[Service]' 'Type=oneshot' \
        'ExecStart=/usr/local/sbin/mama-battery' '[Install]' 'WantedBy=multi-user.target' > /etc/systemd/system/mama-battery.service
    systemctl daemon-reload
    systemctl enable --now mama-battery.service >/dev/null 2>&1 || echo "WARNING: battery limit not set"
    # A laptop lid must never stop the server; this does not alter display or power limits.
    install -d -m 0755 /etc/systemd/logind.conf.d
    printf '%s\n' '[Login]' 'HandleLidSwitch=ignore' > /etc/systemd/logind.conf.d/mama-pipeline.conf
fi

if command -v python3 >/dev/null 2>&1 && [[ -x "$ROOT/server/.venv/bin/python" ]]; then
    if [[ "$CI" -eq 1 ]]; then
        echo "CI: skipping network model download; use a fixed fixture model for the e2e stage."
    else
        runuser -u "$OWNER" -- env HOME="$OWNER_HOME" PYTHONPATH= "$ROOT/server/.venv/bin/python" "$ROOT/server/deploy/prefetch.py"
    fi
fi

echo "bootstrap.sh OK. No secret values were printed."
echo "  Ubuntu: ${PRETTY_NAME}"
echo "  Python: $("$ROOT/server/.venv/bin/python" --version 2>&1)"
echo "  ffmpeg: $(ffmpeg -version 2>/dev/null | sed -n '1p')"
HERMES_AT="$(ls "$OWNER_HOME/.local/bin/hermes" /usr/local/bin/hermes 2>/dev/null | head -n1 || true)"
echo "  Hermes: ${HERMES_AT:-not installed}"
echo "  Address for mom's app: $(sed -n 's/^REVIEW_BASE_URL=//p' /etc/mama-pipeline/.env 2>/dev/null || true)"
echo "  Inbox: $(systemctl is-active mama-inbox 2>/dev/null || true)"
echo "  Worker: $(systemctl is-active mama-worker 2>/dev/null || true)"
echo "Next: mamactl selftest. Without SELFTEST_DIR in the .env it says so; then run mamactl status."
