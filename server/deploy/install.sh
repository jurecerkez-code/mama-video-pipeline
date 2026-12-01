#!/usr/bin/env bash
# Repeatable Linux install: Python, editor dependencies, mamactl and both services.
# Idempotent. Does not read or print .env secrets. Run as root, or as a sudo user.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA_DIR="${DATA_DIR:-/data}"
OWNER="${MAMA_ADMIN_USER:-${SUDO_USER:-$USER}}"
PYTHON="${PYTHON:-python3}"
VENV="$ROOT/server/.venv"

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "install.sh runs only on the Linux server host." >&2
    exit 1
fi
if ! [[ "$EUID" -eq 0 ]]; then
    echo "Run: sudo $ROOT/server/deploy/install.sh" >&2
    exit 1
fi
if ! id "$OWNER" >/dev/null 2>&1; then
    owner_home="$(getent passwd "$OWNER" | cut -d: -f6)"
else
    owner_home="/home/$OWNER"
fi
run_as() {
    if [[ "$EUID" -eq 0 ]]; then
        runuser -u "$1" -- "$@"
    else
        sudo -u "$1" "$@"
    fi
}
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv ffmpeg git curl rsync
"$PYTHON" --version
ffmpeg -version | sed -n '1p'
if [[ ! -x "$VENV/bin/python" ]]; then
    run_as "$OWNER" "$PYTHON" -m venv "$VENV"
fi
run_as "$OWNER" "$VENV/bin/python" -m pip install -q --upgrade pip
run_as "$OWNER" "$VENV/bin/python" -m pip install -q -r "$ROOT/server/requirements.txt" -r "$ROOT/server/editor/requirements.txt" pytest pyyaml requests

# One command for Jure and Hermes; no editing of shell profiles or secrets is needed.
cat > /usr/local/bin/mamactl <<EOF
#!/usr/bin/env bash
exec "$VENV/bin/python" "$ROOT/server/mamactl.py" "\$@"
EOF
chmod 0755 /usr/local/bin/mamactl

install -d -m 0755 -o "$OWNER" -g "$OWNER" "$DATA_DIR" "$DATA_DIR/jobs" "$DATA_DIR/inbox"

write_service() {
    local name="$1" command="$2"
    cat > "/etc/systemd/system/$name.service" <<EOF
[Unit]
Description=Mama video pipeline $name
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
Type=simple
User=$OWNER
Group=$OWNER
WorkingDirectory=$ROOT
EnvironmentFile=/etc/mama-pipeline/.env
ExecStart=/usr/local/bin/mamactl $command
Restart=on-failure
RestartSec=10
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
EOF
}
write_service mama-inbox dev
write_service mama-worker worker
systemctl daemon-reload
systemctl enable --now mama-inbox mama-worker
PYTHONPATH= "$VENV/bin/python" -m pytest -q "$ROOT/tests"
echo "install.sh OK. Services:"
systemctl is-active mama-inbox mama-worker
echo "Check handover: mamactl devices && mamactl jobs && mamactl e2e"
