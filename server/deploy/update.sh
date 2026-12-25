#!/usr/bin/env bash
# Nightly update of the server host (decision D20, Block 3.5), run as root by mama-update.timer.
# Takes the newest server-v* tag that is part of main, waits until no video is being made, runs install.sh (which runs the
# tests, restarts and checks both services) and mamactl selftest. Anything fails: back to the commit that ran before,
# install.sh again, and Jure hears about it. The same bad tag is tried twice, then only a newer one. Nothing to do when the
# newest tag is already checked out. A power cut in the middle is finished the next night (the file `unfinished`).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OWNER="${MAMA_ADMIN_USER:-$(stat -c %U "$ROOT")}"
ENV_FILE=/etc/mama-pipeline/.env
LOG_TAG="mama-update"
STATE="${MAMA_UPDATE_STATE:-/var/lib/mama-update}"      # unfinished: the commit to go back to; failed: one line per failed try
OFFLINE=0; [[ "${1:-}" == "--offline" ]] && OFFLINE=1

if [[ "$EUID" -ne 0 ]]; then
    echo "Run as root (mama-update.service does)." >&2
    exit 1
fi
as_owner() { runuser -u "$OWNER" -- "$@"; }
git_() { as_owner git -C "$ROOT" "$@"; }
notify() { mamactl notify "$1" >/dev/null 2>&1 || true; logger -t "$LOG_TAG" "$1"; echo "$1"; }
data_dir() {
    local d=""
    [[ -r "$ENV_FILE" ]] && d="$(sed -n 's/^DATA_DIR=//p' "$ENV_FILE" | tail -1)"
    echo "${d:-/data}"
}
install_now() {
    MAMA_ADMIN_USER="$OWNER" DATA_DIR="$(data_dir)" bash "$ROOT/server/deploy/install.sh"
}
self_test() {
    # One real video through the new version. Exit 3: there is no recording for it yet (the first good video of hers leaves
    # one, retention.py); then the tests and both services in install.sh are the test, and the notice says so.
    local rc=0
    as_owner mamactl selftest || rc=$?
    if [[ $rc -eq 3 ]]; then SELF_TEST="bez probnog videa, još nema snimke za njega"; return 0; fi
    return $rc
}
SELF_TEST="i probni video"

if [[ "$OFFLINE" -eq 0 ]]; then
    git_ fetch --tags --force --quiet origin || { notify "mama-update: git fetch nije uspio, ostajem na trenutnoj verziji"; exit 0; }
fi
# --offline (the CI test) has no origin/main to compare with
newest="$(git_ for-each-ref --count=1 --sort=-v:refname --format='%(refname:short)' $([[ "$OFFLINE" -eq 1 ]] || echo --merged=origin/main) 'refs/tags/server-v*')"
current="$(git_ describe --tags --exact-match --match 'server-v*' 2>/dev/null || git_ rev-parse --short HEAD)"
mkdir -p "$STATE"
if [[ -z "$newest" ]]; then
    echo "no server-v* tag yet; staying on $(git_ rev-parse --short HEAD)"
    exit 0
fi
# compare commits, not names: one commit can carry a client tag and two server tags
if [[ "$(git_ rev-parse "$newest^{commit}")" == "$(git_ rev-parse HEAD)" && ! -s "$STATE/unfinished" ]]; then
    echo "up to date: $newest"
    exit 0
fi
if [[ "$(grep -cxF "$newest" "$STATE/failed" 2>/dev/null || true)" -ge 2 ]]; then
    echo "$newest failed twice, waiting for a newer one"
    exit 0
fi
free_kb="$(df --output=avail -k "$ROOT" | tail -1)"
if [[ "$free_kb" -lt "${MAMA_UPDATE_MIN_KB:-3000000}" ]]; then   # git writes half files on a full disk, and the services run from them
    notify "mama-update: $newest čeka, na disku je samo $((free_kb / 1000)) MB"
    exit 0
fi
# A video that is being made is finished first: an update restarts the worker and takes the processor for its own test.
# Exit 4 is "busy"; any other error is a broken installation, and then the update is exactly what helps.
busy() { local rc=0; as_owner mamactl idle >/dev/null 2>&1 || rc=$?; [[ $rc -eq 4 ]]; }
for _ in $(seq "${MAMA_UPDATE_WAITS:-36}"); do
    busy || break
    sleep 300
done
if busy; then
    echo "$newest waits for tomorrow: a video is still being made"
    exit 0
fi
# tools/profile.py writes the skill and the model names into this folder; that is not a local change of Jure's.
git_ checkout --quiet -- server/hermes/profile
if [[ -n "$(git_ status --porcelain --untracked-files=no)" ]]; then
    notify "mama-update: $newest nije instaliran, repo na serveru ima lokalne izmjene (git status)"
    exit 1
fi

previous="$(cat "$STATE/unfinished" 2>/dev/null || true)"; previous="${previous:-$(git_ rev-parse HEAD)}"
echo "$previous" > "$STATE/unfinished"      # still there next time: the power went in the middle, so do it again
as_owner mamactl backup "$(data_dir)/prije-azuriranja.zip" >/dev/null || true
echo "updating $current -> $newest"
if git_ checkout --quiet --detach "$newest" && install_now && self_test; then
    rm -f "$STATE/unfinished" "$STATE/failed"
    notify "mama-update: server je na $newest (prije $current), testovi prošli ($SELF_TEST)"
    exit 0
fi

notify "mama-update: $newest nije prošao testove, vraćam na $current"
echo "$newest" >> "$STATE/failed"
git_ checkout --quiet --force --detach "$previous"
systemctl restart mama-inbox mama-worker || true   # the old code runs again at once, whatever apt or pip say next
if install_now; then
    rm -f "$STATE/unfinished"
    notify "mama-update: vraćeno na $current, sve radi; $newest treba popraviti"
else
    notify "mama-update: vraćanje na $current NIJE uspjelo, treba ručno pogledati (ssh video-server)"
fi
exit 1
