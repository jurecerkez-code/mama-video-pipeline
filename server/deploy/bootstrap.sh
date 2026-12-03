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
    [[ "$(stat -c '%a' /etc/mama-pipeline/.env)" == 600 ]] || chmod 0600 /etc/mama-pipeline/.env
elif [[ -f "$ROOT/.env" && "$CI" -eq 0 ]]; then
    # Used by a test checkout, not by the Zagreb laptop: Jure provides .env via secrets.sh.
    echo "Using $ROOT/.env as the server configuration, permissions kept private."
    install -d -m 0700 /etc/mama-pipeline
    install -m 0600 "$ROOT/.env" /etc/mama-pipeline/.env
elif [[ "$CI" -eq 1 ]]; then
    "$ROOT/server/deploy/secrets.sh" --ci
else
    echo "Missing /etc/mama-pipeline/.env. Run secrets.sh --from ~/mama.env first; it must not be read by Hermes." >&2
    exit 1
fi
MAMA_ADMIN_USER="$OWNER" "$ROOT/server/deploy/install.sh"

if ! id mamaedit >/dev/null 2>&1; then
    useradd -m -s /bin/bash mamaedit
fi
MAMA_ADMIN_USER="$OWNER" "$ROOT/server/deploy/install.sh"

# Hermes already comes from the handover. In CI it is intentionally absent.
if command -v hermes >/dev/null 2>&1; then
    if [[ "$CI" -eq 0 ]]; then
        runuser -u mamaedit -- env HOME=/home/mamaedit "$ROOT/server/.venv/bin/python" "$ROOT/tools/profile.py"
        install -m 0644 /dev/stdin /etc/sudoers.d/mama-pipeline <<'SUDO'
mamaedit ALL=(root) NOPASSWD:/usr/local/bin/mamactl submit *
mamaedit ALL=(root) NOPASSWD:/usr/local/bin/mamactl hold *
SUDO
        visudo -c
    fi
else
    echo "Hermes not installed yet. HANDOVER C installs it; rerun bootstrap after it is available."
fi


if command -v systemctl >/dev/null 2>&1; then
    # A laptop lid must never stop the server; this does not alter display or power limits.
    install -d -m 0755 /etc/systemd/logind.conf.d
    printf '%s\n' '[Login]' 'HandleLidSwitch=ignore' > /etc/systemd/logind.conf.d/mama-pipeline.conf
fi

if command -v python3 >/dev/null 2>&1 && [[ -x "$ROOT/server/.venv/bin/python" ]]; then
    if [[ "$CI" -eq 1 ]]; then
        echo "CI: skipping network model download; use a fixed fixture model for the e2e stage."
    else
        PYTHONPATH= "$ROOT/server/.venv/bin/python" "$ROOT/server/deploy/prefetch.py"
    fi
fi

echo "bootstrap.sh OK. No secret values were printed."
echo "  Ubuntu: ${PRETTY_NAME}"
echo "  Python: $("$ROOT/server/.venv/bin/python" --version 2>&1)"
echo "  ffmpeg: $(ffmpeg -version 2>/dev/null | sed -n '1p')"
echo "  Hermes: $(command -v hermes || echo 'not installed')"
echo "  Inbox: $(systemctl is-active mama-inbox 2>/dev/null || true)"
echo "  Worker: $(systemctl is-active mama-worker 2>/dev/null || true)"
echo "Next: mamactl e2e. If e2e is not available yet, run mamactl status instead."
