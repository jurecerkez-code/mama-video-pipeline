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
run_as() {
    local user="$1"; shift
    if [[ "$EUID" -eq 0 ]]; then
        runuser -u "$user" -- "$@"
    else
        sudo -u "$user" "$@"
    fi
}
now() { echo "   $(date +%H:%M)  $*"; }          # half an hour without a word looks like a computer that stands still
export DEBIAN_FRONTEND=noninteractive
now "programi iz Ubuntua"
# Ubuntu's own updater may hold the lock (on the first day it does): wait up to 15 minutes for it
for _ in $(seq 90); do apt-get update -qq && break; sleep 10; done
apt-get install -y -qq -o DPkg::Lock::Timeout=900 python3 python3-venv ffmpeg git curl rsync smartmontools hunspell hunspell-hr
# What the browser behind the graphics needs (E22). Never fatal: without it videos go out without graphics.
apt-get install -y -qq -o DPkg::Lock::Timeout=900 --no-install-recommends libnss3 libatk1.0-0t64 libatk-bridge2.0-0t64 libcups2t64 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2t64 libpango-1.0-0 libcairo2 ||
    echo "WARNING: browser libraries for the graphics are missing"
"$PYTHON" --version
ffmpeg -version | sed -n '1p'
now "Python i montaža"
if [[ ! -x "$VENV/bin/python" ]]; then
    run_as "$OWNER" "$PYTHON" -m venv "$VENV"
fi
run_as "$OWNER" "$VENV/bin/python" -m pip install -q --upgrade pip
run_as "$OWNER" "$VENV/bin/python" -m pip install -q -r "$ROOT/server/requirements.txt" -r "$ROOT/server/editor/requirements.txt" pytest pytest-bdd pyyaml requests httpx
run_as "$OWNER" "$VENV/bin/python" -m pip install -q --no-deps -r "$ROOT/server/editor/requirements-nodeps.txt" ||
    echo "WARNING: no text reader; a mirrored recording is not noticed by itself (E21)"
OWNER_HOME="$(getent passwd "$OWNER" | cut -d: -f6)"
now "grafike"
run_as "$OWNER" env HOME="$OWNER_HOME" PYTHONPATH= "$VENV/bin/python" "$ROOT/server/graphics/gfx.py" install ||
    echo "WARNING: no graphics on this machine; videos go out without them (E22)"

now "titlovi točno na glasu (prvi put skida 1,3 GB)"
run_as "$OWNER" env HOME="$OWNER_HOME" PYTHONPATH= HF_HUB_DISABLE_PROGRESS_BARS=1 "$VENV/bin/python" "$ROOT/server/editor/word_times.py" fetch ||
    echo "WARNING: no exact times of her words; the captions may run a little ahead of her voice (E43)"

# Hermes lives in the home of the user the worker runs as; systemd does not know ~/.local/bin by itself.
RUN_PATH="$OWNER_HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# One command for Jure and Hermes; no editing of shell profiles or secrets is needed. Typed with sudo it still runs as $OWNER: as root
# it did not find Hermes, and left files among the videos that the worker may not delete.
cat > /usr/local/bin/mamactl <<EOF
#!/usr/bin/env bash
run=("$VENV/bin/python" "$ROOT/server/mamactl.py" "\$@")
if [[ \$EUID -eq 0 && "$OWNER" != root ]]; then exec runuser -u "$OWNER" -- env HOME="$OWNER_HOME" PATH="$RUN_PATH" "\${run[@]}"; fi
exec "\${run[@]}"
EOF
chmod 0755 /usr/local/bin/mamactl

install -d -m 0755 -o "$OWNER" -g "$OWNER" "$DATA_DIR" "$DATA_DIR/jobs" "$DATA_DIR/inbox"

# The .env: root owns it, the admin user's group (the services and mamactl run as that user) may read
# it, nobody else.
if [[ -f /etc/mama-pipeline/.env ]]; then
    chown root:"$OWNER" /etc/mama-pipeline /etc/mama-pipeline/.env
    chmod 0750 /etc/mama-pipeline
    chmod 0640 /etc/mama-pipeline/.env
