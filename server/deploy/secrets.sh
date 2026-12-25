#!/usr/bin/env bash
# Copy only known pipeline settings into /etc/mama-pipeline/.env. Print key names, never their values.
#   secrets.sh --from ~/mama.env    the settings of the Windows laptop; next to it may lie mama-music.mp3, the folder mama-whisper
#                                   (the converted Croatian model) and the folder mama-learned (what the pipeline learned there).
#                                   Where the two differ, the file that was changed last wins: a key he renewed on the server is not
#                                   brought back to the old one by the next double click
#   secrets.sh                      everything already set on this server stays, only its own address is worked out again
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TARGET=/etc/mama-pipeline/.env
CI=0
if [[ "${1:-}" == "--ci" ]]; then CI=1; shift; fi
if [[ "${1:-}" == "--from" && -n "${2:-}" ]]; then SOURCE="$2"; else SOURCE=""; fi
if [[ "$EUID" -ne 0 ]]; then echo "Run as root: sudo $ROOT/server/deploy/secrets.sh --from ~/mama.env" >&2; exit 1; fi

# These settings are shared with the build machine. Server-only settings are calculated below.
# Not WHISPER_THREADS: the number of cores of that laptop. Left out, the editor uses the cores of this machine.
KEYS=(PIPELINE_MODE DATA_DIR WHISPER_MODEL WHISPER_GLOSSARY MAMA_BATCH_FRAMES MAMA_RENDER_PRESET
      NEBIUS_BASE_URL NEBIUS_API_KEY LLM_TEXT_MODEL LLM_VISION_MODEL LLM_FALLBACK_MODEL
      SMTP_HOST SMTP_PORT SMTP_USER SMTP_APP_PASSWORD MAIL_MOM MAIL_JURE MAX_MAIL_MB
      TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID HEALTHCHECK_URL RAW_RETENTION_DAYS
      MAMA_MIRROR MAMA_GRAPHICS MAMA_VLM_GATE)
value_of() {
    local key="$1" file="$2"
    # Windows may put a mark (BOM) before the first line, and that setting would be lost
    sed -n "1s/^\xEF\xBB\xBF//; s/^\s*${key}[[:space:]]*=[[:space:]]*//p" "$file" | tail -n1 | sed 's/"$//; s/^"//'
}
declare -A VALUES
# A second run starts from what is already there, so nothing set on the server since then is lost.
if [[ -f "$TARGET" ]]; then
    while IFS='=' read -r key value; do if [[ "$key" =~ ^[A-Z_]+$ ]]; then VALUES["$key"]="$value"; fi; done < "$TARGET"
