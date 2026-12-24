# Build guide

How to build the pipeline from zero to "mom gets videos by herself", one block at a time. The same 29 steps on one page, with a picture: [ROADMAP.md](ROADMAP.md). Each block says **where** you work, **who** does what, the **prompt** for the agent, the **commands** you run yourself, and the **check** that proves it is done.

The task lists live in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md). This guide is the "how" for each of them. To see where you are right now:

```bash
python tools/next.py
```

---

## How every block works

1. **Find the block:** `python tools/next.py` prints the next unticked block.
2. **Go to the right machine** (the "Where" row). Everything up to Block 6.1 happens on your Windows laptop (the build machine): open PowerShell in the repo and start the agent there, so it can run what it builds. Linux parts are proven by GitHub Actions. Block 6.2 moves everything to the server host.
3. **Do your part first** if the block has a "You" step (an account, a cable, a camera).
4. **Give the agent the prompt** from the block. Every prompt starts the same way, so the agent reads the rules before it touches anything.
5. **Run the check yourself.** The block is done only when the check passes on your screen and the block's scenarios in [features/](../../features/README.md) pass (`tools/next.py` lists them; `[manual]` ones you check by hand). Not when the agent says so.
6. **Close the block:** the agent ticks the boxes in IMPLEMENTATION_PLAN.md, adds one entry to [BUILD_LOG.md](../BUILD_LOG.md), commits and pushes.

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
> Secrets (app passwords, API keys, tokens) are typed by you into the `.env` file (on Windows `%LOCALAPPDATA%\mama-pipeline\.env`, on the server host `/etc/mama-pipeline/.env`), never pasted into the agent chat and never committed.

### Where things live

| Name | What it is |
|---|---|
| **Build machine** | your Windows laptop, directly on Windows: everything is built and tested here until Block 6.2; Linux parts are proven in GitHub Actions |
| **Server host** | where the pipeline runs for good, decided in D8: the ProBook in Berlin, or an old laptop at mom's in Zagreb. Tailscale name `video-server` |
| **Windows laptop** | the same laptop, Windows side: builds and tests mom's app |
| **Mom's laptop** | Windows, in Croatia, gets the app in Block 6.3 |
| `~/mama-video-pipeline` | this repo, cloned on Windows (and later on the server host) |
| `.env` | all secrets and settings: `%LOCALAPPDATA%\mama-pipeline\.env` on Windows, `/etc/mama-pipeline/.env` (owner `root:mama`, mode 640) on the server host |
| `/data` | jobs, queue, finished videos |
| `~/golden` | old approved mom videos used as tests (single, series, recipe), never in git |

---

## Phase 0: Safe, your keys and your build machine

### Block 0.1: Accounts and keys

| | |
|---|---|
| Step | **1 of 29** |
| Where | any computer, then your Windows laptop |
| Who | You |
| Time | 45 min |
| You need | your phone (2 Step Verification), your Nebius key |

