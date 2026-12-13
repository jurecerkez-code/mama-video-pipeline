#!/usr/bin/env bash
# Nightly update of the server host (decision D20, Block 3.5), run as root by mama-update.timer.
# Takes the newest server-v* tag, runs install.sh (which runs the tests and checks both services) and,
# from Block 4.2 on, mamactl e2e. Anything fails: back to the commit that ran before, install.sh again,
# and a Telegram to Jure. Nothing to do when the newest tag is already checked out.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OWNER="${MAMA_ADMIN_USER:-$(stat -c %U "$ROOT")}"
ENV_FILE=/etc/mama-pipeline/.env
LOG_TAG="mama-update"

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
    # mamactl e2e arrives with Block 4.2; until then install.sh (tests and both services) is the test
    if as_owner mamactl e2e --help >/dev/null 2>&1; then
        as_owner mamactl e2e
    fi
}

if [[ "${1:-}" != "--offline" ]]; then
    git_ fetch --tags --force --quiet origin || { notify "mama-update: git fetch nije uspio, ostajem na trenutnoj verziji"; exit 0; }
fi
newest="$(git_ tag -l 'server-v*' --sort=-v:refname | head -1)"
current="$(git_ describe --tags --exact-match 2>/dev/null || git_ rev-parse --short HEAD)"
if [[ -z "$newest" ]]; then
    echo "no server-v* tag yet; staying on $(git_ rev-parse --short HEAD)"
    exit 0
fi
if [[ "$newest" == "$current" ]]; then
    echo "up to date: $current"
    exit 0
fi
if [[ -n "$(git_ status --porcelain --untracked-files=no)" ]]; then
    notify "mama-update: $newest nije instaliran, repo na serveru ima lokalne izmjene (git status)"
    exit 1
fi

previous="$(git_ rev-parse HEAD)"
echo "updating $current -> $newest"
if git_ checkout --quiet --detach "$newest" && install_now && self_test; then
    notify "mama-update: server je na $newest (prije $current), testovi prošli"
    exit 0
fi

notify "mama-update: $newest nije prošao testove, vraćam na $current"
git_ checkout --quiet --detach "$previous"
if install_now; then
    notify "mama-update: vraćeno na $current, sve radi; $newest treba popraviti"
else
    notify "mama-update: vraćanje na $current NIJE uspjelo, treba ručno pogledati (ssh video-server)"
fi
exit 1
