# What gets set up where

<img src="images/setup_map.svg" alt="Two sides. At mom's in Croatia, once in Phase 6: her laptop with Tailscale and MamaUploader, the camera settings, her mail with the sender marked not spam, and a card next to the laptop. On Jure's side in Berlin, Phases 0 to 5: the server with repo, secrets, services and the Hermes profile, the accounts, the Tailscale policy, his laptop and his phone. A dashed line between them labelled 8787." width="100%">

Mom never sets anything up herself. You do everything once: your side over the coming weeks, her side in one visit (or one call). Exact commands for every line: [SETUP.md](SETUP.md).

## At mom's: 4 things, 5 with the server, one visit (Blocks 6.2, 6.3)

| # | Thing | What you set | How you know it is right |
|---|---|---|---|
| 1 | **Her laptop** | Tailscale logged in, tagged `mama-laptop`, key expiry off. MamaUploader installed from your USB stick, starts with Windows. At least 50 GB free; on charger, sleep after 30 min. | `ssh video-server "mamactl devices"` shows `mama-laptop` with a fresh report. After a reboot the app icon is in the tray. |
| 2 | **The camera** | 1080p, 9:16, 30 fps, colour normal (not D-Log M, not HLG). microSD formatted in the camera. | A 10 second test clip plays upright on her laptop. |
| 3 | **Her mail** | One test mail from the sender account, marked "not spam", sender added to contacts. | The test mail is in her inbox, not in spam. |
| 4 | **The card** | [MAMA_KARTICA.md](MAMA_KARTICA.md) printed, next to the laptop. | She does a full run alone while you watch (E2E 5). |
| 5 | **Old laptop as the server** (only if D8 chooses it) | Ubuntu Server 24.04, `bootstrap.sh` through [HANDOVER](../server/deploy/HANDOVER.md), on the charger, cable to the router, lid closed, battery limited or removed (Block 6.2). | `ssh video-server "mamactl selftest"` PASS after a reboot. |

Bring with you: USB stick with `MamaUploader.exe` and `install.ps1`, the printed card, the device token (`mamactl device add mama-laptop`).

## Your side: 5 things, over Phases 0 to 6

| # | Thing | What you set | Blocks | How you know it is right |
|---|---|---|---|---|
| 1 | **Server** | first the build machine (Windows, Blocks 0.2 to 5.4, Linux parts in GitHub Actions), then the server host from D8 with `bootstrap.sh` (Blocks 6.1, 6.2): repo, `/etc/mama-pipeline/.env`, services and timers, Hermes profile `mama` with the skill | 0.2 to 6.2 | `mamactl selftest` PASS after a reboot with the lid closed |
| 2 | **Accounts** | sender Gmail with app password; Nebius key and the two model names (tool calling, vision); Telegram bot and chat id; Healthchecks check | 0.1, 3.3 | `mamactl test-mail`, `test-telegram`, `test-llm` |
| 3 | **Tailscale policy** | 2 tags (`video-server`, `mama-laptop`), 1 rule: mom reaches only port 8787; your devices keep full access | 6.2 | the policy preview; your own devices still reach each other |
| 4 | **Your laptop** (Windows) | the build machine: Python, ffmpeg, Hermes, the server code and the app; `client.toml` with your own device token | 0.2 to 5.4 | E2E 2, 3 and 4 pass from it |
| 5 | **Your phone** | Telegram with the bot | 3.3 | the done message from E2E 1 |

## Where every secret lives

| Secret | Where | Never |
|---|---|---|
| Gmail app password, Nebius key, Telegram token, Healthchecks URL | the `.env`: `%LOCALAPPDATA%\mama-pipeline\.env` on Windows, `/etc/mama-pipeline/.env` (owner `root:mama`, mode 640) on the server host | in git, in an agent chat |
| Device tokens | hashed in `queue.sqlite`; the plain token only in each laptop's `client.toml` | in git |
| Tailscale | your Tailscale account | shared with mom |
