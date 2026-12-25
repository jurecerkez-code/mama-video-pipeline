#!/usr/bin/env bash
# One command from a fresh Ubuntu Server 24.04 to the running server (POSTAVLJANJE.md, part 1). Run it as the user you log in with,
# never with sudo; it asks for that password once. Every step looks first whether it is already done, so after a power cut, a
# closed window or an error the answer is always the same: run it again. It also repairs a server that already runs.
#
#   bash server/deploy/setup.sh            everything that is missing
#   bash server/deploy/setup.sh --check    only say what is there, what is not and what comes next (no password, changes nothing;
#                                          on a finished server it ends with `mamactl check`, which sends Jure a test mail)
#
# The settings and the music are only on Jure's Windows laptop: tools/novi_server.cmd there sends them here and starts this over SSH.
# What only a person can do: log in to Tailscale in a browser. The script prints the link and waits.
set -euo pipefail
{       # bash reads the whole block before it begins, so this file may be replaced while it runs

REPO=https://github.com/jurecerkez-code/mama-video-pipeline
ROOT="${MAMA_ROOT:-$HOME/mama-video-pipeline}"
ENV_FILE=/etc/mama-pipeline/.env
LOG="$HOME/mama-setup.log"
HERMES="$HOME/.local/bin/hermes"

step="početak" told=0 awake="" helper=""
say() { step="$*"; printf '\n== %s\n' "$*"; }
stop() { told=1; printf '\n!! %s\n' "$*" >&2; exit 1; }
address() { tailscale ip -4 2>/dev/null | head -n1 || true; }
here() { ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' || true; }

[[ "$(uname -s)" == Linux ]] || stop "Ovo se pokreće na novom serveru, ne na ovom računalu."
. /etc/os-release
me="${USER:-$(id -un)}"
ram=$(awk '/^MemTotal/ {print int($2 / 1000000 + 0.5)}' /proc/meminfo)
free=$(df --output=avail -BG "$HOME" | tail -1 | tr -dc 0-9)
need="${MAMA_NEED_GB:-30}"; [[ -x /usr/local/bin/mamactl ]] && need=5          # the big downloads are here already
from_windows="Na svom Windows laptopu, na istom internetu kao ovo računalo:
     1. dvoklik na tools\\update_laptop.cmd, da na njemu bude zadnja verzija
     2. dvoklik na tools\\novi_server.cmd. Kad pita za korisnika i adresu, upiši: $me@$(here)
   On donese postavke i glazbu, i sam napravi sve što ovdje nedostaje."

if [[ "${1:-}" == "--check" ]]; then
    line() { if eval "$2" >/dev/null 2>&1; then echo "[OK] $1"; else echo "[!!] $1: $3"; fi; }
    line "Ubuntu 24.04" '[[ "$VERSION_ID" == 24.04 ]]' "server radi samo na Ubuntu Server 24.04 LTS, a ovo je ${PRETTY_NAME:-nešto drugo}"
    line "memorija, $ram GB" '[[ "$ram" -ge 7 ]]' "treba 16 GB, najmanje 8"
    line "mjesto na disku, slobodno $free GB" '[[ "$free" -ge "$need" ]]' "treba barem $need GB slobodno"
    line "SSH, preko njega dolazi tvoj laptop" 'timeout 3 bash -c "</dev/tcp/127.0.0.1/22"' "ne radi; upiši: sudo apt install -y openssh-server"
    line "repozitorij" '[[ -d "$ROOT/.git" ]]' "nedostaje $ROOT"
    line "Tailscale" '[[ -n "$(address)" ]]' "nije instaliran ili nije prijavljen"
    line "postavke" '[[ -f "$ENV_FILE" || -f "$HOME/mama.env" ]]' "još nisu na ovom računalu, stignu s tvog Windows laptopa"
    line "Hermes za montažu" '[[ -x "$HERMES" ]] || command -v hermes' "nije instaliran"
    line "server" 'systemctl is-active mama-inbox mama-worker' "ne radi"
    if command -v mamactl >/dev/null; then echo; mamactl check || true
    elif [[ -f "$ENV_FILE" || -f "$HOME/mama.env" ]]; then printf '\nPostavke su ovdje. Sve ostalo napravi: bash %s/server/deploy/setup.sh\n' "$ROOT"
    else printf '\nSljedeće:\n   %s\n' "$from_windows"; fi
    exit 0
fi

[[ "$EUID" -ne 0 ]] || stop "Pokreni bez sudo, kao svoj korisnik."
exec > >(tee -a "$LOG") 2>&1       # the whole story, also for Hermes when something stops
writer=$!
ended() {
    local code=$?
    [[ -z "$awake" ]] || kill "$awake" 2>/dev/null || true
    if [[ $code -ne 0 && $told -eq 0 ]]; then
        printf '\n!! Stalo je na koraku "%s".\n   Pokreni isto još jednom, nastavlja gdje je stalo. Ako opet stane na istom mjestu:\n' "$step"
        if [[ -n "$helper" ]]; then printf '   cd %s && hermes, pa mu reci: "Postavljanje je stalo, pogledaj %s i objasni mi."\n' "$ROOT" "$LOG"
        else printf '   pokaži agentu kraj datoteke %s\n' "$LOG"; fi
    fi
    exec >&- 2>&-
    wait "$writer" 2>/dev/null || true         # the last lines reach the screen before the window goes
}
trap ended EXIT
echo "$(date '+%d.%m.%Y. %H:%M')  setup.sh"
exec 9>"$HOME/.mama-setup.lock"            # two at once would trip over each other; the programs below do not get number 9, or it stays locked
flock -n 9 || stop "Postavljanje već radi u drugom prozoru. Dvoklik na tools\\novi_server.cmd vraća te na njega."

# what would stop it later stops it now, before the password
[[ "${VERSION_ID:-}" == 24.04 || -n "${MAMA_ANY_UBUNTU:-}" ]] || stop "Ovo je ${PRETTY_NAME:-nepoznat sustav}, a server radi na Ubuntu Server 24.04 LTS. Instaliraj 24.04."
echo "   $PRETTY_NAME, $ram GB memorije, $free GB slobodno"
[[ "$ram" -ge 7 || -n "${MAMA_ANY_UBUNTU:-}" ]] || stop "Premalo memorije: ovdje je $ram GB, treba 16, najmanje 8."
[[ "$free" -ge "$need" ]] || stop "Premalo mjesta: slobodno je $free GB, treba barem $need."
[[ -f "$HOME/mama.env" || -f "$ENV_FILE" ]] || stop "Postavke još nisu na ovom računalu.
   $from_windows"

say "1/7  Lozinka ovog servera (samo jednom, ne vidi se dok tipkaš)"
sudo -v -p "   Lozinka za $me: " || stop "Bez lozinke ne mogu instalirati."
( while kill -0 $$ 2>/dev/null; do sudo -n true; sleep 60; done ) >/dev/null 2>&1 9>&- &      # so that sudo does not ask again in an hour
awake=$!

say "2/7  Repozitorij"
for _ in $(seq 90); do sudo apt-get update -qq && break; echo "   Ubuntu još sam sebe ažurira, čekam"; sleep 10; done
# tmux: the next double click goes on when its window is closed. openssh-server: how he gets here at all.
sudo apt-get install -y -qq -o DPkg::Lock::Timeout=900 git curl ca-certificates xz-utils tmux openssh-server >/dev/null
[[ "$(timedatectl show -p Timezone --value 2>/dev/null)" != *UTC ]] || sudo timedatectl set-timezone Europe/Zagreb      # night is when mom sleeps (FACTS U4)
[[ -d "$ROOT/.git" ]] || git clone --quiet "$REPO" "$ROOT"
cd "$ROOT"
if [[ ! -x /usr/local/bin/mamactl && -z "${MAMA_KEEP_CODE:-}" ]]; then        # later the nightly update decides
    git fetch --quiet --tags --force origin
    newest="$(git for-each-ref --count=1 --sort=-v:refname --format='%(refname:short)' --merged=origin/main 'refs/tags/server-v*')"
    git checkout --quiet --detach "${newest:-origin/main}"
fi
echo "   $ROOT: $(git describe --tags --always)"

say "3/7  Tailscale"
command -v tailscale >/dev/null || curl -fsSL https://tailscale.com/install.sh | sh 9>&-
if [[ -z "$(address)" ]]; then
    echo "   Ako u Tailscale konzoli (login.tailscale.com/admin/machines) već stoji neki video-server, prvo ga obriši: ovaj dobije njegovo ime."
    echo "   Onda otvori ovaj link u pregledniku i prijavi se svojim Tailscale računom. Ja čekam ovdje."
    sudo tailscale up --hostname=video-server
fi
[[ -n "$(address)" ]] || stop "Tailscale još nema adresu. Pokreni ponovno."
echo "   adresa: $(address)"

say "4/7  Postavke i glazba"
if [[ -f "$HOME/mama.env" ]]; then sudo bash "$ROOT/server/deploy/secrets.sh" --from "$HOME/mama.env"
else sudo bash "$ROOT/server/deploy/secrets.sh"; fi          # already here: only this server's address is worked out again

say "5/7  Hermes (oko 3 minute)"
if [[ ! -x "$HERMES" ]] && ! command -v hermes >/dev/null; then
    curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --non-interactive --skip-browser --skip-computer-use --no-gateway-service 9>&-
fi
export PATH="$HOME/.local/bin:$PATH"
echo "   $(hermes --version | head -1)"
python3 "$ROOT/tools/profile.py" >/dev/null && helper=1        # with its key from the first minute: when a later step stops, it can help

say "6/7  Server (15 do 30 minuta, najviše traje skidanje)"
sudo --preserve-env=MAMA_ANY_UBUNTU env MAMA_ADMIN_USER="$me" MAMA_BY_HAND=1 bash "$ROOT/server/deploy/bootstrap.sh"

if [[ -f "$HOME/mama-server.zip" ]]; then       # a server that takes the place of another one: his double click found the copy
    mamactl restore "$HOME/mama-server.zip" 9>&- && echo "   kopija starog servera je vraćena, mamin laptop ga prepoznaje"
    rm -f "$HOME/mama-server.zip"
fi

say "7/7  Provjera: svaki dio stvarno upotrijebljen jednom"
if mamactl check 9>&-; then
    mamactl client sync 9>&- || true
    cat <<TXT

Gotovo. Ovaj server je spreman i pali se sam.

Sljedeće, u Tailscale konzoli (login.tailscale.com/admin/machines), kraj video-server: tri točkice, Disable key expiry.
Onda mamin laptop: mamactl device add mama-laptop

TXT
else
    stop "Još nije spreman. Kraj svakog [!!] piše što napraviti. Poslije toga ponovi isti dvoklik, ili ovdje: bash $ROOT/server/deploy/setup.sh
   Ako zapneš: cd $ROOT && hermes, pa mu reci: \"Nešto na serveru ne radi, pogledaj i objasni mi.\""
fi
exit 0
}
