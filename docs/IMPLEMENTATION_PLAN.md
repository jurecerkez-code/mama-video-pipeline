# Implementation plan

Rules for this plan:
- Work in **blocks**. A block has 1 to 3 tasks and fits one evening. Never start a block before the previous one is done.
- Every block ends with a test you can see. A block is done when its "Done when" check passes **and** every scenario in `features/` tagged with that block passes (decision D11).
- Each phase is useful on its own, so stopping halfway never leaves nothing.
- Deadline that matters: install at mom's during the Christmas trip to Croatia. Phases 0 to 5 before, phase 6 there.

Progress: tick the boxes in this file and commit. `python tools/next.py` reads them and prints the next block. How to do each block: [BUILD_GUIDE.md](BUILD_GUIDE.md). Acceptance criteria per block: [features/](../features/README.md).

## Schedule

18 blocks, about 24 evenings. Today is 30 November 2026; the install window is the Christmas trip.

| Week | Phases | Blocks | Result at the end of the week |
|---|---|---|---|
| 1 to 7 Dec | 0, 1 | 0.1 to 1.3 | ProBook safe and fixed (or MacBook bridge), editor renders old videos on the server |
| 8 to 14 Dec | 2, 3 | 2.1 to 3.2 | AI decides edits as well as you, jobs run and are checked |
| 15 to 21 Dec | 3, 4, 5 | 3.3 to 5.2 | videos arrive by mail, survive reboots, the Windows app works with a USB stick |
| before the trip | 5 | 5.3, 5.4 | real Pocket 3 to mail; remote updates work |
| Christmas trip | 6 | 6.1 | mom does it alone at home |
| January | 7 | 7.1 | auto mode |

If the camera is already at mom's, do Block 5.3 at her place right before 6.1. If the schedule slips, Phase 6 can also happen remotely later: everything in 6.1 except watching her can be done by phone and the remote update path.

## Testing

| Level | What | Where | Runs |
|---|---|---|---|
| Docs | plan, guide, features, contracts, links agree | `tests/test_docs_consistency.py` | every push (GitHub Actions) |
| Unit | each module (upload offsets, hashing, state machine, stage runner, schema mapping) | `tests/unit/` | every push |
| Acceptance | every non manual scenario in `features/` | `tests/acceptance/` (pytest-bdd) | every push where possible; server scenarios that need ffmpeg and Whisper run on the server with `pytest -m server` |
| Golden | 3 old approved videos decided and rendered again | `~/golden/` on the server, report in `~/golden/report.md` | Blocks 2.2 and 7.1, and after any change to the skill or editor |
| Manual | `@manual` scenarios | Jure, logged in BUILD_LOG.md | the block that owns them |

---

## Phase 0: server ready

**Block 0.1 Save the data**
- [ ] `sudo smartctl -a /dev/sda` on the ProBook, note attributes 5, 197, 198, 199
- [ ] Back up all PostgreSQL databases (`pg_dump`), Docker volumes, `~/.hermes`, `~/.honcho`, project folders to an external disk
- [ ] Open one dump to confirm it is readable

Done when: backups exist on the external disk and one restore test worked.

**Block 0.2 Fix the disk**
- [ ] If only attribute 199 is high: reseat the drive, replace the SATA cable or connector
- [ ] If 5, 197 or 198 are above 0: new SSD of the same type, clone with Clonezilla, or clean install and restore
- [ ] Laptop runs 48 hours without new disk errors in `dmesg`

Done when: no new errors for 48 hours. Bridge meanwhile: MacBook (see SETUP section 3b).

## Phase 1: the editor runs headless on the server

**Block 1.1 Install on the server**
- [ ] Clone this repo on the server; install ffmpeg, Inter fonts, Python deps (`server/editor/README.md`)
- [ ] Copy 3 old approved mom videos with their sources to `golden/` on the server (not in git): source clips, script photo or text, delivered final
- [ ] Run `analyze` on golden video 1

Done when: `work/tr.json` and contact sheets exist for golden video 1.

**Block 1.2 Reproduce a known video**
- [ ] Write its `config.json` by hand (from the old chat or by looking at the final)
- [ ] `plan`, then `render`
- [ ] Compare side by side with the delivered final

Done when: the render looks like the approved final.

**Block 1.3 Editor changes** (see `server/editor/README.md`)
- [ ] E1 `max_mb` config key (default 28.5, pipeline uses 17)
- [ ] E2 `WHISPER_MODEL` and `WHISPER_THREADS` from environment
- [ ] E3 `intro.credentials` line under the subtitle (draws nothing when empty)

Done when: golden video 1 renders under 17 MB and looks the same.

## Phase 2: the decide step

**Block 2.1 First decision**
- [ ] `server/pipeline/decide.py`: builds the prompt from `skills/mama-video-auto/SKILL.md` plus job inputs, calls Nebius, validates against `contracts/edit_decision.schema.json`
- [ ] LLM smoke test confirms both model names in `.env` answer (becomes `mamactl test-llm` in Block 3.3)
- [ ] Run decide on golden video 1

