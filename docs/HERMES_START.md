# Hermes start: Jure's Windows laptop in Berlin

This page is for a coding agent (Hermes, Claude Code, Codex) that Jure starts on his Windows laptop in Berlin, the **build machine**. It says what this machine already has, what was built ahead of the plan, and where the build goes next. After reading it, follow [AGENTS.md](../AGENTS.md) and do the block that `python tools/next.py` prints.

## What Jure pastes into a new Hermes session

Use your normal Hermes profile (the one with the terminal). The profile `mama` is created in Block 2.1 and is only for editing jobs, never for building.

```text
This is my Hermes on my Windows laptop in Berlin, the build machine for the
mama video pipeline. The repo is at C:\Users\jurec\mama-video-pipeline.
1. cd there and run `git pull`.
2. Read docs/HERMES_START.md, then AGENTS.md, and follow them.
3. Run `python tools/next.py`. Tell me in Croatian, in a few lines: where we
   stand, the current block, what I must do myself and what you will do.
4. Then do your part of that block only. Stop and tell me when a step needs
   me (secrets, accounts, the camera, mom). Never print or ask me to paste a
   secret into the chat; I type secrets into the .env myself.
5. When the block's check passes, close it the way AGENTS.md says and stop.
```

Every next evening the same prompt works: the ticked boxes in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) are the memory, not the chat.

## This machine

