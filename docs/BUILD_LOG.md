# Build log

What was built, in order. One entry per finished block, written by the agent when it closes the block, checked by Jure. Each entry names the commit and the check that proved it, so every step can be traced back.

Conventions: dates are local (Berlin), job ids are as `mamactl jobs` prints them, golden videos are `golden/1` to `golden/3` (not in git; the folder names are the reference).

---

## Template

### YYYY-MM-DD · Block X.Y Title

| | |
|---|---|
| Commit | `abc1234` |
| Machine | ProBook / MacBook / Windows laptop / mom's laptop |
| Check | the command or action from BUILD_GUIDE and what it showed |
| Result | pass |

What changed: _one or two sentences_.

Surprises: _anything that did not go as the guide says; if the guide was wrong, fix the guide in the same commit_.

---

## Entries

### 2026-11-30 · Preparation

| | |
|---|---|
| Commit | first commits on `main` |
| Machine | none |
| Check | `pytest tests/` passes (docs consistent, schemas valid, editor compiles) |
| Result | pass |

What changed: PRD, architecture, implementation plan, build guide, setup guide, decisions, risks, UX texts, JSON contracts, the approved editor copied from the `mama-video` skill, two Hermes skills, Gherkin acceptance criteria tagged per block.

Review pass the same evening found and closed these gaps: no remote update or health report for mom's laptop (new Block 5.4), Tailscale rule that would have let mom's laptop reach the whole tailnet under the default policy, private repo release that mom's laptop could not download, `candidates` needing a provisional config before decide, missing database schema, API error codes, client retry numbers, exact VLM questions, schedule and test strategy.

### 2026-12-01 · Hermes edits, visual guides

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed; figures regenerated and viewed |
| Result | pass |

What changed: Jure decided that Hermes edits and sends mom's videos (D3 rewritten: Hermes edits, code guards through `mamactl submit`). Phases got memorable names (Safe, Editor, Brain, Factory, Door, App, Mom, Live) and steps 1 to 19. New Block 4.2 weekly self test. New pages: ROADMAP, SETUP_MAP, TESTING, MAMA_KARTICA with generated figures. Server runs as systemd services because Hermes lives on the host.

Surprises: none.

### 2026-12-01 · Three kinds, build machine, server host undecided

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed; figures regenerated and viewed |
| Result | pass |

What changed: D1 decided (one video, series, recipe; one session per camera connection; series parts by scripts or transcript). Everything is now built on Jure's Windows laptop in Ubuntu (WSL); the server host (D8, old laptop at mom's or the ProBook) is set up at the end by `bootstrap.sh` through a Hermes handover prompt, rehearsed in a fresh WSL Ubuntu (new Block 6.1). Recipes moved from v2 into Block 2.3. D6 has a draft line from what Jure told about mom. Later phases Publish and Learn added, only if mom wants them. 22 steps.

Surprises: mom's titles could not be found online; the cover line waits for her confirmation.

### 2026-12-01 · Build on Windows, Linux proven in GitHub Actions

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed |
| Result | pass |

What changed: Jure does not want Ubuntu (WSL) on his Windows laptop. The build machine is now Windows directly, where Hermes already runs; server code must run on Windows and Linux (new editor change E7 for fonts). The Linux parts are proven in GitHub Actions on a fresh Ubuntu 24.04: job `server-install` (Block 3.4) and job `bootstrap` (Block 6.1, run twice for idempotency). Reboot and Healthchecks checks move to the real server host (Block 6.2).

Surprises: none.

## 2026-12-01: every outside fact checked against official sources

What changed: new [FACTS.md](FACTS.md) lists every outside fact the build relies on, with its source and date, or the block where it is confirmed on the real device. AGENTS.md now forbids commands and flags from memory. Corrections from the check:
- Hermes runs as `hermes chat -p mama --oneshot -Q --query-file task.md` (since 0.21 a bare `-q` stays open on a terminal).
- Hermes with Nebius: a tool calling main model plus a vision model as `auxiliary.vision`; Hermes sees frames as text descriptions. The gate's own image checks are unchanged.
- A Hermes profile is not a sandbox: on the server host Hermes runs as user `mamaedit`, writes only `/data/jobs`, cannot read the `.env`, and reaches `mamactl submit` and `hold` through one sudo rule. Headless runs deny dangerous commands by default, plus an `approvals.deny` list.
- Tailscale: tagging in the console does not turn off key expiry; done by hand.
- GitHub Actions on a private repo has a monthly allowance: budget $0, heavy jobs only when `server/` changes.
- Battery limit with TLP only where `tlp-stat -b` shows support; HP is not on TLP's list.
- Inter fonts ship in the repo (OFL), so nothing is installed on Windows or Linux (E7).
Still to confirm on real hardware: DJI file names, Pocket 3 USB ids and the file transfer label (Block 5.3).

## 2026-12-01: Croatian transcription must be right

What changed: new decision D12. Captions show every word mom says, so the transcript is checked in four layers: the best model for her voice (large-v3 against two Croatian fine tuned models, measured on 3 golden videos against a transcript Jure corrects by hand, Block 1.3), her script, Hermes proofreading every caption sentence, and a new gate check that rejects any uncertain caption word that is not fixed or confirmed (new optional field `checked_words` in `edit_decision.schema.json`). The DJI Mic 2 from the Creator Combo is tested in Block 5.3. All candidates are free, local and run on CPU.

## 2026-12-01: new server laptop from zero

What changed: [HANDOVER.md](arhiva/HANDOVER.md) now goes from an empty laptop to a running pipeline in four parts: a USB stick made in Berlin with [autoinstall.yaml](../server/deploy/autoinstall.yaml) (Ubuntu Server 24.04 installs itself on the wiped disk after one "yes"; name, user and password typed on screen, so no password in git), three commands for Hermes, and one prompt in which Hermes installs GitHub CLI, clones the repo and runs `bootstrap.sh`. Jure only plugs in, confirms, types passwords and approves two logins on his phone. Facts U1 to U4, H9 and H10 added; a test checks the autoinstall file is valid and holds no password.

## 2026-12-01: transcription models measured on mom's voice

What changed: five free Croatian capable models transcribed 4 of mom's raw recordings ([ASR_BENCHMARK.md](arhiva/ASR_BENCHMARK.md)). The ParlaSpeech HR model won (4.6 % WER) before large-v3 (6.9 %); the two models with the best published scores were the worst on her voice. Every model invented words in silence, so `analyze` gets hallucination guards and the gate a new check. D12, FACTS A2, A6 to A8 and editor change E2 updated. All test files and models were deleted afterwards; nothing was written to Jure's laptop.

## 2026-12-01: reality check of the new laptop guide

What changed: checked against the installer's and Hermes' own source code. The autoinstall file validates against Ubuntu's official schema. One real flaw fixed: a command Hermes runs is not a terminal Jure can type into, and Hermes stops waiting on a command after 600 s. So logins (GitHub, Tailscale) and secrets (new `secrets.sh`) move to part C, typed by Jure in a normal terminal, and `bootstrap.sh` must never wait for input; Hermes runs it in the background. FACTS U1, H10 to H13, T4 updated.

## 2026-12-01: walk through the whole flow for feasibility

What changed: Block 0.1 was "save the ProBook data", but the ProBook is not near Jure and would have blocked step 1. It is now "Accounts and keys" (doable today from Berlin); the ProBook backup moved into Block 6.2 as a note that applies only if D8 picks the ProBook. The golden set now names the real files in `suplementi PALO`: 3 single videos, burnout as the no script case, the fat series parts 1 to 4. No recipe has RAW footage, so mom records one now. Block 1.1 downloads the fonts into the repo instead of installing them. The schedule now says what must happen in Zagreb at Christmas even if the build is not finished. Windows builds of the app run only on version tags.

## 2026-12-01: five modules, each tested alone; Tailscale rehearsed in Berlin

What changed: the build is now five modules (M1 Hermes edits, M2 check and send, M3 upload and app, M4 Tailscale path, M5 server from zero), each with one command that tests it alone, joined only through the contracts ([ROADMAP](arhiva/ROADMAP.md#five-modules-each-tested-alone)). A fake editor (`MAMA_FAKE_EDITOR=1`) stands in for Hermes so the upload, app and Tailscale tests take minutes. New Block 4.3 rehearses the Tailscale path in Berlin with the MacBook playing mom's laptop, so the Zagreb day only does what needs the place and the people (23 steps now). Audit fixes: Linux commands in Windows blocks (systemctl, less, `/data`), `.env.example` (Tailscale bind, transcription model, fake editor), the app goes on the same USB stick as Ubuntu, and every block now has at least one Gherkin scenario (new `07_build_machine.feature`; the test enforces it).

## 2026-12-01: secrets in Zagreb are copied, not retyped

What changed: `secrets.sh --from` takes the secret lines from the `.env` Jure has used in Berlin since Block 0.1 (copied with `scp` over Tailscale), sets the server lines itself and deletes the copy. HANDOVER part C now lists every secret, where it comes from and how to revoke it, and which passwords are typed elsewhere. Hermes' editing profile gets only the Nebius key.

## 2026-12-01: the camera is a gift, prepared in Berlin

What changed: the Pocket 3 arrives to Jure and goes to mom as a gift with the pipeline, so Block 5.3 now starts with what only Jure can do in Berlin: a microSD card (none in the box), one time activation and firmware update through DJI Mimo on his phone, and linking the Mic 2. FACTS D9 to D11.

## 2026-12-01 · Mom's app design (D13), text or files, Later: publish and learn

What changed: the app's look and flow are decided on Jure's design canvas and written down as decision D13 and [client/ui/DESIGN.md](../client/ui/DESIGN.md): nutricentarzg.com's own colours and Google Sans, her logo, "Bok, mama" by the clock with a question of the day, three cards, every text field takes pasted text, a dropped Word file or one chosen in the Windows Open dialog, series texts all at once (Hermes matches them) or linked by her ("Želim sama povezati", new screen E2d), a progress bar that always moves, and "Hvala ti, mama!" with a soft sound. The client moves from tkinter to pywebview (WebView2 is part of Windows 11, pywebview gives dropped file paths and the native dialog: FACTS W1 to W5). The manifest gains `attachments` and `scripts_combined`; the prepare stage turns `.docx` into text with `python-docx`; the skill reads `package/prilozi/*.txt`. Gherkin for the greeting, drop, choose, bad file, combined series and self linking. Later section: publishing and weekly numbers with what each platform allows (FACTS P1 to P5; TikTok cannot post publicly from our own tool).

## 2026-12-01 · Mom's window built ahead, in demo mode

What changed: Jure chose to see mom's app first. The window from decision D13 now exists in `client/`: `ui/index.html`, `app.css`, `app.js` with every screen, Google Sans and her logo bundled, and the Python side (`mama_uploader`) with the greeting rules, the file check (`.docx`, `.txt`), the Open dialog, dropped files with full paths, the manifest builder and a demo sender. `python -m mama_uploader --demo` runs it on Windows with 8 fake clips. Checked: 18 new unit tests (greeting by the clock, question of the day, Croatian counts, file check, manifests valid against the contract for single, combined series, linked series and recipe, the window API without a window, every text in the window present in UX_COPY_HR), and every screen clicked through in a headless browser with a stand in API. Not checked yet, because it needs Windows: the real WebView2 window, drag and drop from Explorer and the Open dialog (Jure, today, with the commands in `client/README.md`). Block 5.2 stays open: it connects this window to Block 5.1 and builds the exe.

## 2026-12-01 · Camera detection (Block 5.1, first part)

What changed: `client/mama_uploader/detect.py` looks at the drives every 2 seconds and takes a drive only when its folders and file names are the Pocket 3's (`DCIM\DJI_001\DJI_<date>_<n>_D.MP4`, FACTS D5, confirmed in Block 5.3), so the camera on its cable and its card in a reader both work and every other drive is ignored; `dev_mode` also takes the fake stick. Clips come in recording order with their length read from the MP4 header (`mp4.py`, no ffmpeg on mom's laptop) and their `.LRF`/`.SRT` sidecars. The app now starts hidden, opens the window fresh when the camera appears, hides it when the camera goes before sending, and hides instead of quitting on X or "U redu". Checked: 16 new unit tests (Pocket 3 layout, card reader, phone, other camera, stick without DCIM, sidecars only, empty file, dev mode, watcher found and gone once, real ffmpeg file, the window getting the clips, the package holding the real hashes) and the page's reset in a headless browser. Not yet: screen E1 (camera on USB but no drive, needs the Pocket 3's USB ids from Block 5.3), copying, verifying, the pending queue and the wipe (rest of 5.1). Jure checks on Windows with a USB stick, steps in `client/README.md`.

