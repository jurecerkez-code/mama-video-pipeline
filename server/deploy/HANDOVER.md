# Handover: make this machine the server host

Used in Block 6.2 on the real server host (an old laptop at mom's, or the ProBook). The script itself is proven in Block 6.1 by the GitHub Actions job `bootstrap` on a fresh Ubuntu 24.04. Hermes runs the installation; you only type secrets when asked.

## Before you start (you, 10 minutes)

1. Ubuntu Server 24.04 LTS installed (old laptop: from a USB stick, no desktop, OpenSSH on). The ProBook keeps its Ubuntu.
2. Machine on its charger, on the home network (a cable if possible).
3. In a terminal on that machine:

   ```bash
   sudo apt update && sudo apt install -y git gh
   gh auth login
   gh repo clone jurecerkez-code/mama-video-pipeline ~/mama-video-pipeline
   curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
   hermes model                     # your Nebius endpoint and key
   ```

4. Have these ready to type (never paste them into the chat): sender Gmail address and app password, mom's and your mail address, Nebius key and the two model names (tool calling and vision), Telegram bot token and chat id, Healthchecks URL (optional).

## The prompt (start `hermes` in `~/mama-video-pipeline` and paste this)

```
You are setting up this machine as the server host of the mama video
pipeline. Read AGENTS.md, docs/ARCHITECTURE.md section 11 and
server/deploy/bootstrap.sh before doing anything.

1. Tell me in Croatian what bootstrap.sh will change on this machine, then
   run it with sudo. It is idempotent: if a step is already done it skips it.
2. When it asks for a secret, stop and tell me which one; I type it into
   the terminal myself. Never print, store or repeat a secret anywhere else.
3. If a step fails, show me the last 30 lines of its output, explain the
   cause in one sentence and propose the fix. Do not try random changes.
4. At the end give me the report from bootstrap.sh: Ubuntu, Hermes, ffmpeg
   and Tailscale versions, whether the battery limit is active, the
   pytest result and the mamactl e2e result with the time of every stage.
5. Then tell me the three things I must still do by hand: tag this machine
   video-server in the Tailscale admin console, set the policy from
   docs/SETUP.md section 2, and copy the golden set here.
```

## After the prompt (you)

1. Tailscale admin console: tag the machine `video-server`, rename it `video-server`, disable key expiry by hand (tagging does not do it), set the policy ([SETUP section 2](../../docs/SETUP.md#2-tailscale-15-min)).
2. From Windows: `scp -r ~\golden video-server:golden`.
3. `ssh video-server "mamactl e2e"`, then `ssh video-server "sudo reboot"` with the lid closed, wait 3 minutes, `mamactl e2e` again. Both PASS means Block 6.2 is done.

## Updating the server host later

```bash
ssh video-server "cd ~/mama-video-pipeline && git pull && sudo server/deploy/install.sh && mamactl e2e"
```
