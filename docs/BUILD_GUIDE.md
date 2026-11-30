# Build guide

How to build the pipeline from zero to "mom gets videos by herself", one block at a time. The same 19 steps on one page, with a picture: [ROADMAP.md](ROADMAP.md). Each block says **where** you work, **who** does what, the **prompt** for the agent, the **commands** you run yourself, and the **check** that proves it is done.

The task lists live in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md). This guide is the "how" for each of them. To see where you are right now:

```bash
python tools/next.py
```

---

## How every block works

1. **Find the block:** `python tools/next.py` prints the next unticked block.
2. **Go to the right machine** (the "Where" row). Server blocks: SSH into the ProBook (`ssh laptopzaucenje2` over Tailscale) and start the agent there, so it can run what it builds. Client blocks: your Windows laptop.
3. **Do your part first** if the block has a "You" step (an account, a cable, a camera).
4. **Give the agent the prompt** from the block. Every prompt starts the same way, so the agent reads the rules before it touches anything.
5. **Run the check yourself.** The block is done only when the check passes on your screen and the block's scenarios in [features/](../features/README.md) pass (`tools/next.py` lists them; `[manual]` ones you check by hand). Not when the agent says so.
6. **Close the block:** the agent ticks the boxes in IMPLEMENTATION_PLAN.md, adds one entry to [BUILD_LOG.md](BUILD_LOG.md), commits and pushes.

The base prompt (blocks add one or two lines to it):

```
Read AGENTS.md. Do Block X.Y from docs/IMPLEMENTATION_PLAN.md, following
docs/BUILD_GUIDE.md for that block. Make every scenario tagged @block-X.Y in
features/ pass (pytest-bdd step definitions in tests/acceptance/, except
@manual ones). Stop when its "Done when" test passes, then tell me in
Croatian exactly what to check. Do not start the next block.
```

> [!TIP]
> One block per evening is the pace. Every finished block leaves something that works, so stopping for a week never breaks anything.

> [!IMPORTANT]
> Secrets (app passwords, API keys, tokens) are typed by you into `/etc/mama-pipeline/.env` on the server, never pasted into the agent chat and never committed.

### Where things live

