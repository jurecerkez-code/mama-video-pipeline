# New server laptop: from an empty laptop to a running pipeline

Used in Block 6.2 on the server host (an old laptop at mom's, or the ProBook). Four parts. You do the things only a person can do (plug in, confirm the disk wipe, type passwords, approve logins on your phone); Hermes does everything else from this repo.

Before you go: Block 6.1 is green on GitHub (the `bootstrap` job). That job proves `bootstrap.sh` turns a fresh Ubuntu 24.04 into the server, so the same script works on the laptop.

| Part | Where | Who | Time |
|---|---|---|---|
| A. USB stick | Berlin, your Windows laptop | you | 20 min |
| B. Ubuntu installs itself | at mom's | you confirm, the installer works | 20 to 30 min |
| C. Hermes on the laptop | at mom's | you, 3 commands | 10 min |
| D. One prompt | at mom's | Hermes, you approve and type secrets | 1 to 2 hours |

Facts behind every step, with sources: [FACTS.md](../../docs/FACTS.md) rows U1 to U4 and H9, H10.

## A. USB stick (Berlin, 20 min)

1. Download **Ubuntu Server 24.04 LTS** (the "live server amd64" ISO) from ubuntu.com/download/server.
2. Download **Rufus** from rufus.ie. Make the USB stick (8 GB or more, it will be erased) from the ISO. If Rufus asks ISO or DD mode, choose **ISO mode**, so the stick stays a normal drive you can copy files to.
3. Copy [`server/deploy/autoinstall.yaml`](autoinstall.yaml) from this repo to the **root** of the stick, next to the `casper` folder. Do not edit it: it holds no password.

What the file does: Croatian keyboard, Zagreb time zone, wipes the laptop's largest disk and puts Ubuntu on all of it, OpenSSH on, git and curl installed, security updates on. Only name, user and password are asked on screen.

## B. Ubuntu installs itself (at mom's, 20 to 30 min)

1. **Save anything you still want from that laptop first. The whole disk is erased.**
2. Laptop on its charger, network **cable** to the router, every other USB drive unplugged, the stick in.
3. Switch it on and press the boot menu key right away (HP usually F9, Lenovo and Dell usually F12; the start screen names it). Choose the USB stick.
4. Choose "Try or Install Ubuntu Server". When it asks **"Continue with autoinstall? (yes|no)"**, type `yes`. This is the last moment to stop.
5. On the one screen it shows: your name, server name **`video-server`**, user name (for example `jure`), password twice. Write the password into your password manager now.
6. Wait. It reboots by itself. Pull out the stick when the screen goes black.
7. While you are there: if the BIOS setup has an option like "After Power Loss: Power On", turn it on, so the server starts by itself after a power cut.

## C. Hermes on the laptop (10 min)

Log in on the laptop with your user and password, then type:

```bash
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --skip-browser
source ~/.bashrc
hermes model                     # choose your Nebius endpoint and paste your Nebius key
```

`--skip-browser` leaves out the browser automation a server never needs.

## D. One prompt (1 to 2 hours, mostly waiting)

Have these ready to type when asked (never paste them into the chat): your sudo password, sender Gmail address and app password, mom's and your mail address, Nebius key and the two model names (tool calling and vision), Telegram bot token and chat id, Healthchecks URL (optional). Keep your phone at hand for two logins (GitHub and Tailscale).

Start `hermes` and paste this:

```
This laptop is the new server host of my mama video pipeline. It has a
fresh Ubuntu Server 24.04 and nothing else. Set it up completely, in this
order, and stop at the first error.

1. Install the GitHub CLI exactly as its official Linux install guide says
   (github.com/cli/cli, docs/install_linux.md, the apt repository for
   Debian and Ubuntu). Run gh auth login with the web device flow and tell
   me the code to enter on my phone. Then clone
   jurecerkez-code/mama-video-pipeline to ~/mama-video-pipeline.
2. Read AGENTS.md, docs/FACTS.md, docs/ARCHITECTURE.md section 11 and
   server/deploy/bootstrap.sh. Tell me in Croatian, in at most 8 short
   lines, what bootstrap.sh will change on this machine.
3. Run server/deploy/bootstrap.sh with sudo. When sudo asks for my
   password, let me type it. When the script asks for a secret, tell me
   which one; I type it into the terminal myself. Never print, store or
   repeat a secret anywhere else. When tailscale up prints a login link,
   show it to me and wait until I have approved it on my phone.
4. If a step fails, show the last 30 lines of its output, explain the cause
   in one sentence and propose one fix. Do not try random changes.
5. At the end give me the report from bootstrap.sh: Ubuntu, Hermes, ffmpeg
   and Tailscale versions, whether the battery limit is active, the pytest
   result and the mamactl e2e result with the time of every stage.
6. Then list what I must still do by hand, from server/deploy/HANDOVER.md
   section "After the prompt".
```

Hermes asks before commands it treats as dangerous. Read what it wants to run and answer "session" for the install commands, so it does not ask again for each one.

## After the prompt (you, 15 min)

1. Tailscale admin console: tag the machine `video-server`, rename it `video-server`, disable key expiry by hand (tagging does not do it), set the policy ([SETUP section 2](../../docs/SETUP.md#2-tailscale-15-min)).
2. From Windows: `scp -r ~\golden video-server:golden`.
3. `ssh video-server "mamactl e2e"`, then `ssh video-server "sudo reboot"` with the lid closed, wait 3 minutes, `mamactl e2e` again. Both PASS means Block 6.2 is done.

The ProBook instead of an old laptop: skip parts A and B (it keeps its Ubuntu) and start at part C.

## Updating the server host later

```bash
ssh video-server "cd ~/mama-video-pipeline && git pull && sudo server/deploy/install.sh && mamactl e2e"
```