Done when: a valid `decision.json` exists and maps to a `config.json` that `plan` accepts.

**Block 2.2 Golden comparison**
- [ ] Run decide on all 3 golden videos
- [ ] Compare title, start, end, fixes with the approved versions; adjust only the skill text, not code
- [ ] Save the comparison in `golden/report.md`

Done when: 3 of 3 decisions are ones you would accept.

## Phase 3: worker, checks, notifications

**Block 3.1 Queue and stages**
- [ ] SQLite queue, stage runner with resume, one job at a time
- [ ] `mamactl status | jobs | show | retry | enqueue`
- [ ] Kill the worker mid render, restart, it continues

Done when: `mamactl enqueue golden/1/package` becomes `out.mp4` without help, even after a forced restart.

**Block 3.2 Checks**
- [ ] Precheck rules and VLM checks (ARCHITECTURE section 7)
- [ ] Postcheck: ffprobe, loudness, lip sync, size
- [ ] Break one golden package on purpose (cut script lines) and see it held

Done when: good packages pass, the broken one is held with a readable reason.

**Block 3.3 Delivery and alerts**
- [ ] SMTP deliver in shadow mode (to Jure), Telegram on done, held, failed
- [ ] Optional Healthchecks ping
- [ ] `mamactl test-mail`, `test-telegram`

Done when: you get the golden video by mail and a Telegram message.

**Block 3.4 Runs by itself**
- [ ] `inbox` and `worker` start on boot and restart after a crash (Docker Compose `restart: unless-stopped`, or systemd on the MacBook bridge)
- [ ] Daily timer: raw package retention and disk space check
- [ ] Reboot the server, log in only over SSH, enqueue a golden package

Done when: after a reboot, with nothing started by hand, a golden package becomes a mail; stopping the worker makes Healthchecks mail you.

## Phase 4: inbox API

**Block 4.1 Upload**
- [ ] FastAPI inbox per ARCHITECTURE section 3, bound to the Tailscale IP
- [ ] Device tokens, finalize with hash receipt, idempotent
- [ ] `client/dev_upload.py` uploads a folder from your Windows laptop; pull the network cable mid upload, plug back, it resumes

Done when: a folder from your Windows laptop becomes a job and a mail, with one forced network drop on the way.

## Phase 5: Windows client

**Block 5.1 Core without UI**
- [ ] Drive detection, copy, verify, state files, pending queue
- [ ] Upload with the same code as `dev_upload.py`, wipe only confirmed hashes
- [ ] Test with a USB stick that has a fake `DCIM` folder

Done when: plugging the stick produces a job and empties the stick's `DCIM` only after the receipt.

**Block 5.2 UI and packaging**
- [ ] tkinter screens from `docs/UX_COPY_HR.md`, keep awake, D1 grouping
- [ ] GitHub Actions builds `MamaUploader.exe`; `install.ps1` with Startup shortcut
- [ ] Install on your Windows laptop, reboot, plug the stick

Done when: after a reboot the app opens by itself and the full flow works on your laptop.

**Block 5.3 Real camera**
- [ ] Pocket 3 with D9 settings, record 2 test clips, plug into your Windows laptop
- [ ] Confirm drive, folder and file names; hard code them; add the E1 picture
- [ ] Full run to a mail

Done when: a real Pocket 3 recording reaches your inbox as a finished video.

**Block 5.4 Remote updates and reports**
- [ ] `/v1/devices/report` and `mamactl devices`; Telegram notice when a client has not reported for 7 days
- [ ] `mamactl client publish` and the client's update check with hash check and fallback
- [ ] Publish a new version from Berlin, restart the client on your laptop, it updates itself

Done when: your Windows laptop updated itself to a new version without you touching it, and `mamactl devices` shows its report.

## Phase 6: install at mom's (Christmas trip)

**Block 6.1 Install at mom's**
- [ ] Tailscale on her laptop, tag `mama-laptop`, key expiry off, ACL check (she cannot reach anything else)
- [ ] Install the client, set camera to D9, test mail from the sender account, mark "not spam" together
- [ ] Watch her do one full run alone, without helping

Done when: she did it alone and the video arrived (in shadow mode it arrives to you).

## Phase 7: shadow to auto

**Block 7.1 Go live**
- [ ] Collect 5 real shadow jobs; fix only the skill text when something is off
- [ ] `mamactl mode auto`
- [ ] Link `skills/mama-pipeline-ops` into Hermes on the server so Alfred can answer "where is mom's video"

Done when: 5 shadow videos in a row needed no change, and mode is `auto`.

---

## v2 backlog (not now)
- Prop tags on the cover (D10)
- Recipe videos: sped up b-roll, notes boxes
- Private link delivery for long videos (D4)
- Move server to a cloud machine
