# New server laptop: from an empty laptop to a running pipeline

The short version for Jure, with mom's laptop too: [POSTAVLJANJE.md](../../POSTAVLJANJE.md). This page has the details.

Used in Block 6.2 on the server host (an old laptop at mom's, or the ProBook). Four parts. You do the things only a person can do (plug in, confirm the disk wipe, type passwords, approve logins on your phone); Hermes does everything else from this repo.

Before you go: Block 6.1 is green on GitHub (the `bootstrap` job). That job proves `bootstrap.sh` turns a fresh Ubuntu 24.04 into the server, so the same script works on the laptop.

| Part | Where | Who | Time |
|---|---|---|---|
| A. USB stick | Berlin, your Windows laptop | you | 20 min |
| B. Ubuntu installs itself | at mom's | you confirm, the installer works | 20 to 30 min |
| C. Logins and secrets | at mom's | you, a few commands | 20 min |
| D. One prompt | at mom's | Hermes; you approve and type your sudo password | 1 to 2 hours |

Facts behind every step, with sources: [FACTS.md](../FACTS.md) rows U1 to U4, H9 to H12 and T4.

## A. USB stick (Berlin, 20 min)

1. Download **Ubuntu Server 24.04 LTS** (the "live server amd64" ISO) from ubuntu.com/download/server.
2. Download **Rufus** from rufus.ie. Make the USB stick (8 GB or more, it will be erased) from the ISO. If Rufus asks ISO or DD mode, choose **ISO mode**, so the stick stays a normal drive you can copy files to.
3. Copy [`server/deploy/autoinstall.yaml`](../../server/deploy/autoinstall.yaml) from this repo to the **root** of the stick, next to the `casper` folder. Do not edit it: it holds no password.

4. Copy `MamaUploader.exe` and `install.ps1` from the latest GitHub release onto the same stick, into a folder `mama-app`. That is what you install on mom's laptop (Zagreb day step 3).

What the file does: Croatian keyboard, Zagreb time zone, wipes the laptop's largest disk and puts Ubuntu on all of it, OpenSSH on, git and curl installed, security updates on. Only name, user and password are asked on screen.

## B. Ubuntu installs itself (at mom's, 20 to 30 min)

1. **Save anything you still want from that laptop first. The whole disk is erased.**
2. Laptop on its charger, network **cable** to the router, every other USB drive unplugged, the stick in.
3. Switch it on and press the boot menu key right away (HP usually F9, Lenovo and Dell usually F12; the start screen names it). Choose the USB stick.
4. Choose "Try or Install Ubuntu Server". When it asks **"Continue with autoinstall? (yes|no)"**, type `yes`. This is the last moment to stop.
5. On the one screen it shows: your name, server name **`video-server`**, user name (for example `jure`), password twice. Write the password into your password manager now.
6. Wait. It reboots by itself. Pull out the stick when the screen goes black.
7. While you are there: if the BIOS setup has an option like "After Power Loss: Power On", turn it on, so the server starts by itself after a power cut.

## C. Logins and secrets, typed by you (20 min)

Everything that needs you at the keyboard happens here, in a normal terminal, so no password, key or login ever passes through Hermes. Log in on the laptop with your user and password, then:

```bash
# 1. The repo (public, no login)
sudo apt update && sudo apt install -y git curl
git clone https://github.com/jurecerkez-code/mama-video-pipeline ~/mama-video-pipeline

# 2. Tailscale: prints a link, you open it on your phone
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# 3. Secrets: take them from the .env you used in Berlin (see "The secrets" below)
sudo ~/mama-video-pipeline/server/deploy/secrets.sh --from ~/mama.env

# 4. Hermes for you (not for mom's videos), connected to Nebius
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --skip-browser
source ~/.bashrc
hermes model
```

### The secrets

They are the same values your Windows laptop has used since Block 0.1, so in Zagreb you copy them instead of typing them. Right before step 3, on your **Windows laptop** (Tailscale on, the server already logged in after step 2):

```powershell
scp $env:LOCALAPPDATA\mama-pipeline\.env <your user>@video-server:mama.env
scp "<the MAMA_MUSIC file from that .env>" <your user>@video-server:mama-music.mp3
```

The music is not in the public repo. Without `mama-music.mp3` the videos would get the synthetic music Jure rejected; `secrets.sh` puts it into `/opt/mama-pipeline/` and says so when it is missing.

`secrets.sh --from ~/mama.env` then takes only the secret lines, sets the server lines itself (data folder, shadow mode, the Tailscale address), writes `/etc/mama-pipeline/.env` (bootstrap then makes it readable by root and your user only), skips Windows paths such as the Whisper model folder, and deletes `mama.env`. It prints the names it filled, never a value. Anything missing it asks for, and you type it without it showing on screen.

| Secret | From | If it ever leaks |
|---|---|---|
| Sender Gmail address and app password | Block 0.1 | delete the app password in the Google account, make a new one |
| Mom's and your mail address | you | not secret, just needed |
| Nebius key, tool calling model, vision model | Block 0.1 | revoke the key in Nebius, make a new one |
| Telegram bot token and your chat id | Block 0.1 | BotFather, revoke token |
| Healthchecks URL (optional) | Block 0.1 | make a new check |

Not in this file, typed by you where asked: your Ubuntu user password (part B), the GitHub and Tailscale logins (approved on your phone), the Nebius key once more in `hermes model` (your own Hermes, step 4), and mom's device token, which the server makes in Zagreb day step 3 (`mamactl device add mama-laptop`) and you paste into `install.ps1` on her laptop.

Hermes' profile `mama` (the one that edits videos) gets only the Nebius key, written by `install.sh` into your user's Hermes settings, and is started without the mail password or the Telegram token in its environment. It runs as your user, the same as the worker, so it is not walled off from your files (ARCHITECTURE section 10).

## D. One prompt (1 to 2 hours, mostly waiting)

Start `hermes` in `~/mama-video-pipeline` and paste this:

```
This laptop is the new server host of my mama video pipeline. Ubuntu
Server 24.04 is installed, the repo is in ~/mama-video-pipeline, Tailscale
is logged in and /etc/mama-pipeline/.env is filled. Never read, print or
copy that .env.

1. Read AGENTS.md, docs/FACTS.md, docs/ARCHITECTURE.md section 11 and
   server/deploy/bootstrap.sh. Tell me in Croatian, in at most 8 short
   lines, what bootstrap.sh will change on this machine.
2. Run sudo server/deploy/bootstrap.sh. When sudo asks for my password,
   let me type it. The script runs a long time: start it in the
   background, check its log every few minutes and tell me where it is.
3. If a step fails, show the last 30 lines of its output, explain the cause
   in one sentence and propose one fix. Do not try random changes.
4. At the end give me the report from bootstrap.sh. It must say "Hermes:
   ready" and "Music: ready"; if not, fix that first. Also the pytest
   result and the mamactl selftest result with the time of every stage.
5. Then list what I must still do by hand, from server/deploy/HANDOVER.md
   section "After the prompt".
```

Hermes asks before commands it treats as dangerous. Read what it wants to run and answer "session" for the install commands, so it does not ask again for each one.

## After the prompt (you, 15 min)

1. Tailscale admin console: tag the machine `video-server`, rename it `video-server`, disable key expiry by hand (tagging does not do it), set the policy ([SETUP section 2](SETUP.md#2-tailscale-15-min)).
2. From Windows: `scp -r ~\golden video-server:golden`. If the report says the Croatian model was not converted (less than 16 GB RAM), copy the one your Windows laptop converted in Block 1.3: `scp -r <its folder from WHISPER_MODEL in your Windows .env> video-server:/tmp/whisper-hr`, then `ssh video-server "sudo server/deploy/install.sh --whisper-from /tmp/whisper-hr"`.
3. `ssh video-server "mamactl selftest"`, then `ssh video-server "sudo reboot"` with the lid closed, wait 3 minutes, `mamactl selftest` again. Both PASS means Block 6.2 is done.
4. **BIOS, once, at the laptop** (decision D20): set "power on after AC loss" (the name differs by vendor: "AC Power Recovery", "Restore on AC Power Loss", "Power On with AC Attach") to on, so the server starts by itself after a power cut. If the BIOS has a battery charge limit, set it to 80 %; `mamactl health` shows whether a limit is active.
5. **Archive disk** (optional, D20): plug the portable disk into the server, then on the server:

   ```bash
   lsblk -f                                         # find it, e.g. sdb1 (check the size, this erases it)
   sudo mkfs.ext4 -L mama-arhiva /dev/sdb1
   sudo mkdir -p /mnt/arhiva
   echo 'LABEL=mama-arhiva /mnt/arhiva ext4 defaults,nofail 0 2' | sudo tee -a /etc/fstab
   sudo mount /mnt/arhiva && sudo touch /mnt/arhiva/.mama-archive && sudo chown -R $USER /mnt/arhiva
   sudo sed -i 's#^ARCHIVE_DIR=.*#ARCHIVE_DIR=/mnt/arhiva#' /etc/mama-pipeline/.env || echo 'ARCHIVE_DIR=/mnt/arhiva' | sudo tee -a /etc/mama-pipeline/.env
   ```

   The daily maintenance copies every final video and its versions there. `nofail` lets the server start without the disk; without the `.mama-archive` marker nothing is copied and you get a Telegram.

The ProBook instead of an old laptop: skip parts A and B (it keeps its Ubuntu and Tailscale) and start at part C.

## Updating the server host later

By itself (decision D20): push a tag `server-v<number>` on GitHub, for example `server-v1.1.0`. Every night at 04:30 the server takes the newest such tag, runs `install.sh` (tests and both services) and, once Block 4.2 exists, `mamactl selftest`. If anything fails it goes back to the version before and tells you on Telegram. By hand, right now:

```bash
ssh video-server "sudo ~/mama-video-pipeline/server/deploy/update.sh"
```

What runs by itself on the server: `systemctl list-timers 'mama-*'` (daily maintenance 03:30, nightly update 04:30, weekly health report Sunday 09:00 on Telegram).
