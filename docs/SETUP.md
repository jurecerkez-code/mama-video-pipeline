# One time setup

Everything here is done once. After that nothing needs regular care. Secrets go into the `.env` (copy from `.env.example`): `%LOCALAPPDATA%\mama-pipeline\.env` on Windows, `/etc/mama-pipeline/.env` on the server host; never into git.

## 1. Accounts (30 min, from any computer)

- [ ] **Sender Gmail**: while building and in shadow mode, your own Gmail (decision D14); a new address only for this is optional and can replace it later. Turn on 2 Step Verification, create an app password named `mama-pipeline`. Put address and app password in `.env`. The app password opens your whole Google account ([FACTS M3](FACTS.md#mail-tailscale-monitoring)), so the `.env` stays on your laptop, and if the laptop is ever lost you remove the app password in your Google account.
- [ ] **Nebius Token Factory API key** (your existing credits). In the model list, pick one text model with **tool calling** (for example Qwen3.5-397B-A17B) and one **vision** model (for example Qwen2.5-VL-72B-Instruct). Put names in `.env`, run `mamactl test-llm` later. Names change over time; take them from the live model list ([FACTS N1 to N4](FACTS.md#nebius-token-factory)).
- [ ] **GitHub**: Settings, Billing: Actions budget for paid usage is $0, so the private repo can never cost money ([FACTS B6](FACTS.md#build-machine-server-host-ci)).
- [ ] **Telegram**: your existing bot (or a new one from BotFather), get your chat id. Put both in `.env`.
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
- [ ] Use the policy editor's preview: `tag:mama-laptop` reaches `video-server:8787` and nothing else. Your own devices still reach each other as before.
- [ ] Tag the devices in the admin console (Machines, the device, Edit ACL tags): ProBook `tag:video-server`, mom's laptop `tag:mama-laptop` (in Phase 6).
- [ ] **Key expiry off** for both, by hand: Machines, the device, "Disable key expiry". Tagging an already logged in device does **not** turn it off ([FACTS T1](FACTS.md#mail-tailscale-monitoring)). Check afterwards that the device shows no expiry date.
- [ ] Rename the server machine to `video-server` so the client URL never changes: `http://video-server:8787`.

## 3a. Build machine: your Windows laptop (Block 0.2)

- [ ] Python 3.12, ffmpeg, Git, `gh` with winget; the repo; Hermes on Windows with your Nebius key. Exact commands: [BUILD_GUIDE Block 0.2](BUILD_GUIDE.md#block-02-build-machine).
- [ ] `%LOCALAPPDATA%\mama-pipeline\.env` from `.env.example`, filled once in Block 0.1 (accounts and keys); later blocks only read it.
- [ ] Nothing Linux on the laptop: the Linux parts are proven by GitHub Actions (Blocks 3.4 and 6.1).
- [ ] After every merge: double click `tools\update_laptop.cmd`. It pulls the code, installs the editor's packages, the text reader and the graphics, copies the skill into Hermes' profile and says what did not work. Then start the worker again.
- [ ] To see what Hermes does with new rules before they go live: `tools\try_hermes.cmd`. It runs golden 1 through a profile and a folder of its own, mails nobody, and puts the video and a report into `golden\hermes-test\`.
- [ ] Hermes profile `mama` with DeepSeek V4.1 Flash on Nebius for editing and looking (FACTS H15), and the skill `skills/mama-video-auto` (Block 2.1).

## 3b. Server host (Blocks 6.1 and 6.2, decision D8)

Either an old laptop at mom's or the ProBook. Same procedure for both: [server/deploy/HANDOVER.md](../server/deploy/HANDOVER.md).

- [ ] Ubuntu Server 24.04 LTS installed by itself from a USB stick with [autoinstall.yaml](../server/deploy/autoinstall.yaml) (HANDOVER parts A and B), on the charger, on a network cable.
- [ ] `bootstrap.sh` through the handover prompt: Tailscale, laptop as server (lid, no suspend, battery limit where supported), dependencies, Hermes profile `mama`, secrets, services, tests.
- [ ] Tag `video-server` and the policy from section 2.
- [ ] Alfred keeps his own Hermes profile on your machines; link `skills/mama-pipeline-ops` there so you can ask him about mom's videos (Block 7.1).
- [ ] Updates later: `ssh video-server "cd ~/mama-video-pipeline && git pull && sudo server/deploy/install.sh && mamactl selftest"`.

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
