# Status review, 5 December 2026 (updated 7 December)

> **Out of date since 16 December.** The current state is in [IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md) ("State on 21 Dec" under section Now), [FEASIBILITY](FEASIBILITY.md) (what was really run) and `python tools/next.py`. This page stays as the record of 5 and 7 December.

Block numbers below are those of 5 and 7 December. The plan of 12 December added six blocks and renumbered 2.2 and 2.3 to 2.4 and 2.5 (IMPLEMENTATION_PLAN, section Now; decisions D17 to D20).

A full pass over the repository against everything Jure asked for on 5 December. Read this when you want the real state in one page; `python tools/next.py` stays the source for the next step.

## In one paragraph

The pipeline exists end to end in code, but not yet end to end in practice. Mom's app, the upload, the inbox, the worker, the editor on Windows, the Hermes profile and most of the gate are built and tested (166 unit and acceptance tests on 7 Dec). Golden video 1 went from raw clips to a 16.8 MB video that passed the gate on Jure's laptop. What is missing is the last connection to the outside world: the mail was never sent (no Gmail app password in the `.env` yet), the app cannot update itself (Block 5.4 not built, no release published), the server install was red in GitHub Actions since 3 December (green again today, see below), and nothing deletes old copies on mom's laptop (the server's retention command exists since 7 Dec, its daily timer does not). The new wish from 5 December, a timeline with versions and timed corrections for the editing, is not in the plan yet; options are at the end.

## Progress against the plan

15 of 69 plan tasks ticked, 2 of 23 blocks closed. Ticks undercount: several blocks are mostly built but not closed because their end check has not been run.

| Phase | Block | State | What exists | What closes it |
|---|---|---|---|---|
| 0 Safe | 0.1 Accounts and keys | partly | Nebius key and models chosen and used by Hermes | Gmail app password and Telegram in the `.env`, `mamactl test-mail` |
| | 0.2 Build machine | ✅ | | |
| 1 Editor | 1.1 Install the editor | ✅ | editor runs on Windows, fonts bundled | |
| | 1.2 Reproduce a known video | almost | config and render done | side by side comparison by Jure |
| | 1.3 Editor changes | partly | E1, E7, E13 to E16 (name tag and card, `--hflip`, lip sync, music track); E8 not needed; the `veryfast` render (SSIM 0.982) is off again since 7 Dec, back to Claude's `medium` | E2 (Croatian model choice), E4, E9 to E12, E17, E18 |
| 2 Brain | 2.1 Hermes edits one video | partly | profile `mama`, worker starts Hermes with `task.md` | run it on golden video 1 under the revised D3 (Hermes decides, code renders) |
| | 2.2 Golden comparison | not started | | 3 of 3 golden videos you would send |
| | 2.3 Series and recipes | not started | skill has recipe lessons | mom's recipe recording |
| 3 Factory | 3.1 Queue and stages | mostly | stages, resume, retries, Telegram on stops, `show`, `retry` | `enqueue`, forced restart test |
| | 3.2 The gate | mostly | schema, rules, vision questions, loudness, size | checks on frames cut from `out.mp4`, second chance test, broken package held |
| | 3.3 Sending and alerts | partly | mail and Telegram code, `test-mail`, `test-telegram` | one real mail (needs 0.1) |
| | 3.4 Runs by itself | partly | `install.sh`, `bootstrap.sh`, CI job; `mamactl maintenance` (retention, dry run unless `--apply`) | CI green; services as separate users; the daily timer that runs `mamactl maintenance --apply`; Healthchecks |
| 4 Door | 4.1 Upload | almost | inbox, tokens, receipts, resume, `dev_upload.py`; one upload over Tailscale (238.9 MB in 6 s) | inbox stopped and started mid upload by hand |
| | 4.2 Weekly self test | not started | | `mamactl e2e` and its timer |
| | 4.3 Tailscale rehearsal | partly | the Tailscale upload above | MacBook as mom's laptop, cable pulled for 30 s |
| 5 App | 5.1 Core without UI | almost | detection, copy, verify, upload, resend, camera wipe after receipt (only with `wipe_camera = true`), free space check before copying (screen E6) | second test stick with wipe on |
| | 5.2 UI and packaging | partly | every screen, exe build in Actions, `install.ps1` | keep awake; exe installed and tested after a reboot |
| | 5.3 Real camera | not started | camera arrived 5 Dec | 2 real clips, confirm names, full run to a mail |
| | 5.4 Remote updates | not started | design in ARCHITECTURE section 2 | see "Remote updates" below |
| 6 Mom | 6.1 to 6.3 | not started | HANDOVER written | |
| 7 Live | 7.1 | not started | | |

## Jure's requirements, one by one (5 Dec)