fi

if run_as "$OWNER" env PATH="$RUN_PATH" bash -c 'command -v hermes' >/dev/null 2>&1; then
    run_as "$OWNER" env HOME="$OWNER_HOME" PATH="$RUN_PATH" PYTHONPATH= "$VENV/bin/python" "$ROOT/tools/profile.py"
    HERMES_STATE="ready, profile mama for $OWNER"
else
    HERMES_STATE="NOT INSTALLED for $OWNER: no video can be edited. Install Hermes, then run this again."
fi

write_service() {
    local name="$1" command="$2" more="${3:-}"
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
Environment="PATH=$RUN_PATH"
Environment="HOME=$OWNER_HOME"
EnvironmentFile=/etc/mama-pipeline/.env
ExecStart=/usr/local/bin/mamactl $command
# always, not on-failure: the inbox ends itself cleanly when its code changes, and must come back
Restart=always
RestartSec=10
TimeoutStopSec=30
$more
[Install]
WantedBy=multi-user.target
EOF
}
write_service mama-inbox dev
# When a video needs more memory than there is, only that step ends and is counted (stages.count_try), not the whole worker.
# Hermes works inside this service with a terminal: the code that root runs at night is out of its reach.
write_service mama-worker worker "OOMPolicy=continue
ReadOnlyPaths=$ROOT
"

# Decision D20: the server heals and cleans itself.
# A job that runs once a day or week: a oneshot service plus its timer. Persistent: a run missed while the
# laptop was off happens at the next boot. One that ends with an error tells Jure (mama-failed@).
cat > /etc/systemd/system/mama-failed@.service <<EOF
[Unit]
Description=Mama video pipeline: tell Jure that %i failed

[Service]
Type=oneshot
User=$OWNER
WorkingDirectory=$ROOT
EnvironmentFile=/etc/mama-pipeline/.env
ExecStart=/usr/local/bin/mamactl notify "mama-pipeline: noćni posao %i nije prošao. Zapis na serveru: journalctl -u %i -n 50"
EOF
write_timer() {
    local name="$1" when="$2" user="$3" command="$4" first="${5:-}"
    cat > "/etc/systemd/system/$name.service" <<EOF
[Unit]
Description=Mama video pipeline $name
After=network-online.target
Wants=network-online.target
OnFailure=mama-failed@%n.service

[Service]
Type=oneshot
User=$user
WorkingDirectory=$ROOT
Environment="PATH=$RUN_PATH"
Environment="HOME=$(getent passwd "$user" | cut -d: -f6)"
EnvironmentFile=/etc/mama-pipeline/.env
$first
ExecStart=$command
EOF
    cat > "/etc/systemd/system/$name.timer" <<EOF
[Unit]
Description=Mama video pipeline $name ($when)

[Timer]
OnCalendar=$when
Persistent=true
RandomizedDelaySec=10min

[Install]
WantedBy=timers.target
EOF
}
write_timer mama-maintenance "*-*-* 03:30:00" "$OWNER" "/usr/local/bin/mamactl maintenance --apply"
# Only root may ask a disk about its health; the report itself runs as the admin user and reads the answer from a file.
cat > /usr/local/sbin/mama-disk <<EOF
#!/bin/sh
for d in /dev/sd? /dev/nvme?n?; do [ -b "\$d" ] && echo "\$d" && smartctl -H -A "\$d"; done > "$DATA_DIR/disk.txt" 2>&1
chown $OWNER "$DATA_DIR/disk.txt"
exit 0
EOF
chmod 0755 /usr/local/sbin/mama-disk
write_timer mama-health "Sun *-*-* 09:00:00" "$OWNER" "/usr/local/bin/mamactl health --send" "ExecStartPre=+/usr/local/sbin/mama-disk"
write_timer mama-selftest "Sun *-*-* 06:00:00" "$OWNER" "/usr/local/bin/mamactl selftest --send"
write_timer mama-update "*-*-* 04:30:00" root "/bin/bash $ROOT/server/deploy/update.sh"

