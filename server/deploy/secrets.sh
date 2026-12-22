#!/usr/bin/env bash
# Copy only known pipeline settings. Print key names, never their values.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TARGET=/etc/mama-pipeline/.env
CI=0
if [[ "${1:-}" == "--ci" ]]; then CI=1; shift; fi
if [[ "${1:-}" == "--from" && -n "${2:-}" ]]; then SOURCE="$2"; else SOURCE=""; fi
if [[ "$EUID" -ne 0 ]]; then echo "Run as root: sudo $ROOT/server/deploy/secrets.sh --from ~/mama.env" >&2; exit 1; fi

# These settings are shared with the build machine. Server-only settings are calculated below.
KEYS=(PIPELINE_MODE DATA_DIR WHISPER_MODEL WHISPER_THREADS WHISPER_GLOSSARY MAMA_BATCH_FRAMES MAMA_RENDER_PRESET
      NEBIUS_BASE_URL NEBIUS_API_KEY LLM_TEXT_MODEL LLM_VISION_MODEL
      SMTP_HOST SMTP_PORT SMTP_USER SMTP_APP_PASSWORD MAIL_MOM MAIL_JURE MAX_MAIL_MB
      TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID HEALTHCHECK_URL RAW_RETENTION_DAYS
      MAMA_MIRROR MAMA_GRAPHICS MAMA_VLM_GATE)
value_of() {
    local key="$1" file="$2"
    sed -n "s/^\s*${key}[[:space:]]*=[[:space:]]*//p" "$file" | tail -n1 | sed 's/"$//; s/^"//'
}
filled=0
declare -A VALUES
if [[ -n "$SOURCE" ]]; then
    [[ -f "$SOURCE" ]] || { echo "No source file $SOURCE" >&2; exit 1; }
    for key in "${KEYS[@]}"; do
        value="$(value_of "$key" "$SOURCE")"
        # A Windows path from the build machine (C:\..., for example the converted Whisper model)
        # means nothing on Linux: leave the key out, the server default or install.sh sets it.
        if [[ "$value" =~ ^[A-Za-z]:[\\/] ]]; then echo "Skipped $key: a Windows path" >&2; continue; fi
        [[ "$value" == \#* ]] && value=""      # an empty setting with only a comment behind it
        value="${value%% #*}"
        value="${value%"${value##*[![:space:]]}"}"      # and the spaces before the comment
        # Not a model faster-whisper can load: it has to be converted first (prefetch.py). large-v3 until then.
        if [[ "$value" == 5roop/* ]]; then echo "Skipped $key: $value needs a conversion, using large-v3" >&2; continue; fi
        if [[ -n "$value" ]]; then VALUES["$key"]="$value"; fi
    done
fi
need=(SMTP_USER SMTP_APP_PASSWORD MAIL_JURE NEBIUS_API_KEY LLM_TEXT_MODEL LLM_VISION_MODEL)
for key in "${need[@]}"; do
    if [[ -z "${VALUES[$key]:-}" ]]; then
        if [[ "$CI" -eq 1 ]]; then
            VALUES["$key"]="ci-test-value"
        else
            printf 'Enter %s (not shown): ' "$key" >/dev/tty
            read -rs value </dev/tty
            printf '\n' >/dev/tty
            [[ -n "$value" ]] || { echo "$key cannot be empty" >&2; exit 1; }
            VALUES["$key"]="$value"
        fi
    fi
done
# The data folder: from the copied .env, else the one bootstrap was given (CI), else /data.
DATA="${VALUES[DATA_DIR]:-${DATA_DIR:-/data}}"
bind="$(tailscale ip -4 2>/dev/null | head -n1 || true)"
[[ -n "$bind" ]] || bind=127.0.0.1
VALUES[DATA_DIR]="$DATA"
VALUES[INBOX_BIND]="$bind"
VALUES[INBOX_PORT]="${VALUES[INBOX_PORT]:-8787}"
VALUES[REVIEW_BASE_URL]="http://$bind:${VALUES[INBOX_PORT]}"
VALUES[PIPELINE_MODE]="${VALUES[PIPELINE_MODE]:-shadow}"
# Without this line the gate would skip every question about the picture.
VALUES[MAMA_VLM_GATE]="${VALUES[MAMA_VLM_GATE]:-1}"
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
umask 077
: > "$TARGET"
for key in "${!VALUES[@]}"; do
    [[ "$key" == "MAMA_ENV" ]] && continue
    printf '%s=%s\n' "$key" "${VALUES[$key]}" >> "$TARGET"
done
chmod 0600 "$TARGET"
if [[ -n "$SOURCE" ]]; then rm -f "$SOURCE"; fi
printf 'Configured %d settings in %s (names only): ' "${#VALUES[@]}" "$TARGET"
printf '%s ' "${!VALUES[@]}"
printf '\n'