fi
if [[ -n "$SOURCE" ]]; then
    [[ -f "$SOURCE" ]] || { echo "No source file $SOURCE" >&2; exit 1; }
    kept=()
    for key in "${KEYS[@]}"; do
        value="$(value_of "$key" "$SOURCE")"
        # A Windows path from the build machine (C:\..., for example the converted Whisper model)
        # means nothing on Linux: leave the key out, the server default or install.sh sets it.
        if [[ "$value" =~ ^[A-Za-z]:[\\/] ]]; then echo "Skipped $key: a Windows path" >&2; continue; fi
        [[ "$value" == \#* ]] && value=""      # an empty setting with only a comment behind it
        value="${value%% #*}"
        value="${value%"${value##*[![:space:]]}"}"      # and the spaces before the comment
        value="${value%\"}"        # KEY="value"   # and a comment behind it
        # Not a model faster-whisper can load: it has to be converted first (prefetch.py). large-v3 until then.
        if [[ "$value" == 5roop/* ]]; then echo "Skipped $key: $value needs a conversion" >&2; continue; fi
        [[ -n "$value" ]] || continue
        if [[ -n "${VALUES[$key]:-}" && "${VALUES[$key]}" != "$value" && "$TARGET" -nt "$SOURCE" ]]; then kept+=("$key"); continue; fi
        VALUES["$key"]="$value"
    done
    [[ ${#kept[@]} -eq 0 ]] || echo "Na serveru je kasnije promijenjeno i ostaje: ${kept[*]}. Upiši isto i na Windows laptopu."
fi
missing=()
for key in SMTP_USER SMTP_APP_PASSWORD MAIL_JURE NEBIUS_API_KEY LLM_TEXT_MODEL LLM_VISION_MODEL; do
    [[ -z "${VALUES[$key]:-}" ]] || continue
    if [[ "$CI" -eq 1 ]]; then VALUES["$key"]="ci-test-value"; else missing+=("$key"); fi
done
if [[ ${#missing[@]} -gt 0 ]]; then
    echo "!! U postavkama nedostaje: ${missing[*]}. Na Windows laptopu ponovi dvoklik na tools\\novi_server.cmd, on otvori datoteku u koju se upisuju. Ovdje ništa nije promijenjeno." >&2
    exit 1
fi
# The data folder: from the copied .env, else the one bootstrap was given (CI), else /data.
DATA="${VALUES[DATA_DIR]:-${DATA_DIR:-/data}}"
bind="$(tailscale ip -4 2>/dev/null | head -n1 || true)"
if [[ -z "$bind" ]]; then
    if [[ "$CI" -eq 0 ]] && command -v tailscale >/dev/null 2>&1; then
        echo "Tailscale has no address yet. Run: sudo tailscale up, then this again. Nothing was changed." >&2; exit 1
    fi
    bind=127.0.0.1
fi
# Mom's app and the links in the mails use the name, not the number: a new server takes over the name and nobody has to touch her
# laptop (FACTS T6). Without MagicDNS the number stays.
name="$(tailscale status --json 2>/dev/null | python3 -c 'import json, sys
d = json.load(sys.stdin); print(d["Self"]["DNSName"].rstrip(".") if d.get("CurrentTailnet", {}).get("MagicDNSEnabled") else "")' 2>/dev/null || true)"
VALUES[DATA_DIR]="$DATA"
VALUES[INBOX_BIND]="$bind"
VALUES[INBOX_PORT]="${VALUES[INBOX_PORT]:-8787}"
VALUES[REVIEW_BASE_URL]="http://${name:-$bind}:${VALUES[INBOX_PORT]}"
VALUES[PIPELINE_MODE]="${VALUES[PIPELINE_MODE]:-shadow}"
# Without this line the gate would skip every question about the picture.
VALUES[MAMA_VLM_GATE]="${VALUES[MAMA_VLM_GATE]:-1}"
# Lines Jure may want to fill by hand on the server stand there also when they are empty (POSTAVLJANJE.md, part 1 d)
for key in HEALTHCHECK_URL TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID; do VALUES[$key]="${VALUES[$key]:-}"; done
install -d -m 0700 /etc/mama-pipeline
# The music Jure chose is not in the public repo: he copies it next to the settings as mama-music.mp3.
MUSIC=""
[[ -n "$SOURCE" ]] && MUSIC="$(dirname "$SOURCE")/mama-music.mp3"
if [[ -n "$MUSIC" && -f "$MUSIC" ]]; then
    install -d -m 0755 /opt/mama-pipeline
    install -m 0644 "$MUSIC" /opt/mama-pipeline/music.mp3
    rm -f "$MUSIC"
fi
if [[ -f /opt/mama-pipeline/music.mp3 ]]; then
    VALUES[MAMA_MUSIC]=/opt/mama-pipeline/music.mp3
else
    echo "WARNING: no mama-music.mp3 next to the settings: videos would get the synthetic music Jure rejected" >&2
fi
# The Croatian model that hears mom best (D12) is converted on the Windows laptop and comes along as a folder.
WHISPER=""
[[ -n "$SOURCE" ]] && WHISPER="$(dirname "$SOURCE")/mama-whisper"
if [[ -n "$WHISPER" && -s "$WHISPER/model.bin" ]]; then
    install -d -m 0755 /opt/mama-pipeline/whisper-hr
    cp -r "$WHISPER/." /opt/mama-pipeline/whisper-hr/ && rm -rf "$WHISPER"
    chown -R root:root /opt/mama-pipeline/whisper-hr && chmod -R a+rX /opt/mama-pipeline/whisper-hr
fi
if [[ -s /opt/mama-pipeline/whisper-hr/model.bin ]]; then
    VALUES[WHISPER_MODEL]=/opt/mama-pipeline/whisper-hr
elif [[ -z "${VALUES[WHISPER_MODEL]:-}" && "$CI" -eq 0 ]]; then
    echo "NOTE: no Croatian speech model next to the settings: large-v3 listens, with a few more wrong words (docs/FACTS.md A6)" >&2
fi
# What the pipeline learned on the Windows laptop: corrections, words, cameras. Never over what this server already knows.
LEARNED=""
[[ -n "$SOURCE" ]] && LEARNED="$(dirname "$SOURCE")/mama-learned"
if [[ -n "$LEARNED" && -d "$LEARNED" ]]; then
    install -d -m 0755 "$DATA"
    for f in corrections.jsonl known_words.txt cameras.json; do
        if [[ -f "$LEARNED/$f" && ! -e "$DATA/$f" ]]; then cp "$LEARNED/$f" "$DATA/$f"; echo "Brought along: $f"; fi
        if [[ -e "$DATA/$f" && -n "${SUDO_USER:-}" ]]; then chown "$SUDO_USER" "$DATA/$f"; fi
    done
    rm -rf "$LEARNED"
fi
umask 077
while read -r key; do
    [[ "$key" == "MAMA_ENV" ]] || printf '%s=%s\n' "$key" "${VALUES[$key]}"
done < <(printf '%s\n' "${!VALUES[@]}" | sort) > "$TARGET.new"
# Its time says when a value changed, so nothing new leaves the file alone
if cmp -s "$TARGET.new" "$TARGET"; then rm -f "$TARGET.new"; else sync "$TARGET.new"; mv -f "$TARGET.new" "$TARGET"; fi
chmod 0600 "$TARGET"
# The services and mamactl run as the admin user: the same owner and mode install.sh gives, also when this runs alone.
if [[ -n "${SUDO_USER:-}" && "$SUDO_USER" != root ]] && id "$SUDO_USER" >/dev/null 2>&1; then
    chown root:"$SUDO_USER" "$(dirname "$TARGET")" "$TARGET"
    chmod 0750 "$(dirname "$TARGET")"; chmod 0640 "$TARGET"
fi
systemctl try-restart mama-inbox mama-worker 2>/dev/null || true      # they read these settings only when they start
if [[ -n "$SOURCE" ]]; then rm -f "$SOURCE"; fi
# Not needed to start, but each one missing is something nobody would notice for weeks.
[[ -n "${VALUES[MAIL_MOM]:-}" ]] || echo "NOTE: MAIL_MOM is empty: finished videos reach mom only in her program" >&2
[[ -n "${VALUES[TELEGRAM_BOT_TOKEN]:-}" && -n "${VALUES[TELEGRAM_CHAT_ID]:-}" ]] || echo "NOTE: no Telegram: notices to Jure go by mail" >&2
[[ -n "${VALUES[HEALTHCHECK_URL]:-}" ]] || echo "NOTE: HEALTHCHECK_URL is empty: nobody hears when the whole server is off (healthchecks.io, free)" >&2
printf 'Configured %d settings in %s (names only): ' "${#VALUES[@]}" "$TARGET"
printf '%s ' "${!VALUES[@]}"
printf '\n'