| Requirement | State | Gap |
|---|---|---|
| App online and updated remotely for every new version | designed, not built | Block 5.4: device report, `mamactl client publish/sync`, update check at start and hourly, hash check, fallback. No `client-v*` release exists yet, so there is nothing to update to |
| New kinds of video later (for example a trip to Sljeme) without going to Zagreb | possible after 5.4 | A new kind touches four places: the manifest contract, the window (a new card), the skill (how to edit it) and the gate rules. The server parts update with `git pull`, the app with a release. One release then installs itself |
| App talks to the Zagreb server over Tailscale | designed, half rehearsed | Tailscale policy in SETUP 2, inbox bound to the Tailscale address. Block 4.3 still to do |
| Sending secure, fast, simple | ✅ | token per device, SHA 256 receipt for every file, resume after drops, screen E5 when offline, resend every 15 min |
| Delete afterwards | partly | Camera: wiped right after the receipt, only where `wipe_camera = true`. **Mom's laptop: the copies in `Videos\Nutricentar` are never deleted**, so her disk fills up; since 7 Dec she at least sees E6 instead of a failed copy. Deleting them needs Jure's yes first, because AGENTS.md allows deleting footage only on the camera and in server retention. Server: `mamactl maintenance --apply` deletes the raw clips 30 days after done (built 7 Dec); the daily timer is not built |
| Server edits with ffmpeg along a clear timeline | built, to be tried on golden videos | Decision D16 (option C): every gate pass is a version in `versions/v<n>/`; the review page (`mamactl review-link`) shows the versions, a timeline with the cuts and the words, and takes comments pinned to a second; "Napravi v<n+1>" gives Hermes the corrections in source seconds and it changes only those places. v2 follows on the server host |
| Checks before anything is sent | mostly | gate exists; see 3.2 |
| Mail when the checks pass | code exists | never sent for real |
| Buffer later | facts checked | Buffer's API and MCP work on every plan, but take the video only from a public link that stays up until it is posted ([FACTS P6](../FACTS.md#publishing-later-not-v1)). Stays in "Later" |
| One simple handover for the Zagreb server | written, not yet backed by code | HANDOVER refers to `mamactl e2e`, `install.sh --whisper-from` and a battery limit report that do not exist yet. Services run as Jure's admin user, not as `mama` and `mamaedit` (ARCHITECTURE section 10). The sudo rule still lets Hermes run `mamactl submit`, which the revised D3 took away from it; it has to stay until the worker renders and submits itself (Block 2.1), or Hermes could not end a job |
| Install mom's app from GitHub | works once a release exists | `install.ps1` plus `MamaUploader.exe` from a release. The repo is public now, so the release downloads without a GitHub login |
| The repo explains itself to Jure, agents, mom and Jure's brother | good for Jure and agents | README, ROADMAP, BUILD_GUIDE, HERMES_START, AGENTS. Mom has her printed card. Nothing yet for a Croatian reader who has to take over (your brother) |

## Fixed in this review

- CI was red since 3 December. `Checks`: the gate imports Pillow, which CI did not install. `Server install`: `secrets.sh` was not executable, `install.sh` ran twice, and `ubuntu-latest` had moved to Ubuntu 26.04 while the server host is 24.04 (now pinned).
- On the server host the `.env` was readable only by root while the services and `mamactl` run as Jure's user, so they ran with no settings at all (no mail address, data folder `/data` they could not create). Now the `.env` is readable by root and Jure's user group only (640; Hermes' user `mamaedit` still cannot read it), and the config loader also takes every known setting from the environment systemd passes in. Test: `tests/unit/test_config.py`.
- `install.sh` ran its commands as the user's name instead of as the user; `secrets.sh` ignored the data folder it was given and would have copied Windows paths (the Whisper model folder) to the server.
- Result: both GitHub Actions jobs are green again on 5 Dec. `Server install` now runs the bootstrap twice on a fresh Ubuntu 24.04, both services come up, the editor renders a 3 second test video and `mamactl status` and `test-mail` behave.

## Improved on 7 December

Only additions; nothing that already worked behaves differently. `pytest -q tests`: 166 passed, no warnings.

- **Free space check before copying (Block 5.1, scenario "Laptop disk almost full").** The window measures the free space before it copies and shows screen E6 ("Laptop ima malo slobodnog mjesta") when the clips plus 1 GB do not fit. Before, a full disk failed the copy and showed E5, which tells mom the clips are safe on the laptop. A disk that fills up during the copy now also shows E6. Nothing is copied or deleted; the clips stay on the camera.
- **Hermes and `--run-budget` (FACTS H14).** The flag is real (Hermes source, `hermes_cli/_parser.py`), only missing from the CLI reference. Some Hermes launch paths refuse it with exit 2 before doing any work; the worker then runs the same job once more without it. `--max-turns` and the worker's own timeout stay.
- **Server retention (Block 3.4, scenario "Old uploads are cleaned up").** `mamactl maintenance` lists the raw clips (`inbox/<id>/` and `jobs/<id>/package/`) of jobs done for more than 30 days; `--apply` deletes them and writes `package/RETENTION.json`. Kept: `out.mp4`, `versions/`, `src.mp4` (the review page makes new versions from it), `work/`, manifest, scripts, attachments. Whether `src.mp4` should go too is Jure's call. The daily timer is not built.
- **Mail cap 25 MB (decision D4 revised by Jure).** Render target and gate limit went from 17 to 25 MB, close to Claude's 28.5 MB. Gmail's SMTP server takes up to 35,882,577 bytes after encoding, so 25 MB fits (FACTS M2). The mail code checks the server's own limit before sending, gives a 25 MB upload enough time, and `mamactl test-mail --attach <mp4>` proves it on Jure's account. Jure's own `.env` still says `MAX_MAIL_MB=17` until he changes it.
- pytest no longer warns about the feature tags; `install.sh` no longer suggests `mamactl e2e`, which does not exist yet.

Not changed on purpose: the sudo rule (Hermes still needs `mamactl submit` until Block 2.1), deleting the copies on mom's laptop (needs Jure's yes), remote updates (Block 5.4), the Gmail app password (only Jure can make it).

