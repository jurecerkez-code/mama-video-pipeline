# One time setup

Everything here is done once. After that nothing needs regular care. Secrets go into `/etc/mama-pipeline/.env` on the server (copy from `.env.example`), never into git.

## 1. Accounts (30 min, from any computer)

- [ ] **Sender Gmail account**, e.g. a new address only for this. Turn on 2 Step Verification, create an app password named `mama-pipeline`. Put address and app password in `.env`.
- [ ] **Nebius Token Factory API key** (your existing credits). In the model list, pick one strong text model and one vision model (for example Qwen2.5-VL-72B-Instruct). Put names in `.env`, run `mamactl test-llm` later.
- [ ] **Telegram**: create a bot with BotFather (or reuse Alfred's token), get your chat id. Put both in `.env`.
- [ ] Optional **Healthchecks.io** check with 10 min period; put the ping URL in `.env`.

## 2. Tailscale (15 min)

- [ ] In the admin console ACL, add tags and the rule (adapt to your existing policy):

```jsonc
"tagOwners": {
  "tag:video-server": ["autogroup:admin"],
  "tag:mama-laptop":  ["autogroup:admin"]
},
"grants": [
  { "src": ["tag:mama-laptop"], "dst": ["tag:video-server"], "ip": ["tcp:8787"] }
]
```

- [ ] Make sure no other rule lets `tag:mama-laptop` reach your other machines (check with the ACL preview).
- [ ] After adding each device: **disable key expiry** for it (Machines, the device, "Disable key expiry").
- [ ] Rename the server machine to `video-server` so the client URL never changes: `http://video-server:8787`.

## 3a. Server: HP ProBook (target)

```bash
git clone <this repo> ~/mama-video-pipeline && cd ~/mama-video-pipeline
sudo mkdir -p /etc/mama-pipeline /data && sudo cp .env.example /etc/mama-pipeline/.env && sudo chmod 600 /etc/mama-pipeline/.env
sudoedit /etc/mama-pipeline/.env
sudo tailscale up --advertise-tags=tag:video-server
docker compose up -d            # once phase 3 and 4 exist
mamactl test-mail && mamactl test-telegram && mamactl test-llm
```

- [ ] Lid close must not suspend: `HandleLidSwitch=ignore` in `/etc/systemd/logind.conf` (already the case if it runs closed today).

## 3b. Server bridge: MacBook Pro 13 2019 (only until the ProBook is fixed)

- [ ] Run natively with `uv` (no Docker Desktop, it adds heat). `launchd` agents for `inbox` and `worker`.
- [ ] `.env`: `WHISPER_MODEL=medium`, `WHISPER_THREADS=2`.
- [ ] Prevent sleep while plugged in: `sudo pmset -c sleep 0 disksleep 0`. Keep the lid open, raise the back for airflow.
- [ ] Cap battery charge at 80 % (for example the free app AlDente) because it will sit on the charger.
- [ ] Moving to the ProBook later: copy `/data` and `.env`, move the `video-server` name and tag.

## 4. Mom's laptop (at her place, about 45 min)

- [ ] Windows updates done, at least 50 GB free.
- [ ] Install Tailscale, log in, then `tailscale up --advertise-tags=tag:mama-laptop`; disable key expiry for this device.
- [ ] Run `install.ps1` (from the GitHub release), paste the device token from `mamactl device add mama-laptop`.
- [ ] Reboot, check the app is running in the tray.
- [ ] Power settings: on charger, sleep after 30 min (the app keeps it awake while working).
- [ ] Send a test mail from the sender account to mom; open it with her and mark it "not spam", add the sender to contacts.

## 5. Camera (5 min)

- [ ] Insert the microSD card (format it in the camera, not in Windows).
- [ ] Video: 1080p, 9:16, 30 fps. Colour: normal (not D-Log M, not HLG).
- [ ] Connect to mom's laptop once, choose the file transfer option, confirm Windows shows the drive.
- [ ] Take a photo of the camera's file transfer screen for screen E1.

## 6. Final test with mom
- [ ] She records a 30 s test video alone, plugs in, pastes a short script.
- [ ] You watch, do not help. Note every moment she hesitates and fix the text in `UX_COPY_HR.md`.
