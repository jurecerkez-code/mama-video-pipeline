# One time setup

Everything here is done once. After that nothing needs regular care. Secrets go into `/etc/mama-pipeline/.env` on the server (copy from `.env.example`), never into git.

## 1. Accounts (30 min, from any computer)

- [ ] **Sender Gmail account**, e.g. a new address only for this. Turn on 2 Step Verification, create an app password named `mama-pipeline`. Put address and app password in `.env`.
- [ ] **Nebius Token Factory API key** (your existing credits). In the model list, pick one strong text model and one vision model (for example Qwen2.5-VL-72B-Instruct). Put names in `.env`, run `mamactl test-llm` later.
- [ ] **Telegram**: create a bot with BotFather (or reuse Alfred's token), get your chat id. Put both in `.env`.
- [ ] Optional **Healthchecks.io** check with 10 min period; put the ping URL in `.env`.

## 2. Tailscale (15 min)

Your tailnet today probably uses the default policy, which lets every device reach every other device. Mom's laptop must not get that. The trick: your own devices are `autogroup:member` (logged in as you, untagged); mom's laptop and the server get tags, and tagged devices only get what a rule gives a tag.

- [ ] Admin console, Access controls. Back up the current policy text (copy it into a file) before editing.
- [ ] Replace the catch all rule (`"src": ["*"], "dst": ["*"]`, in `acls` or `grants`) with this, keeping any other rules and sections you already have:

```jsonc
"tagOwners": {
  "tag:video-server": ["autogroup:admin"],
  "tag:mama-laptop":  ["autogroup:admin"]
},
"grants": [
  // you, on all your own devices: everything as before, including the tagged server
  { "src": ["autogroup:member"], "dst": ["*"], "ip": ["*"] },
  // mom's laptop: only the upload port on the server
  { "src": ["tag:mama-laptop"], "dst": ["tag:video-server"], "ip": ["tcp:8787"] }
]
```

- [ ] If you reach the ProBook with **Tailscale SSH** (not plain OpenSSH), add to the `ssh` section: `{ "action": "accept", "src": ["autogroup:member"], "dst": ["tag:video-server"], "users": ["autogroup:nonroot", "root"] }`, because tagging the ProBook changes which SSH rule applies to it.
- [ ] Use the policy editor's preview: `tag:mama-laptop` reaches `video-server:8787` and nothing else. Your MacBook still reaches Honcho on the ProBook.
- [ ] Tag the devices in the admin console (Machines, the device, Edit ACL tags): ProBook `tag:video-server`, mom's laptop `tag:mama-laptop` (in Phase 6).
- [ ] **Key expiry off** for both: tagged devices usually have it off already; check Machines, the device, and choose "Disable key expiry" if it is offered.
- [ ] Rename the server machine to `video-server` so the client URL never changes: `http://video-server:8787`.

## 3a. Server: HP ProBook (target)

```bash
gh repo clone jurecerkez-code/mama-video-pipeline ~/mama-video-pipeline && cd ~/mama-video-pipeline
sudo mkdir -p /etc/mama-pipeline /data && sudo cp .env.example /etc/mama-pipeline/.env && sudo chmod 600 /etc/mama-pipeline/.env
sudoedit /etc/mama-pipeline/.env
cd server && docker compose up -d --build     # once Phase 3 exists (Block 3.4)
mamactl test-mail && mamactl test-telegram && mamactl test-llm
```

- [ ] Hermes skills: `ln -s ~/mama-video-pipeline/skills/mama-pipeline-ops ~/.hermes/skills/` (Block 7.1). The `mama-video-auto` skill is read by the worker from the repo; link it too if you want Hermes to redo decisions by hand.
- [ ] Updates of the server later: `cd ~/mama-video-pipeline && git pull && cd server && docker compose up -d --build`.

- [ ] Lid close must not suspend: `HandleLidSwitch=ignore` in `/etc/systemd/logind.conf` (already the case if it runs closed today).

## 3b. Server bridge: MacBook Pro 13 2019 (only until the ProBook is fixed)

- [ ] Run natively with `uv` (no Docker Desktop, it adds heat). `launchd` agents for `inbox` and `worker`.
- [ ] `.env`: `WHISPER_MODEL=medium`, `WHISPER_THREADS=2`.
- [ ] Prevent sleep while plugged in: `sudo pmset -c sleep 0 disksleep 0`. Keep the lid open, raise the back for airflow.
- [ ] Cap battery charge at 80 % (for example the free app AlDente) because it will sit on the charger.
- [ ] Moving to the ProBook later: copy `/data` and `.env`, move the `video-server` name and tag.

## 4. Mom's laptop (at her place, about 45 min)

- [ ] Windows updates done, at least 50 GB free.
- [ ] Install Tailscale, log in with your account, then in the admin console tag the device `tag:mama-laptop` and check key expiry is off ([section 2](#2-tailscale-15-min)).
- [ ] Bring `MamaUploader.exe` and `install.ps1` on a USB stick (download them from the GitHub release on your laptop; the repository is private, so mom's laptop cannot download them). Run `install.ps1`, paste the device token from `ssh video-server "mamactl device add mama-laptop"`.
- [ ] `ssh video-server "mamactl devices"` shows `mama-laptop` with a fresh report.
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