## Technical feasibility

Newer and measured: [FEASIBILITY.md](FEASIBILITY.md), 16 December. The table below is from 5 December.

| Piece | Verdict |
|---|---|
| App, upload, Tailscale, wipe | proven on Jure's laptop; low risk |
| Remote update of the app | standard, about one evening of work (download, verify hash, swap the exe on next start); risk only in testing it on a second Windows machine |
| Editing quality with Hermes | the real risk. Golden video 1 passed; series and recipe not tried; quality depends on the skill text and the models |
| Server on an old laptop at mom's | feasible; bootstrap runs green twice in a row on a fresh Ubuntu 24.04 in CI |
| Fixes "at second 23" without redoing everything | feasible because `config.json` is a timeline: a fix changes one cut and the render runs again (a few minutes). A full render is still needed for the final file |

## How to test, from small to whole

| Test | Command or action | Proves |
|---|---|---|
| Unit and acceptance | `pytest -q tests` | every module alone (166 tests) |
| Editor alone | `python tools/smoke_editor.py <folder>` | ffmpeg, fonts, render |
| One job without the app | `client/dev_upload.py <golden folder> --server http://127.0.0.1:8787 --token ...`, then `mamactl worker --once`, `mamactl show <job>` | inbox, worker, Hermes, gate |
| Mail | `mamactl test-mail`, `mamactl test-telegram` | the accounts |
| **Milestone 1: stick to mail** | plug the test stick, send from the window, wait | the whole chain on one laptop |
| **Milestone 2: real camera to mail** | Pocket 3 instead of the stick (Block 5.3) | the real file names |
| **Milestone 3: over Tailscale** | the MacBook as mom's laptop (Block 4.3) | the Zagreb setup, rehearsed in Berlin |
| Server from zero | GitHub Actions `Server install` | bootstrap and services on Ubuntu 24.04 |

## Next three steps

1. **Gmail app password and Telegram into the `.env`, then `mamactl test-mail`** (closes 0.1, unblocks 3.3). Then Milestone 1.
2. **Remote updates (Block 5.4)** plus deleting confirmed copies on mom's laptop after 14 days and server retention: everything that otherwise needs a trip to Zagreb.
3. **Real camera (Block 5.3)**: two clips with the Pocket 3, Milestone 2.

## Timeline and versions for the editing (Jure chose C on 5 Dec, decision D16)

What Jure wants: watch a version, point at a second, say what is wrong, get a new version without starting over, and see the history of what changed when and why.

| Option | How | For | Against |
|---|---|---|---|
| A. v2 on the server | Install v2 ([FACTS P7](../FACTS.md#publishing-later-not-v1)) on the Ubuntu server; every Hermes edit is saved as a version with its prompt; Jure opens `v2 diff` through Tailscale or an SSH tunnel, pins comments to frames, Hermes reads them with `v2 comments` | ready made viewer with timed comments and history | macOS and Linux only (not Jure's Windows laptop); days old, formats may change; on ext4 every file is stored twice; `push` must never be used with mom's footage |
| B. Own review page | The inbox serves one page per job over Tailscale: player, version list (v1, v2, ...), click on the timeline to leave a comment; comments go into `feedback.json`; a new Hermes session changes only the cuts at those times; each version keeps its `config.json`, `decision.json` and a short "what changed and why" | works on Windows and the server, no new tool, versions live in the job folder | about two evenings of work |
| C. Both, in order | B now (simple, ours), try A on the server once it runs in Zagreb | | |

Built the same day (part B): versions, the review page, the `revise` state and the skill section; 13 new tests. To try it: Block 2.4 in BUILD_GUIDE.
