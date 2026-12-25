# Implementation plan

Rules for this plan:
- Work in **blocks**. A block has 1 to 3 tasks and fits one evening. Never start a block before the previous one is done.
- Every block ends with a test you can see. A block is done when its "Done when" check passes **and** every scenario in `features/` tagged with that block passes (decision D11).
- Each phase is useful on its own, so stopping halfway never leaves nothing.
- Everything is built and tested on your **build machine**: your Windows laptop, directly on Windows, where Hermes already runs. The Linux parts (services, the server install) are tested in GitHub Actions on a fresh Ubuntu 24.04 every push, so nothing Linux is needed on your laptop. The **server host** (decision D8: the ProBook, or an old laptop at mom's) is set up once, near the end, in Block 6.2, by a script (Block 6.1) and a handover prompt for Hermes.
- Deadline that matters: install at mom's during the Christmas trip to Croatia.

Modules: the build is five modules, each tested on its own before it is connected to the next (a fake editor stands in for Hermes so later modules do not wait for it). Which blocks, the one command that tests each module alone, and the Zagreb day: [ROADMAP.md](ROADMAP.md#five-modules-each-tested-alone).

Progress: tick the boxes in this file and commit. `python tools/next.py` reads them and prints the next block. How to do each block: [BUILD_GUIDE.md](BUILD_GUIDE.md). The whole route on one page: [ROADMAP.md](ROADMAP.md). Acceptance criteria per block: [features/](../../features/README.md).

The eight phases in one sentence: **make it Safe, teach the Editor, give it a Brain, build the Factory, open the Door, ship the App, visit Mom, go Live.** Later, only if mom wants it: **Publish** and **Learn**.

## Now: before the trip (22 Dec), plan of 14 December

Jure flies to Croatia on 22 December and is back on 27 January. Decisions of 14 December: D21. One thing a day, at most three. Quality does not block the trip (shadow mode, only Jure sees the videos); the install does.

Now order: 2.2, 2.4, 1.4, 3.5, 6.1, 4.3

| Day | What | Done when |
|---|---|---|
| 1 (14 Dec) | Hermes sees pixels: DeepSeek V4.1 Flash in the profile with `supports_vision` and `image_input_mode: native`, the gate on the same model, two new gate checks (walking out of the frame at the end, sheets older than `out.mp4`) | done in code and tested against the 13 Dec jobs (BUILD_LOG 14 Dec); on the laptop: `python tools/profile.py`, then one job whose `hermes.log` shows a native image |
| 2 | Look before sending (Block 2.2): stills from the rendered video, fixed questions to the same model, one repair, then hold | a copy that ends with her reaching for the camera is held by itself |
| 3 | Clean skill and starting config from code (part of Block 2.1): no contradictions, no chat run text, test answers out of the skill, segments forbidden for a single take, the rule for Jure's corrections | the skill is about as long as Claude's, zoom jumps per minute match the approved videos |
| 4 | Brand assets made once (Block 1.4): name tag, booking card, banner and intro style, music, draft outro | a video is assembled from those files, nothing is drawn again |
| 5 | Disk (Block 3.5): 7 days for raw and working files, finals copied to Jure, disk guard | the CI job fills a disk and the server cleans itself |
| 6 | Bootstrap and one handover prompt for Hermes on the Linux laptop (Block 6.1) | a clean Ubuntu in CI installs twice in a row without an error |
| 7 | Whole chain on kruh, pizza and one new video, Tailscale with the MacBook (Block 4.3) | three videos Jure would send to mom |
| 8 | Reserve | |

State on 21 Dec: day 1 done; day 2 done with E23 (21 Dec); day 3 partly (graphics are a step, places for graphics come from code, chat only text moved to `references/`); day 4 not started (needs mom's approval in Zagreb); day 5 done but the watchdog and the weekly report; day 6 done in CI; day 7 not started. Never run yet: a real mail, Pocket 3 to mail, the Tailscale rehearsal, `mamactl selftest` with a real clip. On the trip Jure's Windows laptop is the server until the mini PC arrives.

State on 24 Dec: day 7 done on Jure's laptop with mom's real clips and Hermes: a recipe and a series passed the gate by themselves (BUILD_LOG 24 Dec). First release of the app and first version of the server exist. Open: the server itself (used ThinkPad instead of the Mac mini, POSTAVLJANJE), a real mail, Pocket 3, mom's opinion.

In Zagreb: Blocks 6.2 and 6.3 (server laptop, mom's laptop, camera), mom approves the outro. Open: which old laptop becomes the server (Jure asks his brother by about 18 Dec).

Findings from 13 December that are rules in the code since then: the worker renders and mails (`stages.render`, `pipeline/send.py`); a render never runs inside a session; the cover is judged on frame zero of `out.mp4`; the inbox and the uploader restart after a Windows Update restart; `start` comes from the job's own transcript.

## Schedule

29 blocks. Planned on 1 December 2026; on 4 December the plan was matched to what was already built (BUILD_LOG); on 12 December six blocks were added (D17 to D20). The install window is the Christmas trip.

| Week | Phases | Blocks | Result at the end of the week |
|---|---|---|---|
| 1 to 11 Dec | Safe, Editor, Brain, Factory, App | built ahead in parts (STATUS.md) | editor on Windows, worker, gate, review page, the app's window |
| 12 to 21 Dec | Now (see above) | 0.1, 5.4, 3.5, 5.3, 4.3, 6.1 | mail works; mom's app updates itself; the server heals and cleans itself; real Pocket 3 to mail; Tailscale rehearsed |
| Christmas trip | Mom | 6.2, 6.3 | server host running at mom's, mom does it alone, shadow mode |
| Christmas trip, remotely | Editor, Brain | 1.4 to 2.5 | brand kit and outro, fast render, Hermes in two sessions, quality card, golden videos as good as Claude's |
| January | Factory, Live | 3.1 to 3.4, 7.1, 7.2 | auto mode; mom changes a video in "Moji videi" in her app |

This is tight next to studies and work. Only three things need you physically in Zagreb, so do these at Christmas whatever the state of the build:
1. **Server laptop**: HANDOVER parts A to C (Ubuntu installs itself, Tailscale logged in, repo and secrets). Part D and every later update you run from Berlin over `ssh video-server`.
2. **Mom's laptop**: Tailscale logged in and tagged `mama-laptop`; the app (Block 6.3) if Phase 5 is done, otherwise at the next visit or on a guided phone call (`install.ps1`, one token).
3. **Camera**: D9 settings, and a test recording sent to you as original files.

If it slips, nothing breaks: with Block 5.4 done, Phase 6 can also happen remotely, and if the server host is the ProBook, Block 6.2 can happen in Berlin as soon as it is fixed. If the camera is already at mom's, do Block 5.3 at her place right before 6.3.

## Testing

How each part is tested and how it fits the whole: [TESTING.md](TESTING.md).

| Level | What | Where | Runs |
|---|---|---|---|
| Docs | plan, guide, features, contracts, links agree | `tests/test_docs_consistency.py` | every push (GitHub Actions) |
| Unit | each module (upload offsets, hashing, state machine, stage runner, gate checks) | `tests/unit/` | every push |
| Acceptance | every non manual scenario in `features/` | `tests/acceptance/` (pytest-bdd) | every push where possible; scenarios that need ffmpeg, Whisper or Hermes run on the build machine or the host with `pytest -m server` |
| Golden | old approved videos (single, series, recipe) edited again by Hermes | `~/golden/`, report in `~/golden/report.md` | Blocks 2.4, 2.5 and 7.1, and after any change to the skill or editor |
| End to end | E2E 1 to E2E 6 from TESTING.md | build machine, server host, your laptop, mom's laptop | the block that owns each; E2E 6 every week forever |
| Manual | `@manual` scenarios | Jure, logged in BUILD_LOG.md | the block that owns them |

---

## Phase 0: Safe, your keys and your build machine

**Block 0.1 Accounts and keys**
- [ ] Pipeline Gmail: the hackathon Gmail (D19; your own until then, D14) with 2 Step Verification, an app password and IMAP on; your Telegram bot and chat id; Healthchecks check
- [ ] Nebius key; pick one tool calling model and one vision model from the live model list; GitHub Actions budget for paid usage $0
- [ ] Write them into `%LOCALAPPDATA%\mama-pipeline\.env` (from `.env.example`), never into git or a chat

Done when: a test mail from the sender account reached you, the bot sent you a Telegram message, and both model names appear in Nebius' `/v1/models` list.

**Block 0.2 Build machine**
- [x] On Windows: Python 3.12, ffmpeg, Git and `gh` (winget), this repo cloned
- [x] Hermes on Windows answers with your Nebius model
- [x] Copy the old mom videos into `~\golden\` from `Documents\CODE university\PROJEKTI\suplementi PALO` (map in BUILD_GUIDE 0.2); ask mom to record one recipe now for `recipe-1`

Done when: `hermes chat --oneshot -q "hello"` answers in PowerShell, `python tools\next.py` runs, and `~\golden\` has 3 single videos, the series and the no script video (the recipe may follow until Block 2.5).

## Phase 1: Editor, renders on the build machine

**Block 1.1 Install the editor**
- [x] Python venv and deps (`server/editor/README.md`), Inter fonts into `server/editor/fonts/`, prefetch the models; check `~\golden\` follows the layout from BUILD_GUIDE
- [x] E7: the editor finds fonts on Windows and Linux (no `fc-match` needed)
- [x] Run `analyze` on golden video 1

Done when: `work/tr.json` and contact sheets exist for golden video 1.

**Block 1.2 Reproduce a known video**
- [x] Write its `config.json` by hand (from the old chat or by looking at the final)
- [x] `plan`, then `render`
- [ ] Compare side by side with the delivered final

Done when: the render looks like the approved final.

**Block 1.3 Editor changes** (see `server/editor/README.md`)
- [x] E1 `max_mb` config key (default 28.5, pipeline uses 25 since 7 Dec)
- [ ] E2 Whisper model, threads and glossary from environment; measure the Croatian candidates on mom's golden videos and set the winner as default (D12)
- [ ] E3 dropped by D6; E13 name tag and booking card and E14 `join --hflip` built 10 Dec 2026, E15 lip sync and E16 Jure's music track built 12 Dec (golden video 1 still to render on the build machine); E4 `plan.json` and `captions.json` (written since 5 Dec for the review page, D16; the gate does not use them yet); E8 not needed (an empty fix already works, 13 Dec); E9 to E12, E17 and E18 (assemble, speedups, faster zoom, sheets from any video, transcript holes, insert clips), each with the skill's workaround deleted

Done when: golden video 1 renders under 25 MB and looks the same (SSIM 0.98 or more after E11, and faster), and `golden/asr_report.md` shows the chosen model has the lowest word error rate on her voice.

**Block 1.4 Brand kit and outro** (decision D18)
- [ ] `assets/brand/brand.json` (every fixed text, colour, font and position) and `tools/make_brand_assets.py`, which draws the name tag, both booking cards (bottom and top) and the outro from it; the editor uses these files instead of drawing them for every video
- [ ] The outro: a 2 s card after her last frame with the logo, "Konzultacije o prehrani · nutricentarzg.com" and "Prati za još savjeta"; you and mom approve its look before it goes into the kit; 3 or 4 ready music beds instead of synthesis
- [ ] The gate checks every brand layer of a video against the approved files (their hashes are in `brand.json`)

Done when: golden video 1 renders with the kit (name tag, booking card, outro), you and mom approved the outro, and a video with a changed name tag is refused by the gate.

**Block 1.5 Render in layers** (decision D18)
- [ ] Render in three layers, each kept with a fingerprint of its inputs: cuts and zoom (`zoomed.mkv`), voice, and text, brand and final mix; a change reuses every layer whose inputs did not change
- [x] Faster zoom (E11: OpenCV instead of PIL per frame), the same picture (16 Dec: mean difference 0.5 of 255, about twice as fast)
- [ ] Measure on golden video 1: a full render and a title change alone, before and after; write the times into BUILD_LOG

Done when: a title change on golden video 1 renders in a few minutes instead of the full time, and both renders look the same as before.

## Phase 2: Brain, Hermes edits like you would

**Block 2.1 Hermes edits one video**
- [x] Hermes profile `mama`: Nebius tool calling model plus a Nebius vision model as `auxiliary.vision`, the `mama-video-auto` skill, `approvals.deny` list, no mail, messaging or web tools
- [x] Decide stage (decision D3): the worker starts `hermes -p mama chat --oneshot -s mama-video-auto` with `task.md` and no secret in its environment (done 4 Dec); Hermes writes `decision.json` and `config.json`, runs `plan`, looks, and ends without rendering or sending; the skill loses render, submit and the interactive lessons; `tools/profile.py` copies the whole skill folder
- [ ] Run it on golden video 1 (on 13 Dec it ran on a real job instead, 01M8YQAJXF: the session
  edited alone and stopped honestly when the render did not fit its budget)

Done when: Hermes, started by the worker with nobody typing, produced a valid `decision.json` and `config.json` for golden video 1 and ended without rendering, and the worker's render of it is one you would send.

**Block 2.2 Look before sending** (decisions D17, D21)
- [x] The gate judges frames cut from `out.mp4` (cover, booking card, start and end sheets) with the editing model, at most 6 images; sheets older than the video are refused; walking out of the frame at the end is a reason
- [x] A refusal gives one Hermes repair session the reasons and the frames they were judged on; a second refusal holds the job
- [x] Frames around every cut: measure her face size before and after each cut in code (editor change E23, built 21 Dec; the gate refuses a bad cut once), because one question over a sheet of all cuts missed a reach 3 of 3 times (BUILD_LOG 14 Dec)

Done when: on the build machine a copy of golden video 1 whose end shows her walking to the camera is held by the gate with the reason, and the repair session's `task.md` lists the frames.

**Block 2.3 Quality card and two keys** (decision D17)
- [ ] `pipeline/quality.py` measures the whole video into `quality.json`: format, size, loudness and true peak, black or frozen frames, sharpness against the source, lip sync, cuts inside words, zoom timing, text in the safe zone and off her face, caption reading speed, time to her first word, dead air, length, card and outro time
- [ ] `assets/brand/quality.json` holds the limits, first measured on the 3 approved golden videos (the range of the approved ones plus a margin)
- [ ] The gate mails only when `review.json` approves every point and `quality.json` passes; Jure's mail carries a one screen card (green, yellow, red) with the stills

Done when: the 3 approved golden videos pass their own card, and three broken copies (too quiet, a cut inside a word, the card over her face) each fail on the right line.

**Block 2.4 Golden comparison**
- [ ] Let Hermes edit the 3 golden single videos, with the main model and with one other tool calling model
- [ ] Compare title, cuts and cover with the approved versions on the review page (D16, `mamactl review-link`): pin what is wrong to the timeline and let Hermes make the next version; change only the skill text, not code
- [ ] Save the comparison in `golden/report.md`, with the versions and what each correction changed

Done when: 3 of 3 Hermes edits are ones you would send to mom, and at least one got there through a correction on the review page that changed only the places you pointed at.

**Block 2.5 Series and recipes**
- [x] Series: `pipeline/series.py` divides the package into N jobs, held when it is not clear (24 Dec, D26). Planned as: Hermes assigns clips to parts (by the part scripts, or by the transcript when there are none) and renders every part with its series label
- [x] Recipe: the editor does the whole assembly (E9), proven on the fruit cake (24 Dec). Hermes orders the shots, speeds up slow wordless parts and adds the amounts as notes (skill: Recipe videos)
- [ ] Run both on the golden series and the golden recipe (mom's new recording from Block 0.2), add them to `golden/report.md`

Done when: the golden series comes out as the right number of parts in the right order, and the golden recipe is one you would send.

## Phase 3: Factory, jobs run, are checked and sent by themselves

**Block 3.1 Queue and stages**
- [x] SQLite queue and stage runner: prepare, analyze, candidates, Hermes, then check and render by the worker (decision D3); resume after a crash (done 4 Dec: running states picked up again, atomic `src.mp4`, 2 retries with a wait, Telegram on held and failed)
- [x] `mamactl status | jobs | show | retry | enqueue` (all but `enqueue` done 4 Dec)
- [ ] Kill the worker during analyze and Hermes during render, restart, the job continues

Done when: `mamactl enqueue ~/golden/1` ends with Hermes' `out.mp4`, even after a forced restart.

**Block 3.2 The gate**
- [x] `mamactl submit <job>`: validates every `decision.json`, runs the rule and image checks before the render and on frames cut from `out.mp4` after it, measures loudness, lip sync, size and duration against `plan.json`, reads its limits only from the `.env` file, and moves a job whose vision model gave no answer to `gate_retry` (ARCHITECTURE section 7)
- [x] A failed submit returns the reasons to a new Hermes session for one fix; a second failure holds the job
- [ ] Break one golden package on purpose (cut script lines) and see it held

Done when: good jobs pass the gate, the broken one is held with a readable reason.

**Block 3.3 Sending and alerts**
- [x] A passed submit sends the mail, one per video (shadow mode: to Jure); Telegram on done, held, failed
- [x] `mamactl test-mail`, `test-telegram`, `test-llm`, `resend`, `approve`, `mode`, `split` (24 Dec)
- [ ] Optional Healthchecks ping

Done when: Hermes' golden video arrives in your mail and Telegram says done. Then the stick test: plug the test stick, send from the window, and the video arrives in your mail by itself ([HERMES_START.md](HERMES_START.md#first-milestone-stick-to-mail)).

**Block 3.4 Runs by itself (Linux services, proven in GitHub Actions)**
- [x] `server/deploy/install.sh`: systemd services `mama-inbox` and `mama-worker` as user `mama` (start on boot, `Restart=always`), the `.env` readable for group `mama` only (640), the daily maintenance timer with retention, the Healthchecks ping in the worker
- [x] GitHub Actions job `server-install` on a fresh Ubuntu 24.04: runs `install.sh` with test settings, a fake Hermes and a 10 second synthetic test clip; checks both services are active. Runs only when `server/` changes or by hand, to stay inside the free Actions allowance (FACTS B6)
- [x] In that job: kill the worker and see systemd restart it, and `mamactl enqueue` a folder so it arrives as a `received` job. One clip all the way to `done` is `mamactl selftest` on the server host (Block 6.2), because it needs the real models, a Hermes session and a mail account, and faking those three in CI would prove nothing

Done when: the `server-install` job is green on GitHub.

**Block 3.5 Heals and cleans itself** (decision D20)
- [x] Daily maintenance timer: render layers deleted 7 days after `done`, raw clips after 30 days (the command exists), journald capped at 500 MB, package and pip caches, Hermes logs older than 30 days; disk guard: below 15 % free it cleans at once and sends a Telegram, below 5 GB the inbox answers `507` and the app waits
- [ ] Hardware watchdog, the Healthchecks ping every 5 minutes, a weekly Telegram health report (free disk, disk health, battery, jobs, versions). On the Windows build machine the same idea is done: `tools/inbox_dev.cmd` and `tools/uploader_dev.cmd` restart the inbox and the uploader ten seconds after any exit, and two Startup entries run those at logon (a Windows Update restart at 05:25 on 13 Dec had left both dead; killing the inbox proved it listens again 18 s later)
- [x] Nightly update from the newest `server-v*` tag: `install.sh`, then `mamactl selftest`; on a failure back to the previous tag and a Telegram; every week finals and versions are copied to the archive disk (D20) or to Jure's laptop over Tailscale

Done when: in the `server-install` job a filled disk is cleaned by the timer, a broken tag is rolled back by itself, and the health report reaches Telegram.

## Phase 4: Door, uploads and the weekly self test

**Block 4.1 Upload**
- [x] FastAPI inbox per ARCHITECTURE section 3
- [x] Device tokens, finalize with hash receipt, idempotent
- [ ] `client/dev_upload.py` uploads a folder to the inbox running on your laptop; stop the inbox mid upload, start it again, the upload resumes

Done when: a folder from Windows becomes a job and a mail, with one forced connection drop on the way.

**Block 4.2 Weekly self test**
- [ ] `mamactl selftest`: uploads golden video 1 through the inbox as device `selftest`, waits for Hermes and the gate, prints pass or fail with timings; self test jobs only ever mail Jure; the fake editor (`MAMA_FAKE_EDITOR=1`) for the module tests
- [x] Weekly timer (Sunday 06:00) that runs it and posts the result on Telegram; `server-install` checks it is installed and enabled
- [ ] Break something on purpose (wrong model name in `.env`) and see the self test fail with a clear reason

Done when: `mamactl selftest` passes on your laptop and posts to Telegram, the broken run fails with a clear reason, and the timer is enabled in `server-install`.

**Block 4.3 Tailscale path, rehearsed in Berlin**
- [ ] Inbox on your Windows laptop bound to its Tailscale IP; allow it once in the Windows firewall prompt
- [ ] From a second device on your tailnet (the MacBook), `client/dev_upload.py --server http://<windows laptop>:8787` uploads a golden folder
- [ ] Pull the MacBook's network for 30 s in the middle; the upload resumes

Done when: a folder sent from the MacBook over Tailscale became a mail in your inbox, and the inbox is not reachable on your laptop's normal Wi‑Fi address.

## Phase 5: App, mom's Windows app

**Block 5.1 Core without UI**
- [x] Drive detection, copy, verify, state files, pending queue
- [x] Upload with the same code as `dev_upload.py`, wipe only confirmed hashes (after the receipt, and confirmed leftovers on the next connection; only with `wipe_camera = true`)
- [ ] Test with a second USB stick that has a fake `DCIM` folder and `wipe_camera = true` (never the read only test stick); free space check before copying (done 7 Dec); copies in `Videos\Nutricentar` stay until Jure decides (D20), the device report warns when her disk runs low

Done when: plugging the stick produces a job and empties the stick's `DCIM` only after the receipt.

**Block 5.2 UI and packaging** (the window itself is already built in demo mode, `client/README.md`; this block connects it to Block 5.1 and packages it)
- [ ] pywebview screens from `docs/UX_COPY_HR.md` and `client/ui/DESIGN.md` (greeting, single, series with "poveži sama", recipe, text or dropped or chosen `.docx`/`.txt`, moving progress), keep awake
- [x] GitHub Actions builds `MamaUploader.exe` only on version tags (Windows minutes cost more of the allowance, FACTS B6); `install.ps1` with Startup shortcut
- [ ] Install on your Windows laptop, reboot, plug the stick, send once as each of the three kinds

Done when: after a reboot the app opens by itself and all three kinds work end to end on your laptop.

**Block 5.3 Real camera**
- [x] Pocket 3 with D9 settings, record 2 test clips, plug into your Windows laptop
- [x] Confirm drive, folder and file names and the label of the file transfer option; hard code them; add the E1 picture
- [ ] Full run to a mail (unticked 21 Dec: no mail has gone out yet, the Gmail app password is missing; FEASIBILITY 16 Dec)

Done when: a real Pocket 3 recording reaches your inbox as a finished video.

**Block 5.4 Remote updates and reports**
- [x] `/v1/devices/report` and `mamactl devices`; Telegram notice when a client has not reported for 7 days (in `mamactl maintenance --apply`)
- [x] `mamactl client publish` and `client sync` (newest `client-v*` GitHub release), the client's update check at start and hourly when idle, hash check and fallback
- [ ] Publish a new version, restart the client on your laptop, it updates itself

Done when: your Windows laptop updated itself to a new version without you touching it, and `mamactl devices` shows its report.

## Phase 6: Mom, server host and install at mom's (Christmas trip)

**Block 6.1 Bootstrap script**
- [x] `server/deploy/bootstrap.sh` per ARCHITECTURE section 11: turns a fresh Ubuntu 24.04 into the server host, idempotent, never interactive (users `mama` and `mamaedit`, Hermes started as `mamaedit` without secrets, the converted Whisper folder copied from the build machine); plus `secrets.sh`, which Jure runs himself to type each secret into the `.env`
- [ ] GitHub Actions job `bootstrap` on a fresh Ubuntu 24.04: runs it with test secrets in non interactive mode (`--ci`, fake Hermes, no Tailscale login), then `pytest` and `mamactl selftest`
- [x] The same job runs it a second time: nothing changes and e2e passes again (21 Dec: the `server-install` job runs bootstrap twice; `mamactl selftest` with a real clip is still Block 4.2)

Done when: the `bootstrap` job is green on GitHub, both runs.

**Block 6.2 Server host ready**
- [ ] Decide D8. Old laptop: Ubuntu installs itself from the USB stick (HANDOVER parts A, B). ProBook: first back up its data (BUILD_GUIDE 6.2, ProBook note)
- [ ] Hermes runs `bootstrap.sh` through the handover prompt; tag the machine `video-server`, set the Tailscale policy
- [ ] Copy the golden set over, `mamactl selftest`; reboot with the lid closed, `mamactl selftest` again; stop the worker and get the Healthchecks mail

Done when: on the server host, after a reboot with the lid closed, `mamactl selftest` passes and Telegram says so, and Healthchecks noticed a stopped worker.

**Block 6.3 Install at mom's**
- [ ] Tailscale on her laptop, tag `mama-laptop`, key expiry off, ACL check (she reaches only the server's upload port)
- [ ] Install the client, set camera to D9, test mail from the sender account, mark "not spam" together
- [ ] Watch her do one full run alone, without helping

Done when: she did it alone and the video arrived (in shadow mode it arrives to you).

## Phase 7: Live, shadow to auto

**Block 7.1 Go live**
- [ ] Collect 5 real shadow jobs; fix only the skill text when something is off
- [ ] `mamactl mode auto`
- [ ] Link `skills/mama-pipeline-ops` into Alfred's Hermes profile so he can answer "where is mom's video"

Done when: 5 shadow videos in a row needed no change, and mode is `auto`.

**Block 7.2 Mom changes a finished video in "Moji videi"** (decision D23; replaces the mail replies of D19)

Every piece has one reason, one use and one test; together they are one loop: she watches, she points at a second, code or Hermes makes exactly that, the gate checks it, and the new version comes back to the same screen.

| Piece | Why it is there | How it is used | Tested by |
|---|---|---|---|
| `pipeline/timeline.py` map | the screen must know where the title, the graphics, the product image, the card and each sentence are, so it asks only about what is on screen | read from `versions/vN/` files the editor already writes | `test_moji_videi.py`: zones, `here()` order, the end offers no title, a version without `graphics.json` |
| `server/inbox/videos_routes.py` | her app needs her videos without a browser or a login | device token, Tailscale only, a device sees only its own jobs | `test_moji_videi.py`: no token 401, another device 404, list, map, files, a change round trip |
| `pipeline/changes.py` | a typed change is made exactly; only judgment goes to Hermes | title, captions, sound, graphic or image removal by code; cut, graphic text, card, general by Hermes | each kind, refusals in her words, latest version only, 3 rounds a day, no source |
| worker state `rerender` | code changes need no Hermes session | render (fast mix when layers exist), gate, version, mail | `test_moji_videi.py`: one render with `mix_only`, then it is dropped |
| restore | a change she does not like must be undone in one press | "Vrati ovu": the old version becomes the newest and is mailed | `test_moji_videi.py`: v3 equals v1, stale layers removed |
| app: `videos.py`, `ui.py`, `videos.js` | the same window she knows, one more card | list, one video, panel by second, general box, confirm, sent, older versions | `test_client_videos.py`: token, copy once, broken download, cache, shortcut signal, new version once |
| soft dark and access | she uses the laptop in the evening; text must stay readable | follows Windows, a moon button, 48 px targets, focus ring, Space and arrows | `test_client_videos.py`: AA contrast in both themes, no pure black |

- [x] Map, routes, changes, `rerender`, restore, app screens, soft dark (PR "Moji videi", 22 Dec 2026)
- [x] D24: the video comes back to her app (sound and screen E9, four steps while it is made, "Preuzmi video" in full quality into a dated folder, "Pusti mami" in shadow mode). End to end on the baby video: her app on a local inbox, a title and a music change, the worker's fast mix, the gate and version 2 (BUILD_LOG 22 Dec)
- [ ] On her laptop after Tailscale is set up (Block 6): `tools\update_laptop.cmd`, "Moji videi" lists her videos, one change comes back as v2 by mail to Jure; after two weeks, look at which kinds she used

Done when: mom paused a finished video on her laptop, changed the title and cut one sentence, and version 2 came back to the same screen and to Jure's mail with only those two things different.

---

## Later, only if mom wants it

Not counted in the 29 steps. Each needs mom's explicit yes first, because it posts in her name.

**Schedule from her app** (Jure, 22 Dec 2026, an idea for now): beside "Preuzmi video" a second button "Objavi": she ticks the networks, picks now or a day and an hour, and the server posts it. It uses the publishing below; nothing goes out without her press.

**Publish:** after the gate passes, the server posts the video to Instagram Reels, the Facebook page and YouTube Shorts on the profiles she chooses (Nutricentar ZG, Biram zdravlje, Ružica Čerkez), with a caption Hermes writes from the script, at the times she chose when sending (for a series: every day, every other day, or dates she picks). The server's own scheduler publishes at the hour, so no platform scheduling is needed. She gets one mail: "Zakazano: utorak, četvrtak, subota u 18 h". What the platforms allow ([FACTS P1 to P4](../FACTS.md#publishing-later-not-v1)): Instagram and Facebook work for her own accounts without App Review; YouTube must be tested first because its docs disagree; TikTok cannot post publicly from our own tool, so TikTok stays manual (she posts the mailed video) or goes to her TikTok inbox as a draft if TikTok approves the upload scope. The gate and shadow mode stay in front of every post, and nothing is posted before she has seen the video (she approves it in the app or by mail; decided when this starts).

**Learn:** every Sunday evening a Telegram message to Jure: new followers and views per platform, each new video against the previous ones ([FACTS P5](../FACTS.md#publishing-later-not-v1) for TikTok). Later Hermes' reading of why some videos worked better goes back into the skill as proposals for Jure, never applied by itself.

## v2 backlog (not now)
- Prop tags on the cover (D10)
- Private link delivery for long videos (D4)
- Move the server host to a cloud machine