Every later block needs these, and all of them can be done today from Berlin. Details per account: [SETUP section 1](SETUP.md#1-accounts-30-min-from-any-computer).

**You:**
1. **Sender Gmail**: your own Gmail for now (decision D14), 2 Step Verification on, an app password named `mama-pipeline`. It opens your whole Google account, so it goes only into the `.env` on your laptop; if the laptop is ever lost, remove it at Google account, Security, App passwords.
2. **Telegram**: your existing bot and your chat id.
3. **Nebius**: your existing Token Factory key; open the model list, pick one model with tool calling (for example Qwen3.5-397B-A17B) and one vision model (for example Qwen2.5-VL-72B-Instruct). Names change over time, so take them from the live list.
4. **GitHub**: Settings, Billing: budget for paid Actions usage $0.
5. Optional: a **Healthchecks.io** check, period 10 minutes.
6. Type everything into the `.env` yourself:

   ```powershell
   mkdir $env:LOCALAPPDATA\mama-pipeline -Force
   copy $HOME\mama-video-pipeline\.env.example $env:LOCALAPPDATA\mama-pipeline\.env   # after Block 0.2 has cloned the repo
   notepad $env:LOCALAPPDATA\mama-pipeline\.env
   ```

   (If the repo is not cloned yet, keep the values in your password manager and do this step at the end of Block 0.2.)

Leave `DATA_DIR` empty: the inbox already keeps its device token and the stick test job in the default folder `%LOCALAPPDATA%\mama-pipeline\data`.

**Check:** send yourself one mail from the sender account (Gmail web is enough), send your bot a message and get its reply, and see both model names in Nebius' model list.

### Block 0.2: Build machine

| | |
|---|---|
| Step | **2 of 29** |
| Where | your Windows laptop, PowerShell |
| Who | You |
| Time | 1 hour |
| You need | the folder `Documents\CODE university\PROJEKTI\suplementi PALO` on this laptop |

Everything is built here first, directly on Windows, where Hermes already runs. The Linux parts are proven in GitHub Actions, so nothing Linux goes on your laptop.

**You** (PowerShell):

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
winget install --id Git.Git -e
winget install --id GitHub.cli -e
# close and reopen PowerShell, then:
gh auth login
gh repo clone jurecerkez-code/mama-video-pipeline $HOME\mama-video-pipeline
hermes chat --oneshot -q "hello"   # Hermes on Windows answers and exits
```

**The golden set.** Old videos where the RAW recording, her script and the approved final all still exist. Checked on 1 December 2026 in `suplementi PALO` (the RAW files are phone recordings, HEVC, 1920x1080 stored sideways, 30 fps; the approved editor already handled them):

| Golden folder | From | RAW | Script | Final |
|---|---|---|---|---|
| `1` | `histamin` | `VID_20261109_174737.mp4` | `Histaminska intolerancija,tekst uz video.docx` | `Ovo nije mamurluk.mp4` |
| `2` | `eksplozija` | `VID_20261117_163434.mp4` | `Eksplozija od 4X više bolesnih od dijabetesa.docx` | `4X vise bolesnih od dijabetesa.mp4` |
| `3` | `biljni ili zivotinjski proteini` | `VID_20261116_100949.mp4` | `Biljni ili životinjski proteini- tekst.docx` | `Biljni ili zivotinjski proteini.mp4` |
| `4` (no script) | `burnout` | `VID_20261107_155859.mp4` | none | `burnout.mp4` |
| `series-1` | `masnoća serijal\1` to `\4` | one `VID_...mp4` per part | one `.docx` per part | `gotovi videi\Masnoće 1 od 5 ...` to `4 od 5` |
| `recipe-1` | none yet | no recipe RAW exists (leća, heljda, šuškavci have only finals) | | |

For `recipe-1`, ask mom now to record one short recipe the way she would for a video, and to send the **original files**: Google Drive, or WhatsApp "as a document" (as a normal video WhatsApp compresses it). Until it arrives, everything except the recipe half of Block 2.5 can go ahead.

Layout of each folder:

```
~\golden\
  1\            clips\ (the RAW files), skripta.txt (or a photo), final.mp4, notes.md
  2\
  3\
  series-1\     the same, with final_1.mp4 ... final_4.mp4 for the parts
  recipe-1\     the same
```

Copy her scripts as they are (`.docx` is fine); the agent writes `skripta.txt` from them in Block 1.1. `notes.md` is two or three lines from you: what mom asked for, what you changed before and after. Hermes learns most from those.

**Check**

```powershell
ffmpeg -version                      # prints a version
cd $HOME\mama-video-pipeline; python tools\next.py
ls ~\golden                          # 1, 2, 3, 4, series-1 (recipe-1 when mom's recording arrives)
```

---

## Phase 1: Editor, renders on the build machine

### Block 1.1: Install the editor

| | |
|---|---|
| Step | **3 of 29** |
| Where | Build machine (Windows) |
| Who | Agent |
| Time | 1 hour |

**Agent prompt:**

```
On this Windows laptop: create a Python venv with the editor dependencies
from server/editor/README.md, download the Inter fonts (SIL OFL, from the
official rsms/inter release) into server/editor/fonts/, prefetch the
models, and do editor change E7 (fonts loaded from that folder).
Check that every folder in ~\golden follows the layout in
docs/BUILD_GUIDE.md Block 0.2 and tell me what is missing. Where the script
is a .docx, write its text to skripta.txt next to it (keep the .docx). Then run analyze
on ~\golden\1.
```

**Check**

```powershell
ls ~\golden\1\work                    # tr.json, regions.json, sheet_start.png, sheet_end.png
```

Open `sheet_start.png`: thumbnails of the first seconds with timestamps.

### Block 1.2: Reproduce a known video

| | |
|---|---|
| Step | **4 of 29** |
| Where | Build machine (Windows) |
| Who | Agent, you judge |
| Time | 1 hour (render about 10 min) |

**Agent prompt:**

```
Write config.json for ~/golden/1 so it reproduces final.mp4 (same title,
subtitle, start, end, card word), run plan and render, then run
python tools/compare_golden.py --claude ~/golden/1/final.mp4
--hermes ~/golden/1/out.mp4 --claude-dir ~/golden/1
--out ~/golden/1/technical.md --side-by-side ~/golden/1/compare.mp4
and fix every technical difference it reports in the pipeline's settings,
never in the approved editor.
```

**Check:** `explorer ~\golden\1`, open `technical.md` (its verdict says no technical difference) and play `compare.mp4`. Same cuts, captions, banner, music, cover frame.

### Block 1.3: Editor changes

| | |
|---|---|
| Step | **5 of 29** |
| Where | Build machine (Windows) |
| Who | Agent |
| Time | 1 to 2 hours |

**You** (once, about 30 min): the agent writes the current transcript of golden videos 1, 2 and 3 to `~\golden\N\reference.txt`. Open each in Notepad, play the video, and correct every word to exactly what mom says, in standard Croatian spelling. This is the answer key every model is measured against.

**Agent prompt:**

```
Read docs/DECISIONS.md D12 and the "Croatian transcription" rows of
docs/FACTS.md. Implement editor changes E2, E4, E9 to E12, E17 and E18 from
server/editor/README.md (E1, E7, E13 to E16 are done, E3 is dropped,
E8 is not needed). For every change the skill works around today
(skills/mama-video-auto: assemble, speedups, sheets from src.mp4,
transcript holes, inserts), delete the workaround from the skill in the same
commit. For E2: write ~/golden/1..3/reference.txt from the
current transcript and stop until Jure has corrected them. Then convert each
candidate model from D12 to CTranslate2 int8 with ct2-transformers-converter,
transcribe golden 1..3 with the same settings, and write golden/asr_report.md:
word error rate and character error rate per model and video, minutes per
video, the 10 most common errors. Set the winner as the WHISPER_MODEL
default, render golden 1 with it and check the captions stay in sync.
Render ~/golden/1 before and after and prove the output is unchanged except
for the change itself.
```

**Check**

```powershell
ls ~\golden\1\*.mp4                   # new render at most 25 MB (Length column)
type ~\golden\asr_report.md            # lowest word error rate wins, with minutes per video
```

Watch the new `compare.mp4`: looks the same as before.

---

### Block 1.4: Brand kit and outro

| | |
|---|---|
| Step | **6 of 29** |
| Where | Build machine |
| Who | Agent; you and mom approve the outro |
| Time | 1 evening |

Why: the name tag, the booking card and the new outro are the same on every video, so they are drawn once from one file and approved once, not decided again in every job (decision D18). The gate refuses a video whose brand layers differ from the approved files.

**Agent prompt:**

```
Build Block 1.4 from docs/IMPLEMENTATION_PLAN.md and decision D18:
assets/brand/brand.json with every fixed text, colour, font and position
(name tag, booking card bottom and top, outro), tools/make_brand_assets.py
that draws the PNGs and the 2 s outro from it and writes their sha256 into
brand.json, the editor reading these files instead of drawing them, the
outro appended after her last frame, 3 or 4 music beds in assets/brand/music,
and a gate check that every brand layer matches its hash. Render
~/golden/1 before and after; everything but the outro must look the same.
```

**Check**

```powershell
python tools\make_brand_assets.py --preview      # writes assets\brand\preview.png: name tag, both cards, outro
```

Open the preview and the new render of golden video 1. Send the outro frame to mom on WhatsApp; it goes into the kit only after her yes.

---

### Block 1.5: Render in layers

| | |
|---|---|
| Step | **7 of 29** |
| Where | Build machine |
| Who | Agent |
| Time | 1 to 2 evenings |

Why: today every change renders the whole video again, 25 to 40 minutes on your laptop, mostly the zoom pass in Python. A title or caption change should only redo the last layer, and the zoom should run in C (decision D18). This is what makes mom's changes come back in minutes.

**Agent prompt:**

```
Build Block 1.5 from docs/IMPLEMENTATION_PLAN.md and decision D18: render
in three layers (cuts and zoom, voice, text and brand and final mix), each
stored with a fingerprint of its inputs and reused when they did not
change; E11 faster zoom with OpenCV warpAffine instead of the PIL loop.
Prove the picture is the same: SSIM 0.98 or more against the old render of
~/golden/1. Time a full render and a title change alone, before and after,
and write the numbers into docs/BUILD_LOG.md.
```

**Check**

```powershell
python tools\compare_golden.py ~\golden\1\out_old.mp4 ~\golden\1\out.mp4    # SSIM 0.98 or more
```

The BUILD_LOG entry shows both times; a title change is a few minutes.

---

## Phase 2: Brain, Hermes edits like you would

### Block 2.1: Hermes edits one video

| | |
|---|---|
| Step | **8 of 29** |
| Where | Build machine (Windows) |
| Who | You choose the model and put the key in `.env`, the agent builds |
| Time | 1 to 2 evenings |

This is the heart of the project: Hermes doing for mom's videos what Claude does today with the `mama-video` skill, started by the worker, with nobody typing. Decision D3: Hermes decides (title, cuts, cover, `plan`, looking at the frames) and ends; the worker renders and the gate sends.

**You:**
1. Create the `.env` from `.env.example` and fill the Nebius lines (skip if done in Block 0.1): `NEBIUS_API_KEY`, `LLM_TEXT_MODEL=deepseek-ai/DeepSeek-V4.1-Flash-1017` (Hermes' main model: tool calling and image input) and `LLM_VISION_MODEL` with the same name (the gate asks it directly; decision D21, FACTS H15).

   ```powershell
   mkdir $env:LOCALAPPDATA\mama-pipeline
   copy $HOME\mama-video-pipeline\.env.example $env:LOCALAPPDATA\mama-pipeline\.env
   notepad $env:LOCALAPPDATA\mama-pipeline\.env
   ```

2. Check that Hermes really "sees": in a `mama` session ask it to describe `~/golden/1/work/sheet_start.png` with its vision tool. The answer must name what is in the frames (mom, the kitchen, the banner area). Since 14 Dec the editing model sees the pixels itself (`supports_vision: true`, `image_input_mode: native`, [FACTS H15](../FACTS.md#hermes-agent)); `work/hermes.log` shows "Image loaded into your context" for a native look.

**Agent prompt:**

```
Read docs/FACTS.md (Hermes and Nebius rows) first. Create a separate Hermes
profile "mama" (own config and memory, not Alfred's): main model = the
Nebius tool calling model from the .env that also takes images
(FACTS H15: supports_vision true, image_input_mode native), skill skills/mama-video-auto from this repo,
toolsets terminal, file, vision and skills only, approvals.deny list per
docs/ARCHITECTURE.md section 6 (the profile exists: server/hermes/profile).
Then finish the decide stage in server/pipeline/stages.py per section 6
(hermes -p mama chat --oneshot -Q --query-file task.md -s mama-video-auto):
Hermes writes decision.json and config.json, runs plan, looks, and ends; it
holds through "hold": true in decision.json. Remove render, submit, "if Jure
asks" and MAX_MAIL_MB from the skill, make tools/profile.py copy the whole
skill folder (references, scripts), and let scripts/gate_probe.py take its
paths from task.md. Run it on ~/golden/1 and render the decision with the
worker. Check every flag against hermes chat --help on the installed
version (FACTS H14: --run-budget is in the source, not in the CLI reference;
the worker drops it by itself when Hermes refuses it); if one differs, fix
ARCHITECTURE and FACTS.
```

**Check**

```powershell
ls ~\golden\1                          # decision.json, config.json, work\hermes.log, then out.mp4 from the worker
Get-Content ~\golden\1\work\hermes.log -Tail 40   # Hermes read the skill, looked at the frames, ended without rendering
```

Watch `out.mp4`. You typed nothing between starting the worker and the finished video.

### Block 2.2: Look before sending

| | |
|---|---|
| Step | **9 of 29** |
| Where | Build machine |
| Who | Agent; you look at the held copy |
| Time | 1 evening |

Why: the session writes `config.json` without seeing the result, so the video has to be looked at after the render and before the mail. Since D21 that look is the gate itself: it cuts the cover, the booking card and the start and end sheets from `out.mp4` and asks the editing model (DeepSeek V4.1 Flash, which sees images, FACTS H15) fixed questions. A refusal goes to one Hermes repair session with the frames; a second refusal holds the job. A second Hermes session for checking (D17) is dropped.

**Agent prompt:**

```
Build the open task of Block 2.2 from docs/IMPLEMENTATION_PLAN.md and decision
D21: editor change E23, a `faces out.mp4` command that measures her face box
(YuNet, as face_scan does) 0.4 s before and after every cut of plan.json and of
the assemble segments, and writes work/faces.json; the gate refuses a cut where
the face width jumps by more than half or the face leaves the frame. Then make
a copy of ~/golden/1 whose last seconds show her walking to the camera and show
the gate holds it.
```

**Check**

```powershell
cd $HOME\mama-video-pipeline\server; .venv\Scripts\python mamactl.py show <job>    # held, reason "na kraju odlazi iz kadra", task.md lists the frames
```

---

### Block 2.3: Quality card and two keys

| | |
|---|---|
| Step | **10 of 29** |
| Where | Build machine |
| Who | Agent; you look at the cards |
| Time | 1 to 2 evenings |

Why: you want every video technically right, made to convert and easy to follow, not only the brand layers. The code measures what can be measured, Hermes judges what needs eyes, and the mail goes only when both pass (decision D17). The limits come from the videos you already approved.

**Agent prompt:**

```
Build Block 2.3 from docs/IMPLEMENTATION_PLAN.md and decision D17:
server/pipeline/quality.py writing quality.json (the list in the plan),
assets/brand/quality.json with limits measured on the 3 approved golden
finals (their range plus a margin), the gate requiring review.json and
quality.json to pass, and a one screen card in Jure's mail (green, yellow,
red, with the stills). Make three broken copies of golden 1 (8 dB too
quiet, a cut inside a word, the card over her face) and show each fails
on the right line.
```

**Check**

```powershell
cd $HOME\mama-video-pipeline\server; .venv\Scripts\python -m pipeline.quality ~\golden\1\final.mp4    # every line green
```

Open the mail of golden video 1: the card is one screen, the three broken copies are red on the right line.

---

### Block 2.4: Golden comparison

| | |
|---|---|
| Step | **11 of 29** |
| Where | Build machine (Windows) |
| Who | Hermes edits, you judge |
| Time | 1 evening |

**Agent prompt:**

```
Run the decide stage and the worker's render on ~/golden/1, 2 and 3, once
with the main model from the .env and once with a second tool calling model
from the live Nebius list, and write ~/golden/report.md: per video the
approved values next to each model's (title, subtitle, start, end, fixes,
cover frame), minutes per session, and the output of
python tools/compare_golden.py (Claude's final.mp4 against Hermes' out.mp4,
with both folders) including its side by side compare.mp4. Technical
differences come first: make each one go away before judging taste. If
something is off, change only skills/mama-video-auto/SKILL.md and run again.
Keep the better model as LLM_TEXT_MODEL. When I have left corrections on the
review page and asked for a new version, run the worker until that version
exists and add to the report what each correction changed.
```

**You, on the review page** (decision D16):

```powershell
cd $HOME\mama-video-pipeline\server; .venv\Scripts\python mamactl.py review-link   # opens for 10 minutes, once
```

Open the link in a browser (on the server host later: from your phone over Tailscale). For each video: watch it, pause or click the timeline or a word where something is wrong, write what you want in one sentence, collect all comments, then "Napravi v2". The worker gives Hermes your comments with the source second and the words spoken there; Hermes changes only those places, the gate checks it, and v2 appears next to v1. `mamactl versions <job>` lists them in the terminal.

**Check:** open `~/golden/report.md` and the three `compare.mp4`. For each video: would you send Hermes' version to mom as it is? 3 of 3. At least one correction on the review page changed only the places you pointed at.

### Block 2.5: Series and recipes

| | |
|---|---|
| Step | **12 of 29** |
| Where | Build machine (Windows) |
| Who | Hermes edits, you judge |
| Time | 1 to 2 evenings |

Mom sends one of three kinds (decision D1): a single video, a series (several parts on one topic) or a recipe (several shots). The app tells Hermes the kind; Hermes does the rest.

**Agent prompt:**

```
Extend the decide stage, task.md and the worker's render (one out_<n>.mp4
per part, sent only when every part passes) for the kinds series and recipe from
docs/ARCHITECTURE.md section 6 and the skill sections "Series" and "Recipe
videos". Run Hermes on ~/golden/series-1 (once with the part scripts, once
without) and on ~/golden/recipe-1, and add both to ~/golden/report.md.
```

**Check:** the series comes out as the right number of parts, in the right order, each with its label (for example "PROBAVA 2/4"), both with and without scripts. The recipe shows the steps in order, slow parts sped up, amounts as notes. You would send both.


---

## Phase 3: Factory, jobs run, are checked and sent by themselves

### Block 3.1: Queue and stages

| | |
|---|---|
| Step | **13 of 29** |
| Where | Build machine (Windows) |
| Who | Agent |
| Time | 2 evenings |

**Agent prompt:**

```
The queue, the stage runner and mamactl status, jobs, show and retry exist
(BUILD_LOG 4 Dec). Add the stages check and render to the worker per
docs/ARCHITECTURE.md section 5 (decision D3: the worker renders, Hermes only
decides), the job states table there, and mamactl enqueue (section 12).
```

**Check**

```powershell
mamactl enqueue ~\golden\1
mamactl status                        # job moves: prepare, analyze, candidates, hermes, check, render
```

While Whisper runs, stop the worker with Ctrl+C and start it again: the job continues. Do the same while the worker renders. At the end `out.mp4` exists in the job folder under `DATA_DIR` (on Windows by default `%LOCALAPPDATA%\mama-pipeline\data\jobs\<id>\`).

### Block 3.2: The gate

| | |
|---|---|
| Step | **14 of 29** |
| Where | Build machine (Windows) |
| Who | Agent |
| Time | 1 to 2 evenings |

The gate is what lets you trust Hermes without watching: Hermes cannot send at all, the worker runs `mamactl submit`, and submit only sends what passes, judged on frames that code made.

**Agent prompt:**

```
Finish mamactl submit and the gate from docs/ARCHITECTURE.md section 7: the
checks before the render on the worker's own plan, the checks after it on
frames cut from out.mp4 (E12), limits read only from the .env file, the
gate_retry state for a vision model without an answer, the duration against
plan.json, lip sync and silent holes, and the one second chance for Hermes
(a new session with the reasons).
Then make a broken copy of ~/golden/2 with half of skripta.txt missing from
the recording and show that it gets held with a readable reason.
```

**Check**

```powershell
mamactl show <good job>               # every gate check passes
mamactl show <broken job>             # held, reason script_coverage
```

### Block 3.3: Sending and alerts

| | |
|---|---|
| Step | **15 of 29** |
| Where | Build machine (Windows) |
| Who | You make the accounts, the agent builds |
| Time | 1 evening |

**You:** nothing new: the accounts are from Block 0.1 and already in the Windows `.env`. Check that `PIPELINE_MODE=shadow`, so every video goes to you, not to mom.

**Agent prompt:**

```
Make a passed mamactl submit send the mail and the Telegram notice, and add
mamactl test-mail, test-telegram, test-llm (docs/ARCHITECTURE.md sections
8, 9).
```

**Check**

```powershell
mamactl test-mail; mamactl test-telegram; mamactl test-llm
mamactl enqueue ~\golden\3
```

The video Hermes edited arrives in **your** inbox (shadow mode) and Telegram says it is done.

### Block 3.4: Runs by itself (Linux services, proven in GitHub Actions)

| | |
|---|---|
| Step | **16 of 29** |
| Where | Build machine (Windows), results on GitHub |
| Who | Agent |
| Time | 1 to 2 evenings |

This is the "set once" block. The server host runs Linux, your laptop does not, so GitHub proves it on a fresh Ubuntu 24.04 at every push: the same thing that will happen on the server host.

**Agent prompt:**

```
Write server/deploy/ (systemd units, maintenance timer, install.sh) per
docs/ARCHITECTURE.md section 11 and the Healthchecks ping, then add the
GitHub Actions job server-install from docs/IMPLEMENTATION_PLAN.md Block
3.4: fresh ubuntu-24.04, test settings, fake Hermes, a 10 second synthetic
test clip, services active, worker killed and restarted, job done.
```

**Check:** on GitHub, Actions, the latest run: the `server-install` job is green, and its log shows `mama-worker` restarted by systemd after the kill and the test job ending as `done`.

---

### Block 3.5: Heals and cleans itself

| | |
|---|---|
| Step | **17 of 29** |
| Where | GitHub Actions, then the server host |
| Who | Agent |
| Time | 1 to 2 evenings |

Why: the server stays at mom's for a month without you. It must restart what hangs, tell you when it goes silent, clean its own leftovers before the disk fills, and take updates only when the self test passes (decision D20).

**Agent prompt:**

```
Build Block 3.5 from docs/IMPLEMENTATION_PLAN.md and decision D20:
mama-maintenance.timer (cleanup of render layers after 7 days, raw clips
after 7, journald cap 500 MB, caches, old Hermes logs, the disk guard with
Telegram and 507), the hardware watchdog, the Healthchecks ping, a weekly
Telegram health report, the nightly update from the newest server-v* tag
with mamactl selftest and a rollback to the previous tag on failure, and the
weekly copy of finals and versions to the archive disk. Prove each in the
server-install job: fill the disk, push a broken tag, see the report.
```

**Check**

The `server-install` job on GitHub is green with the three new steps (disk cleaned, broken tag rolled back, report sent). On the server host later:

```bash
ssh video-server "systemctl list-timers | grep mama; mamactl maintenance"
```

---

## Phase 4: Door, uploads and the weekly self test

### Block 4.1: Upload

| | |
|---|---|
| Step | **18 of 29** |
| Where | Build machine and Windows |
| Who | Agent; on `localhost` here, Tailscale comes in Block 4.3 |
| Time | 1 to 2 evenings |

Tailscale is not needed yet: the app and the inbox both run on your laptop and talk over `localhost`. The lock down for mom's laptop happens in Block 6.2.

**Agent prompt:**

```
Build the inbox API from docs/ARCHITECTURE.md section 3, mamactl device add,
and client/dev_upload.py. Create a device token for my Windows laptop.
```

**Check** (Windows side, with `client\client.toml` holding the server URL `http://localhost:8787` and the token from `mamactl device add jure-laptop`):

