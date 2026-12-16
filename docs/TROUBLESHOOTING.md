# Troubleshooting

Start with two commands, they narrow down almost everything:

```bash
python tools/next.py                     # where the build stands
ssh video-server "mamactl status"        # once Phase 3 exists: queue, current job, mode, disk
```

The design side of every failure (why it happens, what the system does) is in [RISKS.md](RISKS.md). This page is what you do.

## Mom says nothing happens when she plugs in the camera

| Check | Fix |
|---|---|
| Did the camera show a choice and did she pick the file transfer option? | Ask her what the camera screen shows. Webcam or Cancel means no drive. Unplug, plug in, pick file transfer |
| Does Windows show a new drive in File Explorer? | No: Device Manager, "Disk drives", uninstall the DJI device, plug in again. Still no: use a microSD card reader |
| Is MamaUploader running (tray icon)? | Restart the laptop; the app starts with Windows. If not: reinstall with `install.ps1` |

## Mom's app misbehaves after installation

| Check | Fix |
|---|---|
| `ssh video-server "mamactl devices"`: last report, version, last errors | the errors usually name the problem |
| Needs a code fix | the agent fixes it, builds a new exe, `mamactl client publish MamaUploader.exe`; her laptop updates at its next start |

## Mom's upload never finishes

| Check | Fix |
|---|---|
| Is her internet working? | The app resumes by itself next time the laptop is on |
| `tailscale status` on her laptop shows `video-server`? | Logged out or key expired: log in again, disable key expiry ([SETUP 2](SETUP.md#2-tailscale-15-min)) |
| Is the server up? | `ssh video-server "mamactl status"`; if not reachable, see "Server down" |

## No mail arrived

| Check | Fix |
|---|---|
| `mamactl jobs --last 5` shows the job? | No job: the upload did not arrive, see above |
| Job `held` or `failed`? | `mamactl show <job>` names the reason; table in [skills/mama-pipeline-ops](../skills/mama-pipeline-ops/SKILL.md) |
| Job `done` but mom has nothing? | Mode `shadow` sends to you only (`mamactl status` shows the mode). Else check her spam folder; `mamactl resend <job> --to mom` |
| `smtp_auth` error | Make a new Gmail app password, put it in `.env`, `mamactl resend <job>` |

## Server down

| Check | Fix |
|---|---|
| Healthchecks mailed you | Is the ProBook on, plugged in, lid ignore setting kept? Reboot it; services start by themselves (Block 3.4) |
| Old laptop at mom's: is it on, on the charger, on the network? | Ask mom to check the plug and the router; the services start by themselves after power returns (BIOS: power on after AC loss, if the laptop has it) |
| Disk errors (`dmesg`) | back up `/data`, run `bootstrap.sh` on another machine ([HANDOVER](../server/deploy/HANDOVER.md)), move the Tailscale name |

Mom's clips are safe while the server is down: they stay on her laptop and on the camera until the server confirms them.

## The video looks wrong

| Symptom | Fix |
|---|---|
| Weak or wrong title, bad cut | Read `hermes.log` in the job folder to see why Hermes chose it; change only `skills/mama-video-auto/SKILL.md`, then `mamactl retry <job> --from edit` |
| Washed out colours | Camera is in D-Log M or HLG: set normal colour ([D9](DECISIONS.md#d9-camera-settings-)) |
| Landscape or black bars | Camera is in 16:9: set 9:16 ([D9](DECISIONS.md#d9-camera-settings-)) |
| Voice too quiet | Mic off or flat battery; the editor normalises loudness but cannot invent a voice |
| Lips out of sync | Postcheck should hold it; if not, report the job id, the agent adds a test |

## The server host is slow or hot

An old laptop can take an hour per video. That is fine for mail. If it gets hot or slower than that: set `WHISPER_MODEL=medium` and `WHISPER_THREADS=2` in `.env`, keep it on a hard surface with air under it, and check `mamactl selftest` timings on Sunday.