# Logs never grow past 500 MB.
install -d -m 0755 /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=500M\n' > /etc/systemd/journald.conf.d/mama.conf
systemctl restart systemd-journald || true
# A frozen machine restarts by itself when it has a hardware watchdog (most laptops do). Ubuntu does not load its driver by
# itself (/etc/modprobe.d/blacklist-watchdog.conf), so it is loaded by name at every start: Intel first, then AMD.
install -d -m 0755 /etc/systemd/system.conf.d
printf '[Manager]\nRuntimeWatchdogSec=60\nRebootWatchdogSec=5min\n' > /etc/systemd/system.conf.d/mama-watchdog.conf
printf '%s\n' '[Unit]' 'Description=Mama video pipeline: hardware watchdog' '[Service]' 'Type=oneshot' \
    "ExecStart=/bin/sh -c 'modprobe iTCO_wdt || modprobe sp5100_tco || true'" '[Install]' 'WantedBy=multi-user.target' \
    > /etc/systemd/system/mama-watchdog.service
systemctl daemon-reload
systemctl enable --now mama-watchdog.service >/dev/null 2>&1 || true
if [[ -e /dev/watchdog || -e /dev/watchdog0 ]]; then
    systemctl daemon-reexec
    echo "watchdog: on (/dev/watchdog)"
else
    echo "watchdog: this machine has no /dev/watchdog; the setting waits for one"
fi

systemctl daemon-reload
systemctl enable mama-inbox mama-worker
# restart, not only start: after an update the running processes still hold the old code. A job in work continues.
systemctl restart mama-inbox mama-worker
systemctl enable --now mama-maintenance.timer mama-health.timer mama-update.timer mama-selftest.timer
now "testovi, oko 2 minute"
# Without the real settings: with them the tests wrote 17 Telegrams to Jure and asked the live model (24 Dec 2026)
if ! env -i PATH="$PATH" HOME=/root LANG=C.UTF-8 MAMA_ENV=/nonexistent "$VENV/bin/python" -m pytest -q -p no:cacheprovider "$ROOT/tests"; then
    # At night this sends the server back to the version before. In setup.sh there is no version before, and `mamactl check`, which
    # really uses every part, says what works.
    [[ -n "${MAMA_BY_HAND:-}" ]] || exit 1
    echo "!! Neki testovi nisu prošli. Postavljanje ide dalje, a agentu pokaži ovaj dio zapisa."
fi
# A service is "activating" for a moment after start; wait for it, and show why when it does not come up.
for svc in mama-inbox mama-worker; do
    for _ in $(seq 1 20); do
        [[ "$(systemctl is-active "$svc" || true)" == active ]] && break
        sleep 1
    done
    if [[ "$(systemctl is-active "$svc" || true)" != active ]]; then
        echo "$svc did not start. Its last log lines:" >&2
        journalctl -u "$svc" -n 40 --no-pager >&2 || true
        exit 1
    fi
done
for tmr in mama-maintenance.timer mama-health.timer mama-update.timer mama-selftest.timer; do
    [[ "$(systemctl is-enabled "$tmr" || true)" == enabled ]] || { echo "$tmr is not enabled" >&2; exit 1; }
done
echo "install.sh OK. Hermes: $HERMES_STATE"
if grep -q '^MAMA_MUSIC=/' /etc/mama-pipeline/.env 2>/dev/null; then echo "Music: ready"; else echo "Music: MISSING (secrets.sh, mama-music.mp3)"; fi
echo "Services and timers:"
systemctl is-active mama-inbox mama-worker
systemctl list-timers 'mama-*' --no-pager || true
echo "Check handover: mamactl devices, mamactl jobs, then mamactl selftest"