| Name | What it is |
|---|---|
| **ProBook** | HP ProBook, Linux, hostname `laptopzaucenje2`, the server. Tailscale name `video-server` from Block 4.1 |
| **MacBook** | MacBook Pro 13 2019, temporary server only while the ProBook is broken ([SETUP 3b](SETUP.md#3b-server-bridge-macbook-pro-13-2019-only-until-the-probook-is-fixed)) |
| **Windows laptop** | your laptop, builds and tests the client |
| **Mom's laptop** | Windows, in Croatia, gets the client in Phase 6 |
| `~/mama-video-pipeline` | this repo, cloned on the server |
| `/etc/mama-pipeline/.env` | all secrets and settings, mode 600 |
| `/data` | jobs, queue, finished videos |
| `~/golden` | 3 old approved mom videos used as tests, never in git |

---

## Phase 0: Safe, server backed up and fixed

### Block 0.1: Save the data

| | |
|---|---|
| Step | **1 of 19** |
| Where | ProBook terminal |
| Who | You, the agent helps |
| Time | 30 to 60 min |
| You need | an external disk with more free space than the ProBook's data |

The ProBook reported a disk error. Before anything is opened or replaced, everything that exists only on it gets copied off: the Kronike pljačke PostgreSQL database, the Honcho database (Docker), Hermes and Honcho config, projects.

**You:** plug in the external disk, then:

```bash
lsblk -d -o NAME,MODEL,SIZE,TRAN        # sata or nvme?
sudo apt install -y smartmontools
sudo smartctl -a /dev/sda > ~/smart_$(date +%F).txt   # /dev/nvme0n1 if TRAN says nvme
```

**Agent prompt** (add to the base prompt):

```
The external disk is mounted at /media/<you>/<disk>. Back up everything
important to /media/<you>/<disk>/probook-backup/: pg_dump of every PostgreSQL
database (host and Docker, including Honcho), Docker volumes (stop containers
first, restart after), ~/.hermes, ~/.honcho, docker compose files, home
folder projects, and ~/smart_*.txt. Verify each dump can be read and list
what was saved with sizes.
```

**Check**

```bash
ls -lh /media/<you>/<disk>/probook-backup/
head -5 /media/<you>/<disk>/probook-backup/*.sql     # readable SQL, not empty
```

Every database has a `.sql` file of a plausible size, and the agent restored one dump into a throwaway database and counted rows.

### Block 0.2: Fix the disk

| | |
|---|---|
| Step | **2 of 19** |
| Where | ProBook, Makers Lab for the hardware |
| Who | You |
| Time | 1 to 3 hours, plus 48 hours of watching |

Read `~/smart_*.txt`, the table under "SMART Attributes":

| What you see | Meaning | Do |
|---|---|---|
| 5, 197, 198 all `0`, 199 high | cable or connector, disk is fine | reseat the drive and its connector; replace the SATA cable or connector if it still happens |
| 5, 197 or 198 above `0` | the disk itself is wearing out | new SSD of the same type (SATA 2.5" or M.2, check the label) |

New SSD: clone with Clonezilla (old disk in, new disk in a USB enclosure, "device to device", rescue mode on), then swap. If cloning fails on bad sectors: install Ubuntu fresh on the new disk and restore from Block 0.1.

**Check**

```bash
sudo dmesg -T | grep -iE "ata[0-9]|i/o error|link" | tail -20
```

No new errors for 48 hours of normal running.

> [!NOTE]
> While the ProBook is out, Phase 1 to 3 can run on the MacBook ([SETUP 3b](SETUP.md#3b-server-bridge-macbook-pro-13-2019-only-until-the-probook-is-fixed)). Moving later is copying `/data` and `.env`.

---

## Phase 1: Editor, renders on the server

### Block 1.1: Install on the server

| | |
|---|---|
| Step | **3 of 19** |
| Where | ProBook over SSH |
| Who | You copy the golden videos, the agent installs |
| Time | 1 hour |
| You need | 3 old mom videos you already delivered: their source clips, her script (photo or text) and the final mp4 |

**You:**

```bash
sudo apt install -y gh              # if gh is missing
gh auth login                       # once, if gh is not logged in on the ProBook
gh repo clone jurecerkez-code/mama-video-pipeline ~/mama-video-pipeline
mkdir -p ~/golden/1 ~/golden/2 ~/golden/3
```

Copy each old video into its folder from the Windows laptop (PowerShell):

```powershell
scp -r "C:\path\to\old-video-1\*" laptopzaucenje2:~/golden/1/
```

Each `~/golden/N/` has: the source clips, `skripta.txt` (type it from the photo if needed), `final.mp4` (what mom got).

**Agent prompt:**

```
Install the editor dependencies from server/editor/README.md on this machine
(ffmpeg, Inter fonts, Python venv with numpy scipy pillow faster-whisper),
run the editor's model downloads once, then run analyze on ~/golden/1.
```

**Check**

```bash
fc-match "Inter:style=Black"          # must print an Inter file
ls ~/golden/1/work/                   # tr.json, regions.json, sheet_start.png, sheet_end.png
```

### Block 1.2: Reproduce a known video

| | |
|---|---|
| Step | **4 of 19** |
| Where | ProBook over SSH |
| Who | Agent, you judge |
| Time | 1 hour (render about 10 min) |

**Agent prompt:**

```
Write config.json for ~/golden/1 so it reproduces final.mp4 (same title,
subtitle, start, end, card word), run plan and render, then make
~/golden/1/compare.mp4 with the old and new video side by side (ffmpeg hstack).
```

**Check:** copy `compare.mp4` to your laptop (`scp laptopzaucenje2:~/golden/1/compare.mp4 .`) and watch it. Same cuts, captions, banner, music, cover frame.

### Block 1.3: Editor changes

| | |
|---|---|
| Step | **5 of 19** |
| Where | ProBook over SSH |
| Who | Agent |
| Time | 1 to 2 hours |

**Agent prompt:**

```
Implement editor changes E1, E2 and E3 from server/editor/README.md. Render
~/golden/1 before and after and prove the output is unchanged except for the
change itself.
```

**Check**

```bash
ls -lh ~/golden/1/*.mp4               # new render at most 17 MB
```

Watch the new `compare.mp4`: looks the same as before.

---

## Phase 2: Brain, Hermes edits a video

### Block 2.1: Hermes edits one video

| | |
|---|---|
| Step | **6 of 19** |
| Where | ProBook over SSH |
| Who | You choose the model and put the key in `.env`, the agent builds |
| Time | 1 to 2 evenings |

This is the heart of the project: Hermes doing for mom's videos what Claude does today with the `mama-video` skill, started by a script, with nobody typing.

**You:**
1. Create `/etc/mama-pipeline/.env` from `.env.example` ([SETUP 3a](SETUP.md#3a-server-hp-probook-target)) and fill the Nebius lines: `NEBIUS_API_KEY`, `LLM_VISION_MODEL` (a Token Factory model that can see images, for example Qwen2.5-VL-72B-Instruct).

   ```bash
   sudo mkdir -p /etc/mama-pipeline
   sudo cp ~/mama-video-pipeline/.env.example /etc/mama-pipeline/.env
   sudo chmod 600 /etc/mama-pipeline/.env && sudoedit /etc/mama-pipeline/.env
   ```

2. Check that the model really sees images: ask the agent to send `~/golden/1/work/sheet_start.png` to it and describe what it sees.

**Agent prompt:**

```
Create a separate Hermes profile "mama" (own config and memory, not Alfred's)
that uses the Nebius vision model from /etc/mama-pipeline/.env, loads
skills/mama-video-auto from this repo, and has only terminal access in the
job folder. Then build server/pipeline/hermes_edit.py per
docs/ARCHITECTURE.md section 6 and run it on ~/golden/1. Confirm the exact
hermes flags with hermes chat --help and write them into ARCHITECTURE.
```

**Check**

```bash
ls ~/golden/1/                         # decision.json, config.json, out.mp4, hermes.log
less ~/golden/1/hermes.log             # Hermes read the skill, looked at the frames, rendered
```

Watch `out.mp4`. You typed nothing between starting the script and the finished video.

### Block 2.2: Golden comparison

| | |
|---|---|
| Step | **7 of 19** |
| Where | ProBook over SSH |
| Who | Hermes edits, you judge |
| Time | 1 evening |

**Agent prompt:**

```
Run hermes_edit.py on ~/golden/1, 2 and 3 and write ~/golden/report.md: per
video the approved values next to Hermes' (title, subtitle, start, end,
fixes, cover frame) and a side by side compare.mp4. If something is off,
change only skills/mama-video-auto/SKILL.md and run again.
```

**Check:** open `~/golden/report.md` and the three `compare.mp4`. For each video: would you send Hermes' version to mom as it is? 3 of 3.

---

## Phase 3: Factory, jobs run, are checked and sent by themselves

### Block 3.1: Queue and stages

| | |
|---|---|
| Step | **8 of 19** |
| Where | ProBook over SSH |
| Who | Agent |
| Time | 2 evenings |

**Agent prompt:**

```
Build the SQLite queue, the stage runner (prepare, analyze, candidates, then
the Hermes edit stage) and mamactl status, jobs, show, retry, enqueue
(docs/ARCHITECTURE.md sections 4, 5, 12).
```

**Check**

```bash
mamactl enqueue ~/golden/1
mamactl status                        # job moves: prepare, analyze, candidates, edit
```

While Whisper runs, stop the worker with Ctrl+C and start it again: the job continues. Do the same while Hermes renders. At the end `/data/jobs/<id>/out.mp4` exists.

### Block 3.2: The gate

| | |
|---|---|
| Step | **9 of 19** |
| Where | ProBook over SSH |
| Who | Agent |
| Time | 1 to 2 evenings |

The gate is what lets you trust Hermes without watching: Hermes can only send through `mamactl submit`, and submit only sends what passes.

**Agent prompt:**

```
Build mamactl submit and mamactl hold with the gate from
docs/ARCHITECTURE.md section 7, including the one second chance for Hermes.
Then make a broken copy of ~/golden/2 with half of skripta.txt missing from
the recording and show that it gets held with a readable reason.
```

**Check**

```bash
mamactl show <good job>               # every gate check passes
mamactl show <broken job>             # held, reason script_coverage
```

### Block 3.3: Sending and alerts

| | |
|---|---|
| Step | **10 of 19** |
| Where | ProBook over SSH |
| Who | You make the accounts, the agent builds |
| Time | 1 evening |

**You:** [SETUP section 1](SETUP.md#1-accounts-30-min-from-any-computer): sender Gmail with app password, Telegram bot and chat id, optional Healthchecks check. Type them into `/etc/mama-pipeline/.env`. Keep `PIPELINE_MODE=shadow`.

**Agent prompt:**

```
Make a passed mamactl submit send the mail and the Telegram notice, and add
mamactl test-mail, test-telegram, test-llm (docs/ARCHITECTURE.md sections
8, 9).
```

**Check**

```bash
mamactl test-mail && mamactl test-telegram && mamactl test-llm
mamactl enqueue ~/golden/3
```

The video Hermes edited arrives in **your** inbox (shadow mode) and Telegram says it is done.

### Block 3.4: Runs by itself

| | |
|---|---|
| Step | **11 of 19** |
| Where | ProBook over SSH |
| Who | Agent |
| Time | 1 evening |

This is the "set once" block. After it, nothing on the server needs you to start it.

**Agent prompt:**

```
Write server/deploy/ (systemd units, maintenance timer, install.sh) per
docs/ARCHITECTURE.md section 11, add the Healthchecks ping, and install it.
```

**Check**

```bash
sudo reboot
# wait 2 minutes, then from your Windows laptop:
ssh laptopzaucenje2 "mamactl status"     # worker running, started by the system
ssh laptopzaucenje2 "mamactl enqueue ~/golden/1"
```

A mail arrives. Then stop the worker: within about 15 minutes Healthchecks mails you. Start it again:

```bash
sudo systemctl stop mama-worker      # wait for the Healthchecks mail
sudo systemctl start mama-worker
```

---

## Phase 4: Door, uploads and the weekly self test

### Block 4.1: Upload

| | |
|---|---|
| Step | **12 of 19** |
| Where | ProBook, then your Windows laptop |
| Who | You set up Tailscale, the agent builds |
| Time | 1 to 2 evenings |

**You:** [SETUP section 2](SETUP.md#2-tailscale-15-min): tags, the ACL rule, key expiry off, rename the ProBook to `video-server`.

**Agent prompt** (on the ProBook):

```
Build the inbox API from docs/ARCHITECTURE.md section 3, mamactl device add,
and client/dev_upload.py. Create a device token for my Windows laptop.
```

**Check** (on the Windows laptop, with `client\client.toml` holding the server URL `http://video-server:8787` and the token from `mamactl device add jure-laptop`):

```powershell
pip install requests
python client\dev_upload.py C:\path\to\golden-2-clips
```

Halfway through, turn WiFi off for 30 seconds and on again: the upload continues. A job starts on the server and the video arrives by mail.

### Block 4.2: Weekly self test

| | |
|---|---|
| Step | **13 of 19** |
| Where | ProBook over SSH |
| Who | Agent |
| Time | 1 evening |

Why: things break silently (an app password expires, Nebius renames a model, a Hermes update changes a flag). The self test finds it on a Sunday morning, before mom records on Monday.

**Agent prompt:**

```
Build mamactl e2e and the weekly mama-e2e.timer from docs/ARCHITECTURE.md
sections 9 and 12. Self test jobs must only ever mail Jure.
```

**Check**

```bash
mamactl e2e                              # PASS, with the time of every stage
sudo systemctl list-timers mama-e2e.timer
```

Then put a wrong model name in `.env`, run `mamactl e2e` again: FAIL, with a reason that names the model. Put it back.

---

## Phase 5: App, mom's Windows app

### Block 5.1: Core without UI

| | |
|---|---|
| Step | **14 of 19** |
| Where | Windows laptop |
| Who | Agent |
| Time | 2 evenings |
| You need | a USB stick |

**You:** make a fake camera: on the USB stick create `DCIM\DJI_001\` and copy 2 short clips from a golden video into it. Set `dev_mode = true` in `client.toml`, because the real client ignores drives that are not a DJI camera.

**Agent prompt:**

```
Build the client core from client/README.md (detect, package, upload, wipe)
without UI, as a console program. Test it with my USB stick.
```

**Check:** plug the stick in. The console shows copy, verify, upload, receipt. Only after the receipt the clips disappear from the stick. A job runs on the server.

### Block 5.2: UI and packaging

| | |
|---|---|
| Step | **15 of 19** |
| Where | Windows laptop |
| Who | Agent |
| Time | 2 evenings |

**Agent prompt:**

```
Add the tkinter screens from docs/UX_COPY_HR.md, keep awake, D1 grouping,
the GitHub Actions build of MamaUploader.exe and install.ps1.
```

**Check:** install from the GitHub release with `install.ps1`, reboot, plug the stick. Without you starting anything, the window opens, asks for the script, shows "NE VADI KAMERU", then "GOTOVO". Every text matches UX_COPY_HR.md.

### Block 5.3: Real camera

| | |
|---|---|
| Step | **16 of 19** |
| Where | Windows laptop |
| Who | You record, the agent adjusts |
| Time | 1 evening |
| You need | the Pocket 3 with the microSD card |

**You:** set the camera per [decision D9](DECISIONS.md#d9-camera-settings-) (1080p, 9:16, 30 fps, normal colour). Record two clips of 20 seconds talking into the camera. Plug in, choose the file transfer option on the camera screen. Take a photo of that camera screen for screen E1.

**Agent prompt:**

```
The real Pocket 3 is connected. Confirm drive, folder and file names and
sidecar files, hard code them in detect.py, add my photo to screen E1,
and run the full flow.
```

**Check:** a finished video made from your Pocket 3 recording arrives by mail.

### Block 5.4: Remote updates and reports

| | |
|---|---|
| Step | **17 of 19** |
| Where | ProBook over SSH, then your Windows laptop |
| Who | Agent |
| Time | 1 to 2 evenings |

Why: after Christmas you are in Berlin and mom's laptop is in Croatia. A bug in the app must be fixable without a trip, and you must be able to see that her laptop is fine.

**Agent prompt:**

```
Build the device report and the remote client update from
docs/ARCHITECTURE.md section 2 (Report and remote update) and section 3,
with mamactl devices and mamactl client publish.
```

**Check**

```bash
ssh video-server "mamactl devices"        # your laptop: version, pending 0, free disk
```

Change the version number, build a new exe, `mamactl client publish` it, restart the app on your laptop: it comes back as the new version without you copying anything. Then publish a broken exe on purpose: the app falls back to the previous one.

---

## Phase 6: Mom, install at mom's (Christmas trip)

### Block 6.1: Install at mom's

| | |
|---|---|
| Step | **18 of 19** |
| Where | Mom's laptop, in Croatia |
| Who | You |
| Time | 1 hour plus her first try |

Follow [SETUP sections 4 to 6](SETUP.md#4-moms-laptop-at-her-place-about-45-min) as a checklist: Tailscale with `tag:mama-laptop` and key expiry off, client from the release (bring `MamaUploader.exe` and `install.ps1` on a USB stick, the repository is private), camera settings, test mail marked "not spam" together with her.

**Check:** she records a short video and does everything alone while you watch without helping. Write down every moment she hesitates; afterwards the agent fixes those texts in UX_COPY_HR.md. The video arrives in your inbox (still shadow mode).

---

## Phase 7: Live, shadow to auto

### Block 7.1: Go live

| | |
|---|---|
| Step | **19 of 19** |
| Where | anywhere (Telegram, mail, SSH) |
| Who | You |
| Time | the next 5 real videos |

Each real video arrives to you first. If it is good, forward it to mom. If not, tell the agent what was wrong; it changes only `skills/mama-video-auto/SKILL.md`, then `mamactl retry <job> --from edit`.

After 5 videos in a row that needed no change:

```bash
ssh video-server "mamactl mode auto"
ln -s ~/mama-video-pipeline/skills/mama-pipeline-ops ~/.hermes/skills/mama-pipeline-ops   # on the server
```

The link lets Alfred answer "gdje je mamin video" and propose fixes. Check the folder name with `ls ~/.hermes/skills`; if your Hermes keeps skills elsewhere, link it there.

**Check:** the next video goes straight to mom; you get only the Telegram notice.

---

## After go live

Nothing to do. You hear from the pipeline only through Telegram:

| Message | Do |
|---|---|
| done | nothing |
| held, with a reason | `mamactl show <job>`, or ask Alfred (skill `mama-pipeline-ops`); fix, then `retry` or `approve` |
| failed | same as held |
| Healthchecks mail | the server is down; mom's clips wait safely on her laptop until it is back |

Problems and fixes: [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