```powershell
pip install requests
python client\dev_upload.py C:\path\to\golden-2-clips
```

Halfway through, stop the inbox with Ctrl+C in its window and start it again after 30 seconds: the upload continues. A job starts on the server and the video arrives by mail.

### Block 4.2: Weekly self test

| | |
|---|---|
| Step | **19 of 29** |
| Where | Build machine (Windows) |
| Who | Agent |
| Time | 1 evening |

Why: things break silently (an app password expires, Nebius renames a model, a Hermes update changes a flag). The self test finds it on a Sunday morning, before mom records on Monday.

**Agent prompt:**

```
Build mamactl selftest and the weekly mama-selftest.timer from docs/ARCHITECTURE.md
sections 9 and 12. Self test jobs must only ever mail Jure.
```

**Check**

```powershell
mamactl selftest                              # PASS, with the time of every stage
```

The weekly timer itself is Linux: the `server-install` job on GitHub checks it is installed and enabled.

Then put a wrong model name in `.env`, run `mamactl selftest` again: FAIL, with a reason that names the model. Put it back.

### Block 4.3: Tailscale path, rehearsed in Berlin

| | |
|---|---|
| Step | **20 of 29** |
| Where | your Windows laptop (server) and the MacBook (pretends to be mom's laptop) |
| Who | You, the agent helps |
| Time | 1 evening |
| You need | Tailscale logged in on both, with your account; Python 3 on the MacBook |

Why: in Zagreb nothing should be new. Here the upload travels over Tailscale from another machine, exactly as it will from mom's laptop, but both machines are on your desk. The Windows laptop is not tagged: it stays your device. Tags and the policy are applied in Zagreb (SETUP section 2).

**You:**
1. On Windows: Tailscale tray icon, Preferences, **Allow incoming connections** on. Note the laptop's Tailscale name (`tailscale status`).
2. In `.env`: `INBOX_BIND=` the laptop's Tailscale IP (`tailscale ip -4`), and `MAMA_FAKE_EDITOR=1` for the first run, so this test does not wait for Hermes.
3. `mamactl dev`. When Windows asks whether Python may accept connections, allow **private networks** only.

**Agent prompt:**

```
Add --server to client/dev_upload.py (default http://video-server:8787)
and a --device-token option. Then give me the exact commands to run on the
MacBook: install requests, copy dev_upload.py and one golden folder, run it
against my Windows laptop's Tailscale name.
```

**Check** (on the MacBook):

```bash
python3 dev_upload.py --server http://<windows-laptop>:8787 --device-token <token> golden/1
# turn the MacBook's Wi-Fi off for 30 seconds in the middle, then on again: the upload resumes
curl -m 5 http://<windows laptop's Wi-Fi IP>:8787/v1/health   # must time out: the inbox listens only on Tailscale
```

The video (with the fake editor: the clip itself) arrives in your inbox. Then set `MAMA_FAKE_EDITOR=0`, send once more and Hermes' edit arrives.

---

## Phase 5: App, mom's Windows app

### Block 5.1: Core without UI

| | |
|---|---|
| Step | **21 of 29** |
| Where | Windows laptop |
| Who | Agent |
| Time | 2 evenings |
| You need | a USB stick |

Already built (BUILD_LOG 1 and 4 Dec): detection, copy and verify, upload with resume, the pending queue, and the wipe after the receipt plus the wipe of already confirmed clips on the next connection. What is left is the check with a stick you may empty.

**You:** make a fake camera on a **second** USB stick, never on the read only test stick: create `DCIM\DJI_001\` and copy 2 short clips from a golden video into it. In `client.toml` set `dev_mode = true` (the client ignores drives that are not a DJI camera) and `wipe_camera = true` (off by default, so the test stick is never emptied). Set `wipe_camera = false` again when you are done.

**Agent prompt:**

```
Read client/README.md. Check the client core (detect, package, upload, wipe)
against Block 5.1 with my second stick and wipe_camera = true, and add the
free space check from docs/ARCHITECTURE.md "Client numbers".
```

**Check:** plug the stick in and send. The window shows copy, verify, upload and "Hvala ti, mama!". Only after the receipt the clips disappear from the stick, and the copy stays in `Videos\Nutricentar`. A job runs on the server.

### Block 5.2: UI and packaging

| | |
|---|---|
| Step | **22 of 29** |
| Where | Windows laptop |
| Who | Agent |
| Time | 2 evenings |

**Agent prompt:**

```
Add the pywebview screens from docs/UX_COPY_HR.md and client/ui/DESIGN.md
(decision D13): greeting by the clock, text or a dropped or chosen .docx/.txt
in every text field, series "poveži sama", the moving progress bar. Keep
awake, D1 grouping, the GitHub Actions build of MamaUploader.exe and
install.ps1 (which checks that WebView2 is present, FACTS W1).
```

**Check:** install from the GitHub release with `install.ps1`, reboot, plug the stick. Without you starting anything, the window opens with the greeting, takes a pasted text and a dragged `.docx`, shows "Ne vadi kameru i ne zatvaraj laptop." with a moving bar, then "Hvala ti, mama!". Every text matches UX_COPY_HR.md.

### Block 5.3: Real camera

| | |
|---|---|
| Step | **23 of 29** |
| Where | Windows laptop |
| Who | You record, the agent adjusts |
| Time | 1 evening |
| You need | the Pocket 3 (a gift for mom: everything is prepared here so she gets it ready to use), a microSD card, your phone with the DJI Mimo app |

**You, once, before anything else:**
1. **microSD card**: the Pocket 3 has no internal storage and the Creator Combo box list has no card. Use a 128 GB card from DJI's recommended list for the Pocket 3, put it in, format it in the camera.
2. **Activate** the camera with the DJI Mimo app on **your** phone (one time; the camera locks itself after a few skipped prompts) and install any **firmware update** it offers. Updates only work through the app, so later ones are yours too, never mom's.
3. **Mic 2**: link the transmitter to the camera once; after that it connects by itself when switched on.

**You:** set the camera per [decision D9](../DECISIONS.md#d9-camera-settings-) (1080p, 9:16, 30 fps, normal colour). Record two clips of 20 seconds talking into the camera. Plug in, choose the file transfer option on the camera screen. Take a photo of that camera screen for screen E1.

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
| Step | **24 of 29** |
| Where | Build machine, then Windows |
| Who | Agent |
| Time | 1 to 2 evenings |

Why: after Christmas you are in Berlin and mom's laptop is in Croatia. A bug in the app must be fixable without a trip, and you must be able to see that her laptop is fine.

**Agent prompt:**

```
Build the device report and the remote client update from
docs/ARCHITECTURE.md section 2 (Report and remote update) and section 3,
with mamactl devices, mamactl client publish and mamactl client sync.
```

**Check**

```powershell
mamactl devices                          # your laptop: version, pending 0, free disk
```

Install the released exe once with `install.ps1` (the update works only for the installed exe, not for `python -m mama_uploader`). Then change `__version__` in `client/mama_uploader/__init__.py`, push a tag `client-v0.2.0`, and on the build machine:

```powershell
cd $HOME\mama-video-pipeline\server; .venv\Scripts\python mamactl.py client sync    # objavljeno: 0.2.0 iz GitHub release client-v0.2.0
.venv\Scripts\python mamactl.py devices                                              # after at most an hour: verzija 0.2.0, update: updated 0.1.0 -> 0.2.0
```

Within the hour the app restarts as the new version without you copying anything (look at the log, `%LOCALAPPDATA%\MamaUploader\mama_uploader.log`). Then publish a broken exe on purpose (`mamactl client publish <some other exe> --version 0.2.1`): the app goes back to 0.2.0 and `mamactl devices` says `update 0.2.1 did not start`.

---

## Phase 6: Mom, server host and install at mom's (Christmas trip)

### Block 6.1: Bootstrap script

| | |
|---|---|
| Step | **25 of 29** |
| Where | Build machine (Windows), results on GitHub |
| Who | Agent |
| Time | 1 to 2 evenings |

The rehearsal for the server host: the same script, on an empty Ubuntu 24.04 that GitHub creates for every run, so nothing surprises you at mom's.

**Agent prompt:**

```
Write server/deploy/bootstrap.sh per docs/ARCHITECTURE.md section 11. It
must be idempotent and never wait for input, so Hermes can run it in the
background. Also write server/deploy/secrets.sh (Jure runs it himself, secrets never
pass through Hermes): with --from FILE it takes only the secret keys
(NEBIUS_API_KEY, LLM_TEXT_MODEL, LLM_VISION_MODEL, SMTP_USER,
SMTP_APP_PASSWORD, MAIL_MOM, MAIL_JURE, TELEGRAM_BOT_TOKEN,
TELEGRAM_CHAT_ID, HEALTHCHECK_URL) from the Windows .env, ignores the
Windows only lines, asks with read -s for any that are missing, sets the
server lines itself (DATA_DIR=/data, PIPELINE_MODE=shadow, INBOX_BIND = this
machine's Tailscale IP), writes /etc/mama-pipeline/.env (owner root:mama, mode 640),
deletes FILE, and prints only the key names it filled, never a value. --ci mode: secrets
from environment, fake Hermes, no Tailscale login. Add the GitHub Actions job
bootstrap: fresh ubuntu-24.04, bootstrap.sh --ci, pytest, mamactl selftest, then
bootstrap.sh --ci a second time with no changes and e2e again. Keep
server/deploy/HANDOVER.md in step with the script.
```

**Check:** on GitHub, Actions: the `bootstrap` job is green. Its log shows the second run reporting nothing to change, and both e2e runs PASS.

### Block 6.2: Server host ready

| | |
|---|---|
| Step | **26 of 29** |
| Where | the server host: an old laptop at mom's, or the ProBook (decision D8) |
| Who | You prepare the machine, Hermes installs everything |
| Time | 1 evening, plus the first e2e run |
| You need | the machine on its charger and on a network cable, a USB stick made in Berlin (HANDOVER part A), your phone, your secrets ready to type |

Everything you built on the build machine moves to the machine that runs it for good. One script does it, started by Hermes, so it is the same every time.

**You:** follow [server/deploy/HANDOVER.md](HANDOVER.md), four parts:
1. **A, in Berlin:** USB stick with Ubuntu Server 24.04 and [autoinstall.yaml](../../server/deploy/autoinstall.yaml) on it.
2. **B, at mom's:** boot from the stick, type `yes`, enter name `video-server`, user and password. Ubuntu installs itself on the wiped disk.
3. **C:** you log in to GitHub and Tailscale (approve both on your phone), type the secrets into `secrets.sh`, install Hermes. Nothing secret passes through Hermes.
4. **D:** one prompt. Hermes runs `server/deploy/bootstrap.sh` (proven in GitHub Actions in Block 6.1) in the background and reports. You type only your sudo password.
5. Then by hand: Tailscale tag, name, key expiry and policy; copy the golden set: `scp -r ~\golden video-server:golden`.

**Check**

```bash
ssh video-server "mamactl selftest"           # PASS, with the time of every stage
ssh video-server "sudo reboot"           # lid closed; wait 3 minutes
ssh video-server "mamactl selftest"           # PASS again, nothing started by hand
```

> [!NOTE]
> **Only if D8 picks the ProBook:** it reported a disk error, so first copy off everything that exists only on it (the Kronike pljačke PostgreSQL database, Honcho's database in Docker, `~/.hermes`, `~/.honcho`, projects) to an external disk, and run `sudo smartctl -a /dev/sda`: attributes 5, 197 and 198 at 0 with only 199 high means the SATA cable or connector; 5, 197 or 198 above 0 means a new SSD before it can be a server. Prompt for Hermes on the ProBook: `Back up every PostgreSQL database (host and Docker, including Honcho) with pg_dump, Docker volumes (stop containers first), ~/.hermes, ~/.honcho, compose files and home projects to <disk>/probook-backup/; restore one dump into a throwaway database and count rows.`

Note the times: an old laptop is slower than your build machine. Up to about an hour per video is fine for a video that arrives by mail.

### Block 6.3: Install at mom's

| | |
|---|---|
| Step | **27 of 29** |
| Where | Mom's laptop, in Croatia |
| Who | You |
| Time | 1 hour plus her first try |

Follow [SETUP sections 4 to 6](SETUP.md#4-moms-laptop-at-her-place-about-45-min) as a checklist: Tailscale with `tag:mama-laptop` and key expiry off, the app from the release (bring `MamaUploader.exe` and `install.ps1` on a USB stick, the repository is private), camera settings, test mail marked "not spam" together with her, the card from [MAMA_KARTICA.md](../MAMA_KARTICA.md) next to the laptop.

**Check:** she records a short video and does everything alone while you watch without helping. Write down every moment she hesitates; afterwards the agent fixes those texts in UX_COPY_HR.md. The video arrives in your inbox (still shadow mode).

---

## Phase 7: Live, shadow to auto

### Block 7.1: Go live

| | |
|---|---|
| Step | **28 of 29** |
| Where | anywhere (Telegram, mail, SSH) |
| Who | You |
| Time | the next 5 real videos |

Each real video arrives to you first. If it is good, forward it to mom. If not, tell the agent what was wrong; it changes only `skills/mama-video-auto/SKILL.md`, then `mamactl retry <job> --from edit`.

After 5 videos in a row that needed no change:

```bash
ssh video-server "mamactl mode auto"
ln -s ~/mama-video-pipeline/skills/mama-pipeline-ops ~/.hermes/skills/mama-pipeline-ops   # where Alfred runs
```

The link gives Alfred (your own Hermes, not the `mama` profile) the operations skill: he runs `mamactl` on the server host over `ssh video-server` and can answer "gdje je mamin video". Check the folder name with `ls ~/.hermes/skills`; if your Hermes keeps skills elsewhere, link it there.

**Check:** the next video goes straight to mom; you get only the Telegram notice.

---

### Block 7.2: Mom changes a finished video in "Moji videi"

| | |
|---|---|
| Step | **29 of 29** |
| Where | Server host and mom's laptop |
| Who | Agent; mom tries it with you |
| Time | 2 evenings |

Why: the review page answers only on Tailscale and lives behind a link in a mail; she already has her app, and the app already reaches the server with its device token. In "Moji videi" she pauses where something is wrong, and the screen offers only what is on screen at that second (decision D23).

**Agent prompt:**

```
Build Block 7.2 from docs/IMPLEMENTATION_PLAN.md and decision D23: the map
of a version (pipeline/timeline.py), the /v1/videos routes with the device
token, the change kinds of pipeline/changes.py (code for title, captions,
sound and removals; Hermes for cuts, graphic text, card and general notes),
the worker state rerender with the fast mix, restore, and the app screens E7
and E8 with soft dark mode. Test each piece as it is used.
```

**Check**

On her laptop: "Moji videi" lists her videos; she pauses on the title, writes a new one and cuts one sentence; version 2 reaches Jure's mail and shows in "Starije verzije" with exactly those two changes as its note.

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