## 2026-12-01 · First run on Jure's laptop, start with Windows

What changed: Jure ran the app on his Windows laptop with the test stick (D:, `DCIM\DJI_001` with two 15 s cuts of mom's histamin recording, nothing else on the stick touched). `--check` found it as the camera with both clips and the `.LRF` sidecar; the window opened and the flow ran to "Hvala ti, mama!". Fixed on the way: the watcher started only after the page loaded, and a hidden window does not load its page, so the camera was never looked for; now the watcher starts at once and the window is shown before the page is filled. Added a log file, `--check`, one instance at a time, and `install-dev.ps1`, which starts the app with Windows from the venv until the exe of Block 5.2 exists.

## 2026-12-01 · Real sending, the inbox, the installer

What changed: the inbox from ARCHITECTURE section 3 exists (`server/inbox/app.py`): device tokens (only their hash is stored), packages validated against the manifest contract, HEAD for the offset, PATCH for the next 8 MB, finalize that hashes every file, drops a wrong one so the client sends it again, answers with a receipt and hands the package over as `jobs/<id>/package/` with a `received` job, idempotent. `mamactl dev`, `device add`, `devices`, `jobs`. The client now copies the clips to `Videos\Nutricentar\<date_time>\` and verifies each copy, uploads with resume and retries, compares the receipt with its own hashes, and shows screen E5 when the server cannot be reached. The camera is not wiped yet. `install.ps1` installs the exe the way mom's laptop gets it (Startup, `client.toml`, WebView2 check), and GitHub Actions builds `MamaUploader.exe` (first build by hand: green, and the exe ran `--check`). Texts: 🙏 on the sending screen and "<3" after "Hvala ti, mama!" (Jure). Checked: 6 new tests against a real inbox on a free port (upload and handover, resume after a drop, wrong token, path tricks, a corrupt file sent again, no server, the window sending for real), 69 in all.

## 2026-12-01 · First real send on Jure's laptop

The test stick (two 15 s clips of mom's histamin recording) went from the window through the inbox on 127.0.0.1:8787: health, package, HEAD and PATCH in 8 MB pieces for both clips, finalize 200, window "Hvala ti, mama! <3". On disk: `data\jobs\01M8RSRD6WNEEYT6JN3KV3R729\package\` with both clips (38.4 and 38.3 MB, same sizes as on the stick), `manifest.json` and `skripta.txt`; the receipt in `data\inbox\...\receipt.json`; the laptop copy in `Videos\Nutricentar\`. The earlier try with the inbox stopped showed screen E5 at once and kept the copy. Open: one silent exit of `mamactl dev` and of the app on Jure's laptop that did not happen again with `PYTHONFAULTHANDLER=1`; watch for it. Still to do in Block 4.1: the inbox stopped and started in the middle of an upload by hand, and the mail at the end (needs the worker, Block 3.1).

## 2026-12-01 · Sent again later; Jure's own accounts; Hermes start page

What changed: a package that stayed on the laptop because there was no connection is now sent by itself when the app starts and every 15 minutes (`client/mama_uploader/pending.py`), one upload at a time, so it never races mom's own send; the camera wipe stays off until Jure has seen the whole chain work. Decision D14: Jure's own Gmail (app password), his Telegram bot and his existing Nebius key while building, with the app password risk written down (FACTS M3) and a revisit before auto mode. `.env.example` leaves `DATA_DIR` empty, so the worker uses the same folder where the inbox already keeps its token and jobs. New [HERMES_START.md](arhiva/HERMES_START.md): the prompt Jure pastes into a new Hermes session on his Berlin laptop, the machine's state, what was built ahead of the plan, the route to the first milestone (stick to mail after Block 3.3) and the trigger chain. Checked: 2 new tests (a package left on the laptop is sent later, with its attachment; the resend waits while mom is sending), 74 in all.


## 2026-12-01 · The editor's Hermes profile is an installable distribution (Block 2.1, first task)

What changed: profile `mama` now exists as a Hermes distribution inside the repo, `server/hermes/profile/` (`distribution.yaml`, `config.yaml`, `SOUL.md`, `AGENTS.md`, `skills/mama-video-auto/`, `README.md`), built and installed with `python tools/profile.py`. The script copies the skill in from `skills/mama-video-auto`, writes the two model names from the pipeline `.env`, runs `hermes profile install`, and writes the profile `.env` with the one key it is allowed: `NEBIUS_API_KEY`. The skill keeps one home; the copy in the distribution is generated and never hand-edited. The profile is locked to four toolsets (`terminal`, `file`, `vision`, `skills`) through `platform_toolsets` for both `cli` and `local`, memory is off, and `approvals.deny` blocks delete, upload, ssh, scp, git push, scheduled tasks and process kills. Models were chosen on the live Nebius model list, not remembered: `deepseek-ai/DeepSeek-V4.1-Flash-1017` for editing (a probe returned `finish_reason: tool_calls` with the right arguments) and `nvidia/Nemotron-3.5-Super-VL` as `auxiliary.vision` (3 of 3 probes read a test image; `Qwen/Qwen3-30B-A3B-Instruct-2507` and `Qwen/Qwen3.8-27B` also call tools and are named in the README as the cheaper alternatives). Two traps found only by running it: `agent.disabled_toolsets` subtracts at tool granularity, so listing the composites `debugging`, `coding` or `safe` removes terminal and file and leaves a profile with skills alone; and a desktop session passes `HERMES_SESSION_PLATFORM=local` to its children, so the platform allowlist needs a `local` entry or the profile starts with no tools at all. Checked on this laptop: `hermes -p mama chat -q` ran `echo` through the terminal, read a real frame of golden video 1 with vision ("Žena u prugastoj košulji u ordinaciji, gleda u kameru, preko kadra je tekst OVO NIJE MAMURLUK i zelena traka Histaminska intolerancija"), and refused `rm -f` on that frame with the deny rule while the file stayed on disk. Also installed the editor dependencies into `server/.venv` (`numpy`, `scipy`, `pillow`, `faster-whisper`, `python-docx`) and copied mom's approved videos into `~/golden` (four singles with their scripts, the four part masnoća series, `recipe-1` waiting for her recording). Not yet: `hermes_edit.py` and the run on golden video 1 (rest of Block 2.1), which needs the editor's analyze step from Block 1.1 and the fonts from E7.

## 2026-12-01 · Profile, fixes from its first live run

The first live session in the profile was a question about its own permissions, and it spent a turn running `which mamactl`, then a file search, on the build laptop where `mamactl` does not exist. Correct instinct for the server, waste on the laptop, and the cause was mine: AGENTS.md named a `mamactl` command and a server path as if both were always true. AGENTS.md now says `task.md` is the source of truth for every path (editor, interpreter, `mamactl`), that a missing path means holding the job, and that the Windows laptop is a build and test machine with no `mamactl` and no job folder, where it answers what it was asked and stops. `tools/profile.py` also prunes the bundled skills that `hermes profile install` copies in, so the profile carries exactly one skill and the prompt index stays small. Checked: reinstall keeps `NEBIUS_API_KEY` in the profile `.env`, `skills/` holds only `mama-video-auto`, and `hermes profile list` shows `mama@0.1.0`.

## 2026-12-01 · Editor runs on Windows, worker and gate exist (Blocks 1.1, 3.1, 3.2 partly)

What changed: `server/editor/.venv` (Python 3.12) with numpy, scipy, pillow, faster-whisper and opencv, and the Inter fonts shipped in `server/editor/fonts/` (OFL, license next to them). The editor now works on Windows: `font()` loads the bundled TTFs by path, captions pass `fontsdir` to libass (a Windows drive colon needs two backslashes in the filter), the YuNet model is fetched with `urllib` instead of `curl`, pass 1 writes to `os.devnull`, `max_mb` is a config key, and `WHISPER_MODEL`/`WHISPER_THREADS`/`WHISPER_GLOSSARY` come from the environment. New `server/pipeline/stages.py` (prepare, analyze, candidates, hermes, worker, restart from artifacts), `server/pipeline/gate.py` (schema, script coverage, uncertain and invented words, size, streams, loudness, mail), `mamactl run|status|worker|submit|hold`, and `client/dev_upload.py` to send a folder through the same upload code the app uses.

Checked: golden video 1 end to end on Windows: join, analyze (clean Croatian except "nijema muruk", fixed to "nije mamurluk"), candidates, plan (18 cuts, 87.5 s), render 16.8 MB, cover with the hook under her chin, last second without a reach for the camera, gate returns no reasons. A 238.9 MB folder went from `dev_upload.py` over the Tailscale address `100.76.7.102:8787` to a job in 6 s with a matching receipt. `pytest tests/unit/test_stages.py tests/unit/test_gate.py`: 12 passed.

Surprises: three Windows only breaks that the Linux approved editor never hit: `fc-match` missing, `/dev/null` as a file, and ffmpeg stats lines after the loudnorm JSON which made `rindex("{")` parse the wrong text. A fourth came later: `os.path.join` put a backslash into `drawtext`'s `fontfile`, which crashes ffmpeg on Windows, so that path is written with a forward slash. The mail is still untested: the `.env` has no SMTP user or app password yet, so the gate stops at "checked" instead of sending.

## 2026-12-01 · One job, one Hermes session (rule for every upload)

What changed: the worker starts a new `hermes chat -p mama --oneshot -Q --query-file task.md` process per job and never passes `--continue`, `--resume` or `--session`, so tool limits and context belong to that one video. `stages.hermes` adds `--max-turns 120` and `--run-budget 2700`. The rule is written in the profile itself, `server/hermes/profile/AGENTS.md` (section "Sessions: one job, one session") and `SOUL.md`, and the same text is installed to the profile in Zagreb by `python tools/profile.py`. A unit test fails if the command ever resumes a session or drops the limits.

Checked: `python tools/profile.py` reinstalled the profile and the installed `AGENTS.md` holds the section; `pytest tests` with `PYTHONPATH=` : 86 passed, 1 skipped (the client mutex test, meaningless on Windows).

Surprises: `PYTHONPATH` on this laptop points at the Hermes agent venv, so project tests must run with `PYTHONPATH=` or they import the agent's own `rpds` and fail.

## 2026-12-01 to 03 · Work that went in without a log entry (written on 4 Dec from git log)

| | |
|---|---|
| Commits | `2a6540a` to `d4bacb6` |
| Machine | Windows laptop (Hermes sessions) |
| Check | `pytest -q tests`: 107 passed on 4 Dec |
| Result | pass, with the bugs listed under 4 Dec |

What changed:
- Editor and worker: stage timings in the database (`stage_runs`, `mamactl report`), candidate frames decoded in one ffmpeg pass (`MAMA_BATCH_FRAMES`), render preset `veryfast` (SSIM 0.982 against the old medium render on golden 1), Word attachments turned into text, a provisional `config.json` that the gate refuses.
- Server install: `install.sh`, `bootstrap.sh`, `secrets.sh`, `prefetch.py` and the GitHub Actions job `server-install`.
- Self check: a failed stage keeps its reason, the same content under a new package id is recognised as a duplicate, `notify.py` for Telegram (not yet called by any stage), `tools/smoke_editor.py`.
- Gate: vision questions one image at a time (`vision.py`), a sharper camera reach question (holding food out to the viewer no longer counts), an empty model answer asked again, three times.
- Skill: recipe lessons (notes timeline, hook from her first sentence, assemble shift, recipe text as an attachment), then the skill synced back from the profile that ran it, with `references/` and `scripts/gate_probe.py`.
- Client: the camera wipe after the server had started the job (`/v1/jobs/{id}`).

Surprises: the wipe crashed after a good upload (it got the window's dicts instead of the clips), and the window waited up to 4 minutes for the worker before saying thanks. Both fixed on 4 Dec.

## 2026-12-04 · Review, decision D3 revised, fixes to what exists

| | |
|---|---|
| Commit | branch `fix/catch-up-2026-12-04` |
| Machine | none (cloud review), tests on Linux |
| Check | `pytest -q tests`: 125 passed (107 before, the suite now runs in seconds instead of 4 minutes); the stalled job reproduced before the fix and moving on after it |
| Result | pass |

What changed:
- Decisions (Jure, 4 Dec): D3 revised to "Hermes decides, code renders and guards" (ARCHITECTURE sections 5 to 7, scenarios in `04_edit.feature`); new editor changes E8 to E12 and E4 widened (`server/editor/README.md`); D15 still images to Nebius: 20 per Hermes session, 6 per gate attempt.
- Worker: a stage that was running when the worker stopped is picked up again (before, a job left in `prepare`, `analyze` or `hermes` was never touched again); a gate refusal (`needs_fix`) is no longer overwritten with `edited`, so Hermes' second chance really happens; a session that ends without submit or hold holds the job; `src.mp4` is written under a temporary name; prepare, analyze and candidates are tried twice more with a wait (`attempts`, `next_try_at`, added to an existing `queue.sqlite` by itself).
- Telegram: every move into done, checked, held or failed goes through `notify.transition`; before, no stage called it.
- Hermes: `hermes -p mama chat` (global option first, as checked on 1 Dec), `-s mama-video-auto`, paths in `task.md` with forward slashes for Git Bash, no secret in its environment.
- `mamactl show` and `mamactl retry` (outputs are moved to `retry_<time>/`, nothing is deleted); `submit` without a `decision.json` gives a reason instead of a traceback; a failed SMTP login is `checked`, not a crash.
- Client: the wipe gets the camera's clips, runs right after the receipt (decision D2), deletes confirmed leftovers on the next connection after checking their SHA 256, and only where `client.toml` has `wipe_camera = true` (`install.ps1` sets it for mom). Two texts that were not in UX_COPY_HR are gone. The window no longer waits for the worker.
- Plan matched to reality: finished tasks ticked, open work written into the tasks of its blocks, README status, HERMES_START, FACTS H14.

Surprises: the CLI reference does not list `--run-budget`, which the worker passes; Jure checks `hermes chat --help`.

## 2026-12-05 · Status review; CI green again; versions and the review page (D16)

| | |
|---|---|
| Commits | branches `fix/ci-and-server-config` (PR #3) and `review-timeline` |
| Machine | none (cloud), tests on Linux, the page in headless Chrome at phone and desktop size |
| Check | `pytest -q tests`: 141 passed; both GitHub Actions jobs green on PR #3 |
| Result | pass; the review page still has to be used on a real golden job (Block 2.2) |

What changed:
- [STATUS.md](arhiva/STATUS.md): the state against the plan and against everything Jure asked for on 5 Dec.
- CI red since 3 Dec, fixed: Pillow in Checks; `Server install` pinned to Ubuntu 24.04, scripts executable and called through bash, `install.sh` once, its `run_as` ran the user's name as a command. The server `.env` is now root owned and readable by the admin user's group (640), never by `mamaedit`; the config loader also takes settings from the environment systemd passes in; `secrets.sh` keeps the data folder it was given and skips Windows paths; `test-mail` reports a refused login without a traceback.
- Decision D16 (Jure chose option C): `versions/v<n>/` on every gate pass; editor change E4 writes `work/plan.json` (source intervals and their place in the output) and `work/captions.json` (every word with its output time), render unchanged (smoke render passes); the review page in the inbox with a one time login (`mamactl review-link`), version tabs, a timeline with cuts and words, comments pinned to a second and "Napravi v<n+1>"; the job state `revise`; `task.md` lists each correction with the source second and the words there; the skill section "Jure's corrections"; `mamactl versions`; the Telegram notice on done links to the page when `REVIEW_BASE_URL` is set.
- FACTS P6 (Buffer: media only from a public URL) and P7 (v2: macOS and Linux, days old). Block 5.1 now deletes laptop copies 14 days after the server confirmed them (to build).

Surprises: hard links for versions would have been wrong, because ffmpeg and Hermes rewrite `out.mp4` and `config.json` in place, so a linked version would change with them; versions are real copies.


## 2026-12-07 · Safe improvements: free space check (E6), --run-budget fallback, server retention

| | |
|---|---|
| Commits | branch `improve/safe-fixes-7-dec` |
| Machine | none (cloud), tests on Linux, the E6 screen in headless Chrome at 960 x 640 |
| Check | `pytest -q tests`: 166 passed, no warnings |
| Result | pass; the E6 screen and retention still have to be seen on the build machine |

What changed:
- Block 5.1: the window checks free space before copying (`package.has_room`, clips plus 1 GB) and shows screen E6 from UX_COPY_HR; a disk that fills up during the copy also shows E6 instead of E5. Step definitions for "Laptop disk almost full" (`tests/acceptance/test_send_low_disk.py`).
- Hermes: FACTS H14 checked against the Hermes source on 7 Dec. `--run-budget` exists; the gateway transport client and Hermes versions older than the flag refuse it with exit 2. `stages.hermes` then runs the same job once more without it.
- Block 3.4: `mamactl maintenance [--apply] [--days N]` and `pipeline/retention.py`. Deletes only clip names from the manifest, only for jobs done for more than `RAW_RETENTION_DAYS` (30) days, only with `--apply`; keeps `src.mp4`, `out.mp4`, `versions/`. Step definitions for "Old uploads are cleaned up" (`tests/acceptance/test_old_uploads.py`). The daily timer is not built.
- `tests/conftest.py` registers the feature tags as pytest marks; `install.sh` no longer names `mamactl e2e`.

Not done on purpose: the sudo rule that lets Hermes run `mamactl submit` stays until the worker renders (Block 2.1). Deleting `Videos\Nutricentar` copies after 14 days is in the Block 5.1 task, but AGENTS.md allows deleting footage only on the camera and in server retention, so it waits for Jure's yes.

Surprises: the Hermes user guide says the classic `hermes chat` now runs through the profile's gateway; the worker's command still has to be tried on the installed version (Block 2.1).

Later the same day (Jure: Hermes' edits must be technically the same as Claude's before any work on taste; he sees differences in cuts, zoom and ending, sharpness and captions):
- `tools/compare_golden.py` measures Claude's final against Hermes' video of the same footage: streams, bitrate, loudness, sharpness, visible jumps per minute, air after her last word, the technical keys of both `config.json` and the caption words of both `captions.json`; optional side by side video. Blocks 1.2 and 2.2 now use it. Tests on synthetic video (`tests/unit/test_compare_golden.py`, skipped without ffmpeg).
- `.env.example`: `MAMA_RENDER_PRESET=medium` again (Claude's editor). Jure's own `.env` on the build machine still says `veryfast` until he changes it.
- Found in the code, to measure on the golden videos next: the pipeline renders at 17 MB instead of Claude's 28.5 MB (mail limit, FACTS M2 rechecked), used `veryfast`, sets ParlaSpeech-HR instead of `large-v3` in `.env.example` (D12), and decodes smile candidates in one pass; the skill lets Hermes set `clean_regions: false` on a pre-cut source, which removes the silence cuts and the zoom punches, and rebuild `tr.json` by hand after `assemble` (E9 not built).
- `mamactl maintenance` takes its days from `RAW_RETENTION_DAYS`.
- Decision D4 revised (Jure): attachment cap 25 MB instead of 17 (`MAX_MAIL_MB`, the skill's `max_mb`, the gate's default, scenario 05 "at most 25 MB" on Jure's word, docs). FACTS M2 corrected: the 25 MB message limit does not leave only 18 MB, because smtp.gmail.com advertises `SIZE 35882577` for the encoded message. `gate.send_message` compares the message with the server's SIZE before sending and allows at least 1 Mbit/s for the upload; `mamactl test-mail --attach <mp4>`.

## 2026-12-10 · Claude's lessons from three real videos, decision D6, editor E13 and E14

| | |
|---|---|
| Commits | branch `claude/dec-10-name-tag-booking-card-workflow` |
| Machine | none (Claude's cloud workspace in the chat with Jure); videos rendered there with Claude's copy of the editor |
| Check | `pytest -q tests`: all passed, including `tests/unit/test_editor_overlays.py` |
| Result | docs and skill done; E13 and E14 still need the golden render before and after on the build machine |

What changed:
- D6 decided by Jure on 7 Dec: mom's name tag (Ružica Čerkez, mag. ing. prehrambene tehnologije, nutricionistica, fitoterapeutkinja) lower left after the intro, and a booking card (Konzultacije o prehrani, NARUČI SE, nutricentarzg.com) at the end, on every kind of video; nothing on the cover (E3 dropped).
- Editor E13 (name tag, booking card, `card_top`, `overlays`) and E14 (`join --hflip` for mirrored recordings).
- Hermes skill: the two layers and a section of lessons from the 7 to 10 Dec edits; Claude's full workflow in `skills/mama-video-auto/references/claude-workflow.md`, the step by step log of 10 Dec in `docs/worklogs/`, Claude's skill copy in `docs/claude/`, its helper scripts in `tools/claude_helpers/`.

Surprises: the camera recorded every clip of 9 Dec mirrored; whisper large-v3 on 8 GB is OOM killed above about 4 min of audio even window by window in one process; a whole recipe segment as one region stretches the captions over it.

## 2026-12-12 · Plan of 12 December: decisions D17 to D20, six new blocks, a Now order

| | |
|---|---|
| Commits | branch `plan-dec-12` (on top of PR #6) |
| Machine | none (cloud) |
| Check | `pytest -q tests`: 169 passed |
| Result | plan only; no code changed except `tools/next.py` |

What changed (Jure's choices in chat on 12 Dec):
- D17 two keys: Hermes in two sessions (decide, then verify the finished video with stills into `review.json`), the code measures the whole video into `quality.json`, the mail needs both. Blocks 2.2 and 2.3.
- D18 brand kit with fixed assets (name tag, booking cards, a 2 s outro Jure chose, music beds) checked by hash, and render in layers so a text change costs minutes. Blocks 1.4 and 1.5.
- D19 mom asks for changes by replying to the mail; the hackathon Gmail becomes the pipeline Gmail (replaces D14 before the server reads mail). Block 7.2; Block 0.1 sets the account up.
- D20 the server heals and cleans itself (watchdog, Healthchecks, maintenance timer, disk guard, nightly update with rollback, archive disk). Block 3.5. Mom's laptop copies stay until Jure decides; the 14 day deletion is out of Block 5.1.
- The former Blocks 2.2 and 2.3 are now 2.4 and 2.5; older entries in this log keep the old numbers. 29 blocks.
- `IMPLEMENTATION_PLAN` section **Now** with `Now order: 0.1, 5.4, 3.5, 5.3, 4.3, 6.1`: what cannot be fixed from Berlin after the trip on 22 Dec comes first. `tools/next.py` reads it and picks the first unfinished block of that order.
- `docs/claude/mama-video-SKILL.md` refreshed to the skill's latest version (10 Dec, 16:11): `card_top`, mirror check, long sources in windows, recipes from one long take, batch delivery.

## 2026-12-12 · Block 5.4: reports and the remote update of mom's app

| | |
|---|---|
| Commits | branch `plan-dec-12` (PR #7) |
| Machine | none (cloud), tests on Linux with a real inbox on a free port |
| Check | `pytest -q tests`: 183 passed (11 unit, 3 acceptance new) |
| Result | tasks 1 and 2 of Block 5.4 done; task 3 needs the installed exe on Jure's Windows laptop and a first `client-v*` release |

What changed:
- Server: `/v1/devices/report`, `/v1/client/latest`, `/v1/client/download/{version}` (byte ranges) in `server/inbox/client_routes.py`; `pipeline/clients.py` publishes exes into `/data/client/` (keeps the one before for a fallback), syncs the newest non draft `client-v*` release of the public repo through the GitHub REST API (no `gh` login, FACTS B9) and checks it against the release's `MamaUploader.exe.sha256`; stores reports; finds devices silent for 7 days.
- `mamactl devices [--log]`, `mamactl client publish|sync|status`; `mamactl maintenance --apply` now also sends a Telegram for a silent device and runs `client sync`.
- Client: `mama_uploader/update.py`. Report and update check one minute after start and every hour; download into `update/` with resume, size and SHA 256 checked; switch only while idle (no camera clips, nothing sending, the send lock free): the running exe is renamed to `MamaUploader.old.exe`, the new one put in place, the single instance lock handed over, the new exe started with `--after-update <marker>`; it confirms once it watches for the camera and the old process exits. No confirmation within 60 s: the old exe goes back, the version is remembered as bad, the report says so. From source it only reports.
- GitHub Actions: the release now carries `MamaUploader.exe.sha256`.

Next for Jure: merge PR #7, push the tag `client-v0.1.0` (the first release with the updater), install it with `install.ps1` on the Windows laptop, then follow BUILD_GUIDE 5.4 "Check" with a `client-v0.2.0`.

## 2026-12-12 · Block 3.5: the server heals and cleans itself

| | |
|---|---|
| Commits | branch `plan-dec-12` (PR #7) |
| Machine | none (cloud); GitHub Actions `Server install` on a fresh Ubuntu 24.04 |
| Check | `pytest -q tests`: 190 passed; `Server install` green with the new steps |
| Result | tasks 1 and 3 done and proven in CI; task 2 (watchdog, Healthchecks, weekly report) is built, but a real Telegram and a real Healthchecks mail can only be seen on the server host |

What changed:
- `pipeline/housekeeping.py` and `mamactl maintenance --apply`: render layers of finished jobs after 7 days (out.mp4, versions, src.mp4 and the decisions stay), Hermes logs after 30 days, the disk guard (below `MAMA_GUARD_PCT` 15 % free: every finished job's layers at once and a Telegram), the archive copy onto a disk that carries `.mama-archive` (`ARCHIVE_DIR`).
- The inbox answers `507` below `MAMA_MIN_FREE_GB` (5 GB); the app keeps the clips and sends them later.
- The worker pings `HEALTHCHECK_URL` every 5 minutes from a thread while its loop has come round in the last 3 hours, so a long Hermes session does not look like a dead server.
- `mamactl health [--send]`: free disk, jobs per state, versions, device reports, battery (and its charge limit) and disk health (smartctl). `mamactl notify`. A failing Telegram never stops a command.
- `install.sh`: timers `mama-maintenance` (03:30), `mama-update` (04:30, root), `mama-health` (Sunday 09:00), journald capped at 500 MB, `RuntimeWatchdogSec=60` (active where `/dev/watchdog` exists; the GitHub runner has none), smartmontools.
- `server/deploy/update.sh`: newest `server-v*` tag, `install.sh` as the test (and `mamactl e2e` once it exists), back to the previous commit on failure, Telegram either way; refuses to update a repo with local changes.
- CI proves: timers enabled; an old job's layers cleaned while a fresh one keeps them; the guard cleans the fresh one when forced; a tag with a broken `install.sh` is rolled back with both services still active; a good tag is taken; a second run says up to date.
- HANDOVER: BIOS "power on after AC loss", the archive disk in five commands, updates by tag.

## 2026-12-12 · Lip sync (editor E15) and Jure's music track (E16)

| | |
|---|---|
| Commits | branch `claude/dec-12-lip-sync-music` (on top of `claude/dec-10-name-tag-booking-card-workflow`, PR 6) |
| Machine | none (Claude's cloud workspace in the chat with Jure); the acne video rendered there with Claude's copy of the editor |
| Check | `pytest -q tests`: all passed, including `tests/unit/test_editor_sync.py`; `mama_video.py sync` on the acne video: median 0 ms |
| Result | code and docs done; E15 and E16 still need the golden render before and after on the build machine |

What changed:
- E15: cuts snap to the frame grid and the select keeps exactly `(e-s)*FPS` frames per interval; before, about one frame per cut was lost and the picture ran 0.56 s ahead of the voice after 37 cuts. The voice is advanced 50 ms (`voice_advance`) for the voice chain's delay. New command `sync`.
- E16: the music bed is Jure's chosen track (Leva, Eternity, Pixabay) from `MAMA_MUSIC` (new `.env` key, passed to the editor by `stages.clean_env`), level -24.5 LUFS; `mix_only` re-runs only the final mix.
- Hermes skill: `sync` after every render, `mix_only` for music changes, the music rules. Claude's skill copy in `docs/claude/` updated; step by step log in `docs/worklogs/2026-12-12_claude_acne_lip_sync_music.md`.

Jure does himself: download the track from Pixabay (track 149473) to the build machine and the server host and set `MAMA_MUSIC` in both `.env` files.

## 2026-12-14 · Audit, plan to the trip (D21), Hermes sees pixels

| | |
|---|---|
| Commit | this branch, `claude/plan-14-dec-hermes-native-vision` |
| Machine | Claude cloud workspace; read only access to `%LOCALAPPDATA%\mama-pipeline` and `~\golden` on Jure's laptop |
| Check | `pytest -q tests`: 215 passed, 5 skipped; DeepSeek V4.1 Flash asked the gate's questions on the 13 Dec jobs |
| Result | pass in code; the profile install on the laptop is Jure's step (`python tools/profile.py`) |

What changed: the audit found Hermes judging frames through Nemotron's descriptions because our profile named an explicit `auxiliary.vision`; Hermes' source (`agent/image_routing.py`) forces the text path in that case. DeepSeek V4.1 Flash takes images on Nebius, in a user message and inside a tool result (FACTS H15), so the profile now sets `model.supports_vision: true` and `agent.image_input_mode: native`, and the gate's default model is the same DeepSeek (`max_tokens` 4000, it reasons first). Measured with DeepSeek on the 13 Dec jobs: 20 of 20 gate answers right on the four finished videos; the pizza plate Nemotron had called a reach for the camera is now "showing food"; a box over her eyes caught 3 of 3, a frame while she drinks failed the cover 2 of 2, her reach on the raw pizza tail 3 of 3. Her walking out of the frame on the raw kruh and jetrica tails was missed by the reach question, so a sixth check asks about walking, turning away or leaving the frame: 7 of 9 on the raw tails, 12 of 12 right on finished endings. Second new check: `stale_sheets` refuses sheets older than `out.mp4` (the 13 Dec kruh job was judged on sheets of the raw source from 13:55 while its video was rendered at 16:05; that render predates the `sheets out.mp4` step, later jobs are fine).

Surprises: two of my first negative test images were not negative at all (no reach in that tail, the box sat above her head). DeepSeek was right and the test was wrong; looked at every test image before trusting a miss.

## 2026-12-14 · The installed skill was newer than the repo

| | |
|---|---|
| Commit | branch `claude/skill-drift-back-to-repo` |
| Machine | Jure's Windows laptop, read through the Claude desktop app |
| Check | the installed `%LOCALAPPDATA%\hermes\profiles\mama\skills\mama-video-auto\SKILL.md` (13 Dec 21:47) against `skills/mama-video-auto/SKILL.md` at `244d12b` |
| Result | 7 lines differed; the installed copy matches the editor (E10 speed pieces, E12 sheets of the last 15 s from `out.mp4`, E18 inserts, the calm cover look of `gate.py`) |

What changed: the installed copy was edited in the profile after `profile.py` ran at 21:05 and never came back to the repo, so the next `python tools/profile.py` would have put the stale text (the editor "cannot place an insert yet", sheets "until E12 is built") back into the profile. The installed text is now the repo skill and its profile copy; `golden-set.md` and `claude-workflow.md` lose the same stale E18 lines. On the laptop the profile `config.yaml` was updated by hand to exactly the repo distribution (D21 vision settings) plus Hermes' own `_default_plugins_installed` block, old file in `backups/config.yaml.prije-14-12`; `profile.py` was not run because of this drift. Rule kept: edit the skill in the repo, never the copy.

## 2026-12-14 · Block 2.2 Look before sending, first two tasks

| | |
|---|---|
| Commit | branch `claude/day2-look-before-sending` |
| Machine | Claude cloud workspace; the 13 Dec jobs on Jure's laptop, read only |
| Check | `pytest -q tests`: 217 passed (new `tests/acceptance/test_look_before_sending.py`); DeepSeek on the cards of the four finished 13 Dec videos |
| Result | two of three tasks done; the cut check needs E23 |

What changed: the booking card is judged on a frame of `out.mp4` one second into the card (`gate.card_frame`), not on `preview.png`, which `plan` draws on a source frame; DeepSeek called all four finished cards clear of her face. A refusal now lists the frames it was judged on in the repair session's `task.md`, so the session (which sees pixels since FACTS H15) looks before it changes anything. Distinct images per gate attempt: cover, card, start and end sheets, within D15's 6. Scenarios of Block 2.2 rewritten for D21 (no second Hermes session).

Not built, on purpose: one question over a contact sheet of the frames around every cut (`scdet` finds the cuts and zoom punches in about 30 s per video). On a copy of the srce video with her raw pizza reach spliced in, DeepSeek said "no reach" 3 of 3 times, with two wordings, while the sheet does show her face suddenly close to the lens. A check that misses what it is for would only give false comfort, so the open task is E23: measure her face box before and after every cut in code.

## 2026-12-15 · Natural pauses (editor E19) and captions (E20)

| | |
|---|---|
| Commit | branch `claude/e19-natural-pauses` |
| Machine | Claude cloud workspace; read only access to `~\golden` on Jure's laptop |
| Check | golden video 1 rendered with the old and the new cut: 18 cuts and 87.2 s against 3 cuts and 93.7 s; `sync` median 5 ms and 10 ms; both -14.2 LUFS; `pytest -q tests` |
| Result | measured; Jure judges the rhythm by ear |

What changed: Jure hears Hermes' videos as too fast, with cuts where none belong. The cutter turned every pause over 0.35 s into 0.23 s, the same inside a sentence, after a comma and after a full stop, and 8 of the 18 cuts on golden video 1 saved 0.27 s or less, one of them in the middle of "To je tvar koja se prirodno nalazi". The editor now reads the punctuation (E19). The skill and the references lose the 0.23 s rule and the rule that length lands within 2 s of the reference, because the references were cut the old way.

Not tested yet: a recipe, a series, srce and akne with the new cut. `"pace": "tight"` in `config.json` brings the old cut back for one video. On the laptop: `python tools/profile.py` after the merge, so the installed skill matches.

## 2026-12-16 · A server that keeps itself right, graphics, the mirror check (D22; Blocks 3.5, 4.2; E11, E21, E22)

| | |
|---|---|
| Commit | branch `claude/self-running-system`, which also holds `claude/day2-look-before-sending` and `claude/e19-natural-pauses` |
| Machine | Claude cloud workspace; raw golden 1 and 4 copied from Jure's laptop (read only); GitHub Actions |
| Check | `pytest -q tests`; `Server install` green on a fresh Ubuntu 24.04, with graphics drawn and the text reader loaded there; golden 1 and golden 4 rendered whole, `sync` median 10 ms for both, -14.2 LUFS |
| Result | pass in code and on two recordings; Hermes himself, the mail and the self test video still have to run on Jure's machines ([FEASIBILITY.md](arhiva/FEASIBILITY.md)) |

What changed: pauses, captions and look before sending from the two open branches; HyperFrames graphics from five templates; a mirrored recording is turned back in `prepare`; OpenCV zoom; `mamactl selftest` and `correction`; retention that waits for the finished video and the archive; one click update for the laptop.

Wrong in the code before, found while reading it for this:
- the nightly update called `mamactl e2e` without the folder it needs, so every update would have been rolled back
- in `auto` mode the self test would have mailed its video to mom
- the self test and the worker could take the same job at the same time
- after an update the services kept running the old code, and the inbox, which ends itself when its code changes, would not have come back
- the joined recording and everything of held and failed jobs was never deleted
- maintenance deleted before it archived

Surprises: the two approved videos histamin and burnout went out mirrored; nobody saw that the diploma and the shirt read backwards. On the first render of golden 4 a list of symptoms had green check marks, as if insomnia were good: lists without drawings carry numbers now. RapidOCR would have overwritten the headless OpenCV, so it is installed without its dependencies.

Later the same day: Jure liked the pace and called the list animation clunky. Looked at frame by frame: the outline of a drawing came half a second after its colour and then all at once, the card came after its caption because whisper's raw times were used, her shirt showed through it, and the first card stood alone in a corner. All four are gone (`server/graphics/MOTION.md`). New `tools/try_hermes.cmd`: one recording through Hermes next to the running pipeline.

## 2026-12-16 · First Hermes session with the new rules, on Jure's laptop (`tools/try_hermes.py`)

| | |
|---|---|
| Recording | golden 1, histamin, 98 s |
| Result | Hermes (DeepSeek V4.1 Flash) decided alone: title "MOŽDA NIJE MAMURLUK", one corrected word, no kept pauses beyond the new rule, 3 cuts, 94.4 s, the same three places for graphics that Claude had picked; nothing refused |
| Times on the laptop | join and mirror check 215 s, transcript 427 s, face candidates 224 s, Hermes 1875 s |

Found by it: the editor left the text encoding to Windows. Its transcript was cp1250, Hermes noticed and rewrote it as UTF-8, and the render then read his UTF-8 as cp1250: "OTEżANO" in the captions, a broken cover. Everything opens as UTF-8 now, child processes get `PYTHONUTF8=1`, and `tests/unit/test_encoding.py` fails on any text file that leaves it to the system. Linux was never affected. The gate let that video through (its vision questions do not read the letters), so the editor itself now stops when a title or a word has broken letters. The second graphic was left out for the same reason: its text had grown past 58 characters.

## 2026-12-21 · Graphics wherever she lists or counts, no broken letter can go out, E23 (Blocks 2.1, 2.2; E22, E23, E24)

| | |
|---|---|
| Asked by | Jure: Hermes' videos lack the small drawings Claude puts in (wine, fish, steps, clocks); a video with "MOĹ˝DA" in the title must never go out |
| Found | The Hermes test of 16 Dec did draw two of its three graphics; the third, and the title, the tip and the captions, broke on the cp1250 bug of PR #15 ("MOĹ˝DA", and "SVJEżE" after a read as cp1250, upper case and a write as cp1250). The baby test was never run (no `golden/bebe/rezultat`) |
| Built on | `claude/windows-utf8` (PR #15) |
| Check | `pytest -q tests`: 330 passed; Hermes' histamin config planned and rendered again with this branch: three graphics drawn, title, captions and tip in correct Croatian; `cuts` on its 3 cuts: none wrong, about 40 s |

What changed:
- **Places for graphics (E22).** `server/graphics/hints.py` finds in the transcript where she lists things, counts steps, says a number, warns or gives advice; the analyze stage writes `work/graphics_hints.json` and `task.md` lists them under "Places for graphics". The skill makes graphics a step: every place gets a graphic or a sentence in `notes_for_jure`. On histamin it finds the food list, the symptom list, the warning, the fresh food list and "zapamtite".
- **Template `steps`** (one step at a time, KORAK 1/3) and drawings `clock`, `moon`, `baby`, `capsule`, `bottle` for videos like the baby one. Contract `edit_decision.schema.json`: `steps` added to the graphic kinds (Jure: "želim grafike u videima").
- **Jure's mail** says which graphics were drawn, which were left out and why, how many places the code found, and Hermes' `notes_for_jure`. Mom's mail never carries this.
- **Broken letters (E24).** The editor knows every sign č, ć, đ, š and ž turn into through a wrong encoding and back, reads `work/subs.ass` back after writing it and stops; a graphic with such letters is left out; the gate refuses title, subtitle, intro, notes and captions with them before any mail.
- **E23.** `cuts config.json` measures her face before and after every cut; the render stage runs it and the gate refuses a cut where the face is missing, jumps in size or leaves its place. It finds a lean or a hand over her face, not an arm reaching past her.
- **Skill.** Graphics are part of step 4, `plan` and `cuts` are part of steps 7 and 8; the chat only render and submit details moved to `references/chat-render.md`, the lessons to `references/lessons.md`.
- **Pace, measured, not changed.** Hermes' histamin cut runs 1.92 words per second over 94.4 s, inside the approved range (srce 1.80, akne 2.19); E19 stays until Jure marks concrete places on the review page.
- **Plan and status** ticked to reality: Block 5.3 "full run to a mail" unticked (no mail has gone out), E23 and Block 6.1 ticked, STATUS.md marked out of date.

## 2026-12-21 · Clean voice by measurement, music full from the first second, the gate hears both (E25, E26)

| | |
|---|---|
| Asked by | Jure, after Hermes' baby video of 21 Dec: a strange noise under her voice that he did not hear in earlier videos, and the music starts late, so the first 5 or 6 seconds are her voice and the noise alone. Fix it in the system, not as a line in the skill |
| Found | Not a Hermes decision: one fixed voice chain for every recording. The baby recording is 9 dB quieter than histamin (-39 against -30.5 LUFS), so the -14 LUFS step lifts its room (a 150 to 500 Hz hum at -62 dB) by 25 dB; afftdn with nr=10 barely touches that band. Pauses ended 21 dB under her voice, histamin 29. The music: Leva, Eternity's first 6 s are 8 to 10 dB under its body, and the ducking under her voice takes the rest; the editor only cut digital silence. Nothing measured either: the gate checked only the overall loudness |
| Check | `pytest -q tests`: all pass, `tests/unit/test_audio_clean.py` new. Hermes' baby config of 21 Dec rendered again: strong cleaning chosen (SNR 25 dB), pauses 45 dB under her voice, music from about 6 s of the track |

What changed:
- **E25 voice cleaning by measurement** (editor): RNNoise + afftdn + a gate for a quiet recording, afftdn + the gate for a clear one; `work/audio.json` keeps the numbers.
- **E26 music start** (editor): the track starts where it is full.
- **Gate**: `audio_reasons` holds a video whose pauses lie less than 28 dB under her voice, or whose music starts more than 4 dB under its body.
- Not in the skill: Hermes decides nothing about sound.


## 2026-12-22 · "Moji videi": mom changes a finished video in her own app, soft dark mode (Block 7.2, D23, E27)

| | |
|---|---|
| Asked by | Jure: the review page does not open for her (Tailscale is not set up and the link lives in a mail). He wants an editor in the app she already has: a timeline where she picks title, captions, sound, graphics or a sentence to cut, a change that carries its second, a general box; it must know where the title and the end are, so it does not ask about the title at the end; plus a soft dark mode that is accessible |
| Built | `pipeline/timeline.py` (the map of a version from files the editor already writes), `server/inbox/videos_routes.py` (device token, a device sees only its own jobs), `pipeline/changes.py` (code makes title, captions, sound and removals; Hermes gets cuts, graphic text, card and general notes), worker state `rerender` (fast mix, gate, version, mail), restore; in the app `videos.py`, the fourth card, the "Moji videi" desktop shortcut (`--videos`), screens E7 and E8 (`videos.js`), soft dark and access |
| Check | `pytest -q tests`: all pass; new `test_moji_videi.py`, `test_client_videos.py`, `test_client_ui.py` (headless Chrome, light and dark). End to end on the baby video: a local inbox with it as v1, her app's real Python side behind the page, "Beba koja spava cijelu noć" and "Glazba je preglasna" sent from the screen; the worker took `rerender`, made only the final mix, the gate passed, v2 saved: the title changed, the music in her pauses exactly 3.0 dB lower, her voice 0.0 dB different, lip sync 0 ms, 0 wrong cuts. "Vrati ovu" on v1 saved v3 byte for byte equal to v1 |

Found on the way and fixed:
- The light `--ink-2` was 4.4:1 on `--paper-2` (under AA): now `#5a675e`. The light timeline colours were under 3:1 on the track: darker now. A test keeps both themes at AA.
- A title longer than 40 letters would have failed the gate (decision schema): her screen counts down from 40 and the server refuses longer ones in her words.
- Restoring an older version with other cuts would have mixed its captions over layers cut for the newer one: restore removes the stale layers, so the next change renders in full.
- A general note was listed to Hermes at 0:00 with the first sentence's words: it is now "whole video".
- Versions made by code say `by: code`; the older versions list shows her own changes as the note.

## 2026-12-22 · The finished video comes back to her app (Block 7.2, D24, E28)

| | |
|---|---|
| Asked by | Jure: mom plugs the camera in and the video gets made, nobody asks her anything in between. "Take the camera out, the video comes here", a sound when it is ready, changes and a full resolution download in the same place, saved in tidy folders (date, title, a folder per series); scheduling to networks as an idea for later |
| Built | Screen E9 and `ready.wav`; the watcher asks every minute while something is made and keeps a finished video until she is free; four steps in "Moji videi"; "Preuzmi video" (`finished.py`, `/download`, `out_hd.mp4`); one main button per screen; "Zatvori" instead of a way back to sending without a camera; "Pusti mami" and `mamactl release` for shadow mode |
| Check | `pytest -q tests` all pass, new `test_video_ready.py`; the click through test covers the new screens in light and dark. Baby video, final mix only, 2 cores: `out_hd.mp4` 1080x1920, 9.9 Mbit/s, 148 MB beside `out.mp4` at 1.5 Mbit/s, 24.7 MB; 671 s against 713 s without it on the same machine, so no measurable cost. Local inbox and her app's Python side: hidden before the release, visible after, versions 2 and 3 saved into one folder |
| Not checked | On Windows: the sound, "Pokaži u mapi" and the window coming to the front; a real hour long wait; a series (the pipeline does not split one yet, only the folder names are tested) |

## 2026-12-22 · First real try on a laptop: videos did not show, commenting was locked, no way to add a video

| | |
|---|---|
| Asked by | Jure, after showing the app to his brother: the videos were empty frames, he could not write a comment, and there was no way to put a video in |
| Cause | The videos: pywebview serves the page over http and WebView2 does not load `file://` videos into it; the tests rewrote those addresses, so they hid it. The comment: the trial had no source clip on its server, and without one the panel is locked |
| Built | `media.py` (the app serves its cached videos to its own window, 127.0.0.1, random path, byte ranges); "Dodaj snimke s laptopa" on the first screen and "Novi video" in Moji videi (files are only read, never wiped); a free comment at every paused second (`kind: comment`, to Hermes with the second and the words) |
| Check | `pytest -q tests`; in headless Chrome with the page over http and no rewriting: the video plays, jumps to 1:13 and shows the right frame. On Windows: see the PR |

## 2026-12-22 · The app opens on a click, fills the screen and cleans up after a download (Block 7.2, D25)

| | |
|---|---|
| Asked by | Jure: he could not open the app himself, the window was still too small, and older versions must go once the last one is confirmed |
| Cause | A second start of the app printed a line and ended, so a click on the icon did nothing while it ran hidden. Found on the way: after a send the clips stayed on the app's list until she pressed "U redu", and a finished video never opened over them; and an update could have restarted the app while she was watching a video |
| Built | `--background` for Startup, every other start opens the window (`open_by_her`); maximized window, page zoom 1.12 to 1.4 on larger screens; "Novi video" opens the file dialog straight away; `versions.keep_newest`, `/keep`, one file per video in her folder |
| Check | `pytest -q tests`; the click through test also at 1366, 1536 and 1920 wide: nothing outside the window, nothing to scroll |

## 2026-12-22 · Hermes' instructions cut to what every job needs (Block 2.4)

| | |
|---|---|
| Asked by | Jure: Claude edits from a short set of rules and Hermes from about 300 lines; did we spoil something with it |
| Found | `SKILL.md` grew from 146 lines and 3,376 words (4 Dec) to 280 lines and 6,289 words (21 Dec), one remark at a time. A talking video also read the recipe rules, the series rules, how to render and submit by hand and four long style files; it said in one place to submit and in another never to |
| Built | `SKILL.md` 112 lines, 1,671 words: the seven things people notice, the steps, the fields. Recipe, series, corrections and assemble rules moved unchanged to `references/`, and `stages.read_first` names in `task.md` what this job reads. A test caps the length |
| Check | The burnout recording twice on Jure's laptop, same model, same transcript. Long: 13 minutes, hook 84 px over her chin, "obroke koje sadržaju" left wrong, the lost "i" in "i tjeskobe" found. Short: 4.5 minutes, hook right under her chin (1134, chin 1129), "sadržaju" corrected but "koje" left, "pridržavaju se" left wrong. Same title, same three graphics, same cuts within 0.1 s. One recording is not proof; both missed one sentence, so the words need a check of their own |

## 2026-12-22 · The whole route on Jure's laptop: a clip added in the app comes back finished, and what it showed (Block 7.2, E29)

| | |
|---|---|
| Run | The real app on Windows, clip "burnout" (94 s, no script), added with "Dodaj snimke s laptopa", sent; mirrored recording found and turned back by itself; Whisper, Hermes (DeepSeek), render, gate passed the first time, version 1 in "Moji videi": 38 minutes, nobody touched it |
| Wrong in it | The hook lay on her chin (Hermes wrote 1045, the chin is at 1129), and one caption word stayed wrong ("obroke koje sadržaju"; she says "koji sadrže"). Six other words he corrected himself |
| A title change | Rendered in 11 minutes from the app, then the gate refused the untouched card frame it had accepted in version 1 and sent Hermes to repair a video with nothing wrong in it |
| Fixed | E29: code measures her chin and puts the hook under it. The gate asks only about the cover text when the cuts and the card are those of the version that passed |
| Not fixed | Real words in the wrong place: nothing in code finds them yet. A Croatian dictionary (hunspell hr_HR) tried on this transcript marks 3 of the 7 wrong words and one foreign word, out of 180 |

## 2026-12-22 · A render that dies is made again (Block 3.5)

| | |
|---|---|
| Seen | Jure's laptop, the title change on the baby video: ffmpeg ended with an error and no message 29 s into the render. The same step had worked an hour earlier. The job went to `failed` for good, although every stage before Hermes is tried three times. Why ffmpeg ended is not known |
| Built | `render` is tried again after 1 and 4 minutes like the other stages; mom's own change goes on as `rerender`, without a Hermes session |
| Check | `pytest -q tests`, new test in `test_moji_videi.py` |

## 2026-12-22 · A new server and mom's laptop really set themselves up (Blocks 6.1, 6.3)

| | |
|---|---|
| Asked by | Jure: open GitHub on mom's laptop and download the app; on the server tell Hermes once "this is the new machine, set it up". Is the repo ready for that? |
| Found | It was not, and CI hid it, because it runs without Hermes. On a real server: the profile was installed for a user the worker does not run as, without the Nebius key (`profile.py` looked for a `.env` in the wrong place), and the service did not know where Hermes is; the picture questions of the gate were off (`MAMA_VLM_GATE` was not copied); the music was missing without a word; Whisper was downloaded into a folder nobody reads; the nightly update would have refused, because the profile step changes files in the repo. No release of the app exists |
| Built | All of the above in `install.sh`, `secrets.sh`, `profile.py`, `prefetch.py`, `update.sh`; `mamactl device add` prints one line that installs the app on mom's laptop, `install.ps1` downloads and checks the exe by itself; `POSTAVLJANJE.md`, one page |
| Check | `server-install` now puts a stand in Hermes where the real installer does and checks the user, the key, the path, the music and the picture checks; `client.yml` runs the installer on Windows and checks both shortcuts and that the app starts. Not checked: a real Hermes on a real Ubuntu, a Mac mini, a download from a release |

## 2026-12-24 · What Claude's edit of the fruit cake taught the pipeline (E30 to E33, Blocks 1.3, 2.5, 6.1)

| | |
|---|---|
| Asked by | Jure, after the fruit cake video (22 Dec, five clips, 2:57, edited by Claude): what of it belongs in the pipeline, and the server will be tried on his brother's Mac mini from 2012 |
| Found | Four faults that Hermes' videos would have had too: the music ends at 2:14 and nothing says so; ffmpeg's AAC encoder made a burst of +6.9 dB out of a spoon on a bowl; the mirror check turns all clips or none, while she films herself with the front camera (mirrored) and the food with the back one; the orange recipe boxes lie on the bowl when it is filmed from above. `POSTAVLJANJE.md` said nothing about key expiry, so the connection to mom's laptop would have ended after 180 days |
| Built | E30 to E33; an ingredient added off camera gets a note instead of a held job; the server never sleeps; Tailscale key expiry, tags and the Mac mini in `POSTAVLJANJE.md` |
| Check | `pytest -q tests`, new `test_long_recipe.py` and `test_mirror.py`. On the real files: the five cake clips give `--hflip=1,5`; Leva, Eternity lasts 189 s for a video of 177 s without a silent second. Not checked: a full render of golden video 1 before and after (E31 changes only the encoding of the sound, the other three do nothing on a single short clip); anything on the Mac mini |

Tried for the cake and not built, because both need PyTorch on the server (ask Jure first):
- `classla/wav2vec2-xls-r-parlaspeech-hr` gives the exact time of every Croatian word, and reads the sound without guessing words. Where it disagrees with Whisper, the word is worth a second look: a way to find real words in the wrong place, the open point of 22 Dec.
- `MIT/ast-finetuned-audioset-10-10-0.4593` finds sounds: it found dad's cough at 0:38 of a clip. Without it "cut out the cough" is a wish Hermes cannot carry out.

## 2026-12-24 · Everything on Jure's list of "does not work", "half", "not tried" (E9, E34 to E40, D26, D27; Blocks 1.3, 2.4, 2.5, 3.2, 3.5, 5.4, 6.1)

| | |
|---|---|
| Asked by | Jure, 24 Dec 17:43: audit first, then fix, then check again, until sending, single videos, recipes, series, the check before sending, mom's changes, deleting on both machines, learning and remote updates work as one system. Only the server itself waits for its ThinkPad |
| Built | Series are divided by code (D26, `series.py`); one decision is read before the hour of rendering (`gate.check_decision`, `stages.decision_ok`); Croatian dictionary and a last reading by the model (`words.py`, `llm.py`); `drop`, pieces with their own speed, measured voice delay (E9, E34, E35); cards and cover text off her face (E36, E40); captions that survive a kitchen and a hint list (E38, E39); raw clips leave mom's laptop 30 days after she took the video (D27); corrections become words the next video knows; the app builds, proves and publishes itself, the server version tags itself; battery held at 80 %; `tools/try_jobs` runs whole jobs on the laptop |
| Proven with real recordings | See the table below |
| Check | `pytest -q tests` 508 passed, 1 skipped (423 before). GitHub: server installs twice on a fresh Ubuntu, the Windows app installs and updates itself, and since today its own checks run on Windows too (119 passed) |

| Tried | How | What came out |
|---|---|---|
| Recipe | five phone clips of 22 Dec, mom's order and wish as text, real Hermes on Jure's laptop | 171 s, 21 pieces, her order, six amount boxes, 170 °C card; dad's cough found among the loud places and cut (37.7 to 39.1 s); voice 5 ms from the lips. Passed the gate, first through one repair before the render ("groždjice", "modu") |
| Series | four phone clips and four Word files of 20 Nov in one package | divided 1, 2, 3, 4 by her texts, all four right (checked against the transcripts). Part 1: 115 s, about 40 min; the gate sent it back once because her mouth was open on the cover, the second version passed. Part 2 with the repairs of this entry: 110 s, 48 min; the new reading of the cards sent "200 °C točka dimljenja" back, because she says "oko 200", and the finished video passed the gate at the first try |
| Mom's changes | the cake through the worker in the cloud: title, caption and music, then one sentence out | version 2 in 11.9 min, version 3 without the sentence in picture, sound and captions |
| Remote update | on Windows in GitHub Actions | the installed 0.2.0 became 0.2.1 with nobody touching it; first release `client-v0.2.0` |

Found by these runs, and by no test before them: 18 false "no face" reasons on bowls filmed from above (E37); an invented "Hvala što pratite kanal" seven times in one recipe (E38); a comma after every word, and small words swallowed, both because Whisper copied the hint list that E38 had added the same afternoon (E39: 77 words at 0.88 with the list, 89 at 0.97 without it, so the list left the first hearing); "PROBAVA 1/4" on her mouth (E40); "podkožno" on a card, because the laptop has no dictionary (`words.misspelt` needs none); cards torn out of a sentence ("lisnatom tijestu"); and a subtitle that dropped her condition: she says the brain is 60 % fat "kad maknemo vodu", the cover said it without. The last two are now asked of the model before the render (`words.screen`) and stand in the skill.

`tools/update_laptop.cmd` would have stopped on Jure's laptop: `tools/profile.py` leaves a changed copy of the skill in the repo and `git pull` refuses to write over it. It is reset first now, as `server/deploy/update.sh` already did.

Wrong on the way: the fruit cake Claude delivered on 22 Dec shows the overhead part mirrored. It was filmed with the front camera (the cup logo reads right only when flipped), so "food means back camera" is not a rule. `mirrored_clips` measures every clip and remembers only what a text in the picture proved.

Not proven: a real mail (needs the Gmail app password), Pocket 3, the real server over Tailscale, 30 days of clearing on mom's laptop, Jure's and mom's opinion of the two videos.

## 2026-12-25 · The whole way, on empty machines, with everything that can go wrong (D28, app 0.2.1)

| | |
|---|---|
| Asked by | Jure, 24 Dec 23:15: read everything once more without changing it, then fix and check in a loop until this is true: mom films, plugs the camera in, the program sends, the server makes the video, it comes back into her program, she can ask for a change there, she downloads it, and the working files go. All of it tried on virtual machines, so that only two things are left for him: find a computer for the server, and send the first real video from mom's laptop |
| Found | About 140 points in four passes (the code, the documents, the files that pile up, the installation). The ones that would have stopped the first real try are in the table below |
| Built | `setup.sh` makes a server in one run and `tools\novi_server.cmd` starts it from Jure's laptop; one short line installs mom's program; `mamactl check` really uses every part once; `retention.py` is the one table of what is deleted and when; every ending of a send has its own honest screen; README, POSTAVLJANJE and KAD_ZAPNE in Croatian, AGENTS for agents, everything from the time of building in `docs/arhiva` |
| Check | `tests/e2e/whole_path.py`, in three shapes: the parts on one computer (GitHub, Ubuntu), the real MamaUploader.exe installed by its real line (GitHub, Windows), and a whole empty Ubuntu that `novi_server.cmd` and `setup.sh` turned into a server, with a real recording, the real Whisper and the real Hermes |

| Would have stopped the first real try | Now |
|---|---|
| One decision that was not valid JSON stopped the worker for every other video, and systemd started it again on the same one | whatever comes out of one video ends with that video (`stages.work_on`) |
| The cable pulled out during the copy ended with "snimke su sigurno spremljene na laptopu" | its own screen: "Snimke nisu kopirane do kraja" |
| After an update from a distance the new program ran out of the old one's temporary folder and lost its page | `PYINSTALLER_RESET_ENVIRONMENT`, and `prove_update.py` looks at the page |
| HyperFrames refused the cache folder of every fresh Ubuntu, and only a warning said so: no graphics at all | `gfx.private_cache` |
| Whisper on ten minutes of a recipe was killed at 5.5 GB, for ever, on a computer with 8 GB | 3.1 GB at the peak, and a try is counted before it begins |
| The install and the nightly update ran the tests with the real settings: every time 17 false alarms for Jure | the tests see no settings of the machine |
| After a release of mom's program the server would have installed itself again every night | it compares commits, not names |
| Hermes was to install the server, but that needs a password in a place where nobody can type it | Jure starts one script, Hermes reads its log |

| Found only by going the whole way | Now |
|---|---|
| A video from a package that went out later never opened her window | the sender wakes the window (`pending.PendingSender.on_sent`) |
| Her whole program could freeze for good a moment after its window came to the front: no camera, no new video, no word in the log, until the laptop was restarted (one Windows run in four; made on purpose, twice out of two) | the window's own thread does it (`ui.Api._on_top`, FACTS W11), and `window_stress.py` calls it for 40 s on every change of the client (370 times in 90 s stood the trial) |
| Her program looked while the mail of a new version was still going out, wrote it down as shown, and never called her for it (seen on Windows; the longer a mail of 25 MB takes, the more often) | only a finished version is remembered (`videos.new_versions`) |
| Two questions at the same moment met on one database connection of the inbox and got each other's answers: an error, or "unknown device", which her program shows as "Ovaj laptop nije spojen na server" (one Windows run; in a flood of 1500 questions 272 went wrong, now none) | a connection for every thread (`db.PerThread`) |
| A recording nobody can open was tried three times over ten minutes | held at once, and Jure reads which file |
| The size of the mail copy was Hermes' to write. A decision without it came out at 28 MB, and the gate sent him to repair what he cannot repair | code writes it before every render (`stages.fit_mail`) |
| A video deleted while the worker made it came back as an empty row, and that night's update waited for it | `mamactl delete` says that it is being worked on, and a row without a folder leaves the queue |
| After `mamactl mode` was used once, its word in `/data/mode` was read by two tests, so the server took back every update, that night and every night after | the tests have a data folder of their own, and GitHub updates a server that has been used |
| A video waited until ten times the size of her clips was free: 100 GB for ten minutes of 4K from her camera, which a small disk never has | the room is counted in minutes: 1.6 GB measured for 52 s (`stages.room_for`) |
| One odd line in the notebook of corrections stopped every change she asked for, and under her new title stood 'can only concatenate str (not "int") to str' | the notebook never blocks a change, and only sentences written for her reach her screen |
| After "Pusti mami" up to ten minutes could pass before she heard it: a video that waited for Jure counted as finished work | asked about every minute, like one that is being made |
| A program that stands still keeps its lock, so a click on the icon did nothing until the laptop was restarted | the click waits 90 s for an answer, then ends the old copy and takes over (`single.end_the_others`) |
| Every update left 340 MB of its tests in `/tmp`, three times over | the folders of tests that passed go at once (`pytest.ini`) |
| The day of the installation: a password copied from Google has spaces that are not plain ones, and the mail died on them; settings saved by Notepad may begin with a mark that hides the first one; a wrong password looked like a server that is off | all three are read right or said plainly, and GitHub does Jure's two double clicks on a real Windows (`double-clicks.yml`) |
| Her program had the grey icon of the tool that packs it, on the desktop and in the taskbar | the green apple of her logo |
| The whole path knew only "Jedan video". With "Recept" and "Serijal" in it: she is away while the parts of a series come one by one, and the window said "Video je gotov!" with the last of them, as if the others were not there | it counts them all: "Videi su gotovi!" (`videos.js`) |
| In a recipe from Word a line break or the next cell of a table left no space: "250 g heljde100 g oraha" is another amount | they keep their distance (`stages.docx_text`) |

Then somebody who knew nothing was put in front of an empty computer with only this repository and Jure's one sentence, "Ti si novi laptop i trebaš postati mamin server. Pročitaj AGENTS.md i postavi se." (a fresh agent, 25 Dec). It read everything and said what would have stopped him or Jure:

| What it ran into | Now |
|---|---|
| AGENTS gave Jure one line to type, and the line cannot finish: the settings and the music are only on his Windows laptop | the double click there is the one way in, and `setup.sh --check` ends with it, this computer's address included |
| Too little memory or disk was said only after his password, and `--check` did not say it at all | both say it at once |
| `secrets.sh` asked for six values by their English names | nothing is typed on the server: what is missing is named, and the double click opens the file |
| After an error the closed window left its old session behind, and the next double click only came back to the old error | it starts again; to a run that still works it comes back and sends nothing |
| Ubuntu installed twice at one address: ssh refuses it, and the script asked whether the password was right | it says so, asks once, and goes on |
| Two runs at once, a script replaced while it runs, an error that ends in English with no next step | one lock, one block, and "Stalo je na koraku ..." with what to do |
| One failed test would have stopped the installation itself, where there is no version to go back to | only the nightly update goes back; on the first day `mamactl check` decides |
| `mamactl check` named four different repairs with paths that work from one folder only | one remedy: `setup.sh`, which also repairs |
| The Croatian speech model came along, and 3 GB of another one were downloaded that nobody would have asked | not downloaded (`prefetch.py`) |
| "Novi server iz ničega" on GitHub never ran `setup.sh` itself | it does now, with the real installers, on every change and every Monday (`server-install.yml`, from-nothing) |

And the hour before that, which was only read about until then: the real Ubuntu image on a stick, an empty virtual computer, and the keys Jure presses, then his double click as it is, then the power goes in the middle of its work and comes back (`tests/e2e/usb_stick.py`, 20 minutes on GitHub, every month and on every change of the installation). It ends with "Server je spreman", twice:

| POSTAVLJANJE said | What stands on the screen |
|---|---|
| answer "Continue with autoinstall?" with `yes`, from then on the disk is wiped | that question never comes. After the name and the password: "Confirm destructive action", with "No" chosen |
| wait until it restarts by itself | it never does: "Installation complete!" waits for "Reboot Now", and then for the stick to be taken out |
| the largest disk is taken | on a used computer that is often the old hard disk and not the SSD. Now the largest SSD, and the other disk stays as it is |
| mind the Croatian keyboard | true: a password with z, y and a dash, typed there, opens the server from Windows |
| (nothing) | the time zone in `autoinstall.yaml` changes nothing, so the "nights" of the server were UTC. `setup.sh` sets Zagreb |

A second stranger got the rest of POSTAVLJANJE: mom's laptop, the first real video, the life after it, a server that died.

| What it ran into | Now |
|---|---|
| A video the checks stop, on the first day quite likely the first one of all: the page said "još nema verzije", and only a command could send it, unseen | it plays on the review page with its reason, the link is in the mail, and he sends it to mom or writes what is wrong (`versions.held_back`, `send.approve`) |
| The copy of an old server went over a file the new one had open: her laptop was "unknown" until a restart, and nothing said so | the queue goes into the open file; the double click finds the zip in Downloads, asks, and `setup.sh` brings it back. GitHub does it with a real token |
| A new model key in the settings: the check of the model was green and every video failed, because Hermes had its own copy of the old one | the worker brings it to Hermes when it starts (`tools/profile.py --key`) |
| What mom wrote without pressing "Dodaj" was gone as soon as she played on, and the button under it still said "Preuzmi video" | it counts at once, stands on her list, and one click takes it away (`videos.js`, `take`) |
| She could change the title only in its first four seconds, while it stands at the top to the end | offered everywhere but on the last card, as features/13 says |
| Reading on from there: she minimises the window, as many people do instead of closing it, and nothing brings it back. Not the camera, not a finished video, not her own icon | it is restored first (FACTS W12), and the whole path on Windows puts her window away twice |
| On the camera it says "Transfer File/OTG Connection" or "File Transfer", depending on the version, and a camera that is off or hangs on its battery handle gives nothing | one word that is in both, "Transfer"; the card begins with switching it on |
| The hint what to tap on the camera did not come while her window was open | it comes, and gives her back what she had |
| Half of a policy for Tailscale, to be put into another file by hand, where a mistake closes the whole network | the whole file, and a test reads it |
| `mamactl jobs` printed JSON, times were UTC, "parkiran", "pao" | one line a video in plain words, local time (`notify.WORDS`), the same words in KAD_ZAPNE |
| A line of 60 letters had to be copied by hand from one laptop to the other | everything happens in one window on her laptop |

Then a reviewer who had not seen how any of it was made got the whole change, and tried to break it. Fifteen things, twelve of them proved by running them; each one is a test now (`test_stopped_video.py`, `test_client_ui.py`):

| What it broke | Now |
|---|---|
| "Dobar je, pošalji mami" sent the stopped video also when he was looking at the good one before it, or had left the page open while the next one was stopped | every button is about the video on the screen, and the click says which one that was (`versions.stopped`, its stamp). On the good one before it: "Ostavi v1" |
| The power goes within half a minute after a version was saved: its folder is there, and every file in it has 0 bytes. The list of all her videos answered with an error, for good | what a step has written is on the disk before the queue calls it done (FACTS U11), and one unreadable note closes nothing |
| The browser showed the first stopped video again beside the words of the second | not kept by the browser |
| Six more ways to lose a sentence she wrote: × on another change, the X of the window, "Starije verzije", while the video is being saved, a note about sound, another video in between | all of them take it along, and every video keeps its own list |
| A comment of Jure's on a stopped video made her own good one "ovo nije zadnja verzija" | hers is the newest good one (`versions.good`), everywhere |
| What she had asked for and the gate had stopped was forgotten as soon as she asked for something else | it is made together with the new (`changes.submit`) |
| Two graphics removed in one go: the second click took the wrong one | the last first |
| While the mail to her was on its way, a second click sent it twice, and a change she asked for in those seconds was lost | the job leaves `held` before the mail, in one step that only one click can win (`db.set_state`, `only_if`) |
| A stopped Sunday trial could be sent to mom | refused, and its notice has no link |
| `mamactl resend` carried the stopped video under the title of the good one | the mail always carries the newest good one |
| The next double click brought a key back that he had renewed on the server | the file changed last wins, and it says which names stayed (`secrets.sh`) |
| Ubuntu installed twice is `video-server-1`, and `mamactl check` said [OK] | said before the login, and by the check |
| `sudo mamactl check` said that Hermes is not installed, and `sudo mamactl` left files among the videos that the worker may not delete | the command always runs as the server's own user (`install.sh`) |

## 2026-12-25 · The captions ran ahead of her voice (E41 to E44)

Jure watched a video Hermes had made alone and wrote: the captions do not follow mom's sound, they go a little ahead of what she says; the
rest he likes. Nothing we had could measure that: `sync` compares her voice with her lips, and nobody compared the captions with her voice.
So first a measure, a model that hears Croatian letter by letter and tells to 0.02 s when a word is said, laid over the finished videos:

| Video of 24 December | in the middle | words more than a quarter of a second off |
|---|---|---|
| fruit cake, as it was (this one he watched) | 436 ms early | 125 of 172, up to 3.9 s |
| the same decisions, corrected program | 7 ms early | 2 of 177 |
| series, part 1, as it was | 110 ms late | 65 of 215, up to 1.5 s |
| the same decisions, corrected program | 0 ms | 0 of 216 |

Three things were wrong, each hidden by the other two:

| What | How far | Now |
|---|---|---|
| Her phone loses a bit of sound now and then and only moves its time stamps. We read the samples one after another | grows through a clip: 0.45 s after four minutes | `join` closes the holes, `pcm` goes by the time stamps (E41) |
| Hermes corrects by whole sentences, and a corrected sentence spread its words evenly by their letters, also those he had not touched | up to 1.5 s, in the series the whole first 20 s | every word keeps its own time (E42) |
| Whisper's word times are a guess, and `snap` stretched them over whatever was loud, a mixer too | 0.2 s in quiet, 3 s over the mixer | the same model that measures now places every word (E43) |

And the finished video is measured every time; the gate holds one whose captions run away (E44). The recording of the whole path test now
loses sound like her phone, and the test listens to the finished video itself.

The second model turned out to be worth more than that. Where Whisper had written "Kolač se izbjegao" it hears "kolač se ispekao", where it had
written "Pogledajte na naš kanal" it hears "pirova krupica, pirov griz", and where nobody says anything it hears nothing. `task.md` shows
that to Hermes for every doubtful sentence.

Nothing is listened to twice: `assemble` puts what was heard into the new order, because Hermes waits for `plan`. Five tests of `assemble` had
been skipped everywhere but on Jure's laptop, by the name of a folder only he has; they run everywhere now. His laptop gets the model with
the same double click as the rest, and GitHub's Windows runs that double click too. It found at once that `requests` was named nowhere but in
`install.sh`: on a laptop without it the double click ended in a traceback. It is in `server/requirements.txt` now, and the double click
installs that first.

In the same frames: "OD ČAK 60", and then "% MASNOĆA". A sign stays with its number now (E20).

### What a reviewer found in it

Eleven findings on her three real recordings, all of them checked by experiment, all fixed the same day. Three were older than this work
and nobody had seen them:

| What | How bad | Now |
|---|---|---|
| A caption she corrects in her program does not arrive: its second in the video and the second of its word in the transcript differ a little | **44 of 65 before this work**, 2 of 65 after it, without a word to anybody | 0 of 321, and the same without the model and with an old transcript; and the gate looks whether her text is on the screen |
| She leaves out the full stop: the captions of the fast new version stand on new cuts, voice and picture on the old ones | up to half a second; the gate would have stopped 30 of 65 such corrections | the fast mix keeps the cuts it stands on (E45) |
| A false start before the video: the cover waited for a word that stood in it | the cover left after 0.25 s instead of 2.5 | what is outside the video is not in it |
| A lone "u" was found in a noise seconds away | "U" on the screen five seconds before "jaja dodajemo", once in 148 small words | it counts only beside its sentence |
| Every sentence nobody said laid the whole recording again | 20 minutes of video took 4 minutes, 40 took 17, up to four times | only what lies near: 17 s and 35 s |
| A damaged model stayed damaged, a killed download left 1.3 GB | until somebody reads the Sunday report | `fetch` tries it out, cleans up, and the night fetches it again |
| Captions off as the only reason went to Hermes, who cannot move them | an hour for the same video | Jure decides at once |

The whole path test now corrects a caption the way she would, with one word more and without the full stop.

On the machine that runs everything at once (server, laptop, two renders on two cores) her click on the icon did nothing for thirty seconds:
the same thread that looks for the click was waiting for the server's answer, up to twenty seconds each time. With the server asleep it
would have been like that at home too. The icon has a thread of its own now, and a copy that stands still is replaced after 45 seconds, not 90.

Found while looking at what else the first day could bring:

| What | Now |
|---|---|
| "Naming Management" in the camera's settings adds words to its folder and file names; with one tap there the program would have seen no clip at all | only what DJI itself writes is asked for (FACTS D5) |
| "Built-in Mic Audio Backup" puts a .WAV beside every clip, 11 MB a minute, that nobody ever cleared | it goes with its clip |
| Antivirus programs often take away programs like hers | Windows' own looks at every release before it is published; the installer names the antivirus of that laptop and what to do (FACTS W14) |
| A forced end leaves 22 MB in the temporary folder each time | the next copy takes it away after a day |
| A Dell whose disk is behind "RAID" in the BIOS, a laptop without a network socket | KAD_ZAPNE, POSTAVLJANJE |

### The last run on the virtual server

The server had taken this version by itself. From the camera to four months of nights, with her real recording, real Whisper, real Hermes and
the answers of the model from the test:

| | |
|---|---|
| first video | captions 13 ms off, 0 of 102 words far |
| the one with a new title and a corrected caption, one word more and no full stop | 13 ms, 0 of 102, after 6 minutes on two cores |
| the recipe she sent while the server was off, with a power cut in the render | done once, one mail |
| the series recorded in the wrong order | two parts, two videos |
| after four months | 7050 MB became 278: four videos, two versions of her program, the clip of the Sunday trial |

In the middle of the run before it the whole machine under the virtual server went down, for real this time. When it was up again the server
went on with the video it had been making, and nobody had to touch it. And it took the new release of her program, 0.2.2, from GitHub.

## 2026-12-26 · What she says and does is the video (E46 to E49, D29)

| | |
|---|---|
| Commit | PR #33 |
| Machine | Claude's workspace, two cores, 8 GB; mom's real recordings, none of them in the repository |
| Check | the fruit cake listened to, decided, rendered and checked with this version, and nine of her talks listened to again; `pytest -q` all pass, and the whole path in CI |
| Result | pass |

What changed: Jure watched the first recipe Hermes made alone and found four places. He asked for the plan first ("nemoj ništa raditi bez mene") and said yes to three rules, D29.

| What he saw | What it was | Now |
|---|---|---|
| 0:19, "suhe sastojke pomiješamo" where she says "pomiješamo suhe sastojke" | Whisper had left out the first word. Hermes knew that one was missing and guessed its place | where the transcript and the second model disagree, Whisper listens once more in a shorter piece, and new words stay only when both hear them (E46). Before the render the captions are laid over her voice; one that is not there sends the video back (E47) |
| 1:10, a rushed place | "Dodajemo naše suho voće" lay in a piece that ran five times faster, with the orange she squeezes before it | where she speaks `assemble` goes back to her own pace (E49) |
| 1:54, "njih ćemo još malo narezati, i oraščiće", and then something else | she switched the camera off to chop them, and Hermes left out the shot with the chopped nuts | the skill: after a step done off camera show two seconds of the result |
| the end, cut at "Probamo malo" | she takes a bite, chews, seven seconds later says how it is, and reaches for the camera. All of it was recorded. The rule was "a second after her last word", and Whisper's last word was "malo" | the video ends where she reaches for the camera, measured in the picture (E48), and the pause in which she eats is not shortened |

What it does to her recordings:

| | |
|---|---|
| the fruit cake, 205 words | eleven places heard again: five put right, all five rightly, three confirmed, three left to Hermes with everything that was heard. In the finished video 182 s, voice 5 ms and captions 13 ms off, 0 of 186 words far, 16 cuts without a jump. Two spots stay unclear even to people: "i oraščiće" and "Jako fino"; mom is asked |
| nine talks, 1878 words | one place written anew ("nijema murluk", "nijemamo ruk", both for "nije mamurluk", Hermes put it right), seven confirmed, five left to Hermes, among them a real miss: "plava riba", where Whisper had only "riba". No right word was replaced by a wrong one |
| captions of four finished videos, 823 words | one real difference found ("napomena: zasićene masti", she says "napomena za zasićene masti") and one needless question ("ghee", she says "gi") |
| listening to five minutes | 11 minutes on two cores, 3.1 GB at the peak |

Surprises:

- **The check of 25 Dec measured when the captions come, not whether they are hers.** 16 of the 198 words were not recognised at all, and `sync` left them out of the count without a word. They were the wrong ones. Now it names them (`NOBODY SAYS`).
- The second model does not hear what she says quietly, away from the camera ("i oraščiće"). In the first version of E46 a hearing without those words fitted better, and they were gone. Less is no better where something is heard: they stay, and Hermes gets every version.
- Heard alone, with the words of the recipe as a hint, a noisy place comes back full of invention: over the orange Whisper read out twelve words of the recipe. So it hears at least twelve seconds, first without the hint.
- "Idemo kod videa" stood in the list of phrases Whisper invents. It was her "Jako fino" with a full mouth.
- Three captions of the first new cut came up to half a second early, all of words the second model hears badly ("iscijedimo", "izmutimo ponovno" over the mixer, "Jako fino"). They begin where her voice does now (E43); of 1020 words compared only these moved.
- Two pieces of Hermes' cut began with her hand still coming back from the camera (the closing clip and the tin). The program does not look for that at the beginning of a piece, only a person or Hermes does.