| What | Where | State on 1 Dec 2026 |
|---|---|---|
| Repo | `C:\Users\jurec\mama-video-pipeline` | cloned with `gh`, Python 3.12.10 |
| Client venv | `client\.venv` | `pip install -r client\requirements.txt` done |
| Server venv | `server\.venv` | `pip install -r server\requirements.txt` done (inbox only; the worker's packages come with Blocks 1.1 and 3.1) |
| Secrets | `%LOCALAPPDATA%\mama-pipeline\.env` | **not yet**: Block 0.1, Jure types it from `.env.example`; leave `DATA_DIR` empty |
| Data | `%LOCALAPPDATA%\mama-pipeline\data` | `queue.sqlite` with device `jure-laptop`; job `01M8RSRD6WNEEYT6JN3KV3R729` in state `received` (the first stick test, two clips) |
| App config | `client\client.toml` | server is the local inbox, device token written by `mamactl device add --client-toml`, never shown |
| App log | `%LOCALAPPDATA%\MamaUploader\mama_uploader.log` | read it first when the window does something odd |
| Copies the app keeps | `%USERPROFILE%\Videos\Nutricentar\<date_time>\` | one folder per send, with `state.json` (`local_ok`, `uploaded`, `confirmed`) |
| Test stick | `D:\` with `DCIM\DJI_001\` (two 15 s cuts of mom's histamin recording and one `.LRF`) | **read only**: never delete, move or write anything on it |
| Old mom videos | `Documents\CODE university\PROJEKTI\suplementi PALO` | the originals; Block 0.2 copies them into `~\golden\`, never moves them |
| Hermes | already installed on Windows | checked again in Block 0.2 |

Start the two parts by hand while building (two PowerShell windows):

```powershell
cd C:\Users\jurec\mama-video-pipeline\server; .venv\Scripts\python mamactl.py dev      # inbox on 127.0.0.1:8787, keep this window open
cd C:\Users\jurec\mama-video-pipeline\client; .venv\Scripts\python -m mama_uploader     # the window opens when the stick is plugged in
```

## Built ahead of the plan (do not redo)

Jure wanted to see mom's side first, so parts of Phases 3, 4 and 5 exist already. They have tests in `tests/` and entries in [BUILD_LOG.md](BUILD_LOG.md). On 4 December the plan was matched to them: finished tasks are ticked, and what is still open is written into the tasks of their blocks.

| Part | Files | Block it belongs to | What is still open in that block |
|---|---|---|---|
| Mom's window (every screen, greeting, text or Word files, drop, Open dialog, moving bar) | `client/ui/`, `client/mama_uploader/ui.py`, `greeting.py`, `files.py` | 5.2 | keep awake; installed exe tested after a reboot with all three kinds |
| Camera detection (Pocket 3 folders, card reader, fake stick in `dev_mode`) | `detect.py`, `mp4.py` | 5.1 | screen E1 needs the real camera (5.3) |
| Copy, verify, upload with resume, receipt check, camera wipe after the receipt | `package.py`, `upload.py`, `wipe.py` | 5.1 | the check with a second stick and `wipe_camera = true`; free space check |
| Packages left on the laptop are sent again at start and every 15 min | `pending.py` | 5.1 | done |
| Inbox: device tokens, resumable upload, finalize with receipt, hand over to `jobs/<id>/package/` | `server/inbox/app.py`, `server/pipeline/db.py`, `server/mamactl.py` | 4.1 | `client/dev_upload.py`; stop and start the inbox in the middle of an upload by hand |
| Versions and review page with a timeline (D16) | `server/pipeline/versions.py`, `review.py`, `server/inbox/review_routes.py`, `review.html`, editor E4 files | 2.2 | use it on the golden videos |
| Exe build and installer | `.github/workflows/client.yml`, `client/install.ps1` | 5.2 | install it on this laptop and reboot |
| Worker (prepare, analyze, candidates, Hermes), states that survive a restart, retries, Telegram on done, checked, held and failed, `mamactl show` and `retry` | `server/pipeline/stages.py`, `notify.py`, `server/mamactl.py` | 3.1 | check and render as worker stages (decision D3), `enqueue` |
| The gate's rules, measurements and vision questions, mail | `server/pipeline/gate.py`, `vision.py` | 3.2, 3.3 | the two step gate of ARCHITECTURE section 7 |

**The camera wipe is off on this laptop.** It follows decision D2 (only files whose hashes are in a server receipt), but only where `client.toml` says `wipe_camera = true`; `install.ps1` sets that on mom's laptop. Never set it while the read only test stick is plugged in.

## Route from here

`python tools/next.py` always decides. In short, the next steps and who does what:

| Step | Block | Jure | Agent |
|---|---|---|---|
| 1 | 0.1 Accounts and keys | his own Gmail with an app password, his Telegram bot and chat id, his Nebius key (decision D14); types them into the `.env` | nothing to build; checks the model names in Nebius' list with him |
| 2 | 0.2 Build machine | approves winget installs | checks ffmpeg, Hermes; copies the old videos into `~\golden\` |
| 3 to 5 | 1.1 to 1.3 Editor | looks at the renders | editor venv, fonts, renders golden video 1 identical, editor changes E2 to E4 and E8 to E12 |
| 6 | 2.1 Hermes decides one video | | the decide stage of decision D3: Hermes decides and ends, the worker renders |
| 7 | 2.2 Hermes learns on 3 old videos | compares titles, cuts and covers | Hermes edits golden 1, 2, 3; only the skill text changes; `golden/report.md` |
| 8 | 2.3 Series and recipe | | |
| 9 to 11 | 3.1 to 3.3 Worker, gate, mail | | check and render in the worker, the two step gate, `resend` and `approve` |

## First milestone: stick to mail

When Block 3.3 is done, this works with nobody touching anything between steps 1 and 4:

1. Inbox running (`mamactl dev`), worker running, app running.
2. Jure plugs in the test stick, the window opens, he picks "Jedan video" and sends.
3. The inbox writes `jobs/<id>/package/` and a `received` job; the worker prepares and analyzes it; Hermes (profile `mama`) edits and renders; `mamactl submit` checks it.
4. The video arrives in Jure's Gmail (shadow mode) and the Telegram bot says done. If the gate holds it, Telegram says why.

Known thing to check on the way: the stick clips are cut from a phone recording stored sideways, like the golden RAWs; the prepare stage must treat them the way the editor already does, not hold them for the wrong format.

## The trigger chain

Each step starts the next by itself, like a workflow in n8n, but in code: the trigger is a state in SQLite or an event on the laptop, and every step is safe to repeat ([ARCHITECTURE section 5](ARCHITECTURE.md#5-job-pipeline)).

| Trigger | Step | Who | Hands over by |
|---|---|---|---|
| a drive with the camera's folders appears | window opens, mom picks the kind and adds text | app (`detect.py`) | she presses Send |
| Send | copy and verify on the laptop, upload, compare the receipt | app (`ui.py`, `upload.py`) | inbox finalize writes `jobs/<id>/package/` and a `received` row |
| no connection at Send | the copy waits on the laptop | app (`pending.py`) | sent again at start and every 15 min |
| row `received` | prepare, analyze, candidates | worker (Block 3.1) | row moves to `edit` |
| row `edit` | Hermes edits and renders | worker starts `hermes chat -p mama --oneshot` | Hermes runs `mamactl submit` |
| submit | gate: rules, image checks, measurements | `mamactl submit` (Block 3.2) | pass: send; first fail: back to Hermes with reasons; second fail: `held` |
| pass | mail (shadow: Jure), Telegram, copy to `finals/` | `mamactl submit` (Block 3.3) | row `done` |
| `held` | Telegram to Jure with the reason | worker | Jure decides (`mamactl retry`) |

Publishing to social networks is not part of this chain yet (IMPLEMENTATION_PLAN, Later).

## Rules on this machine

- One block per session; close it as AGENTS.md says (tick, build log, README status, `pytest -q tests`, commit, push).
- Secrets only in `%LOCALAPPDATA%\mama-pipeline\.env`, typed by Jure. Never print, log or commit them. The Gmail app password opens Jure's whole Google account (decision D14).
- Never delete footage: not on the stick, not in `suplementi PALO`, not in `Videos\Nutricentar`, not in `data\jobs`.
- No camera wipe until Jure says so.
- Profile `mama` sends only through `mamactl submit`; it never gets mail, messaging or web tools.
- Facts about outside tools only from [FACTS.md](FACTS.md); add a row with source and date when one is missing.
- Talk to Jure in Croatian, short, conclusion first, no em or en dashes.
