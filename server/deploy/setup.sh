#!/usr/bin/env bash
# One command from a fresh Ubuntu Server 24.04 to the running server (POSTAVLJANJE.md, part 1). Run it as the user you log in with,
# never with sudo; it asks for that password once. Every step looks first whether it is already done, so after a power cut, a
# closed window or an error the answer is always the same: run it again.
#
#   bash server/deploy/setup.sh            everything that is missing
#   bash server/deploy/setup.sh --check    only say what is there and what is not (no password, changes nothing)
#
# tools/novi_server.cmd on Jure's Windows laptop sends the settings here and starts this over SSH.
# What only a person can do: log in to Tailscale in a browser. The script prints the link and waits.
set -euo pipefail

REPO=https://github.com/jurecerkez-code/mama-video-pipeline
ROOT="${MAMA_ROOT:-$HOME/mama-video-pipeline}"
ENV_FILE=/etc/mama-pipeline/.env
LOG="$HOME/mama-setup.log"
HERMES="$HOME/.local/bin/hermes"
CHECK=0; [[ "${1:-}" == "--check" ]] && CHECK=1

say() { printf '\n== %s\n' "$*"; }
stop() { printf '\n!! %s\n' "$*" >&2; exit 1; }
address() { tailscale ip -4 2>/dev/null | head -n1 || true; }

if [[ $CHECK -eq 1 ]]; then
    line() { if eval "$2" >/dev/null 2>&1; then echo "[OK] $1"; else echo "[!!] $1: $3"; fi; }
    line "Ubuntu 24.04" '. /etc/os-release && [[ "$VERSION_ID" == 24.04 ]]' "server radi samo na Ubuntu Server 24.04 LTS"
    line "repozitorij" '[[ -d "$ROOT/.git" ]]' "nedostaje $ROOT"
    line "Tailscale" '[[ -n "$(address)" ]]' "nije instaliran ili nije prijavljen"
    line "postavke" '[[ -f "$ENV_FILE" ]]' "nema ih na serveru; na Windows laptopu dvoklik na tools\\novi_server.cmd"
    line "Hermes" '[[ -x "$HERMES" ]] || command -v hermes' "nije instaliran"
    line "server" 'systemctl is-active mama-inbox mama-worker' "ne radi"
    if command -v mamactl >/dev/null; then echo; mamactl check || true
    else printf '\nSve što nedostaje napravi: bash %s/server/deploy/setup.sh\n' "$ROOT"; fi
    exit 0
fi

[[ "$(uname -s)" == Linux ]] || stop "Ovo se pokreće na novom serveru, ne na ovom računalu."
[[ "$EUID" -ne 0 ]] || stop "Pokreni bez sudo, kao svoj korisnik."
. /etc/os-release
[[ "${VERSION_ID:-}" == 24.04 || -n "${MAMA_ANY_UBUNTU:-}" ]] || stop "Ovo je ${PRETTY_NAME:-nepoznat sustav}, a server radi na Ubuntu Server 24.04 LTS. Instaliraj 24.04."
exec > >(tee -a "$LOG") 2>&1       # the whole story, also for Hermes when something stops
echo "$(date '+%d.%m.%Y. %H:%M')  setup.sh"

say "1/7  Lozinka ovog servera (samo jednom)"
sudo -v || stop "Bez lozinke ne mogu instalirati."
( while kill -0 $$ 2>/dev/null; do sudo -n true 2>/dev/null; sleep 60; done ) &      # so that sudo does not ask again in an hour
trap 'kill %1 2>/dev/null || true' EXIT
ram=$(awk '/^MemTotal/ {print int($2 / 1000000 + 0.5)}' /proc/meminfo); free=$(df --output=avail -BG "$HOME" | tail -1 | tr -dc 0-9)
echo "   $PRETTY_NAME, $ram GB memorije, $free GB slobodno"
[[ "$ram" -ge 7 || -n "${MAMA_ANY_UBUNTU:-}" ]] || stop "Premalo memorije: treba 16 GB, najmanje 8."
need=30; [[ -x /usr/local/bin/mamactl ]] && need=5          # the big downloads are here already
[[ "$free" -ge $need ]] || stop "Premalo mjesta: treba barem $need GB slobodno."

say "2/7  Repozitorij"
for _ in $(seq 90); do sudo apt-get update -qq && break; echo "   Ubuntu još sam sebe ažurira, čekam"; sleep 10; done
sudo apt-get install -y -qq -o DPkg::Lock::Timeout=900 git curl ca-certificates xz-utils >/dev/null
[[ -d "$ROOT/.git" ]] || git clone --quiet "$REPO" "$ROOT"
cd "$ROOT"
if [[ ! -x /usr/local/bin/mamactl && -z "${MAMA_KEEP_CODE:-}" ]]; then        # later the nightly update decides
    git fetch --quiet --tags --force origin
    newest="$(git tag -l 'server-v*' --merged origin/main --sort=-v:refname | head -1)"
    git checkout --quiet --detach "${newest:-origin/main}"
fi
echo "   $ROOT: $(git describe --tags --always)"

say "3/7  Tailscale"
command -v tailscale >/dev/null || curl -fsSL https://tailscale.com/install.sh | sh
if [[ -z "$(address)" ]]; then
    echo "   Otvori ovaj link u pregledniku i prijavi se svojim Tailscale računom. Ja čekam ovdje."
    sudo tailscale up --hostname=video-server
fi
[[ -n "$(address)" ]] || stop "Tailscale još nema adresu. Pokreni ponovno."
echo "   adresa: $(address)"

say "4/7  Postavke i glazba"
if [[ -f "$HOME/mama.env" ]]; then
    sudo bash "$ROOT/server/deploy/secrets.sh" --from "$HOME/mama.env"
elif [[ -f "$ENV_FILE" ]]; then
    echo "   već su na serveru"
else
    echo "   Na Windows laptopu dvoklik na tools\\novi_server.cmd pošalje ih ovamo. Ako njega nemaš pri ruci, upiši ih sada:"
    sudo bash "$ROOT/server/deploy/secrets.sh"
fi

say "5/7  Hermes (oko 3 minute)"
if [[ ! -x "$HERMES" ]] && ! command -v hermes >/dev/null; then
    curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --non-interactive --skip-browser --skip-computer-use --no-gateway-service
fi
export PATH="$HOME/.local/bin:$PATH"
echo "   $(hermes --version 2>/dev/null | head -1 || echo 'nije uspjelo')"

say "6/7  Server (15 do 30 minuta, najviše traje skidanje)"
sudo --preserve-env=MAMA_ANY_UBUNTU env MAMA_ADMIN_USER="$USER" bash "$ROOT/server/deploy/bootstrap.sh"

say "7/7  Provjera: svaki dio stvarno upotrijebljen jednom"
if mamactl check; then
    mamactl client sync || true
    cat <<TXT

Gotovo. Ovaj server je spreman i pali se sam.

Sljedeće, u Tailscale konzoli (login.tailscale.com/admin/machines), kraj video-server: tri točkice, Disable key expiry.
Onda mamin laptop: mamactl device add mama-laptop

TXT
else
    printf '\nKad to popraviš, pokreni ponovno: bash %s/server/deploy/setup.sh\nAko zapneš: cd %s && hermes, pa mu reci: "Nešto na serveru ne radi, pogledaj i objasni mi."\n' "$ROOT" "$ROOT"
    exit 1
fi
