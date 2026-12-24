# Architecture

## 1. Overview

```mermaid
flowchart LR
  subgraph Mom["Mom's Windows laptop (Croatia)"]
    CAM[Pocket 3 via USB C] --> CL[Mama Uploader client]
    CL --> LD[("Videos\Nutricentar")]
  end
  subgraph Net[Tailscale tailnet]
    CL -- "HTTPS chunked upload, port 8787" --> IN
  end
  subgraph Srv["Server host: Ubuntu 24.04 (D8: old laptop at mom's or ProBook)"]
    IN[inbox API] --> Q[("SQLite job queue")]
    Q --> W[worker]
    W -- "prepared job" --> HE["Hermes, profile mama"]
    HE -- "decision.json, config.json" --> W
    W -- "plan, render" --> ED[mama_video.py editor]
    W -- "mamactl submit" --> G{gate}
    W --> DATA[("/data/jobs")]
  end
  HE -- "thinks and looks" --> NB["Nebius Token Factory: vision model"]
  G -- "independent image checks" --> NB
  G -- "pass: SMTP" --> GM["Gmail sender account"] --> MOM["Mom's inbox"]
  W -- Bot API --> TG[Telegram to Jure]
  W -- ping --> HC["Healthchecks.io (optional)"]
```

Three parts, one contract between each:

| Part | Runs on | Talks to | Contract |
|---|---|---|---|
| Client | Mom's laptop | Inbox API | [`contracts/manifest.schema.json`](../contracts/manifest.schema.json) and the upload API below |
| Server (inbox + worker + gate) | Jure's server | Hermes, Nebius, Gmail, Telegram | job states below |
| Hermes (profile `mama`) | Jure's server, started by the worker | editor `plan` only | [`skills/mama-video-auto`](../skills/mama-video-auto/SKILL.md), `decision.json` = [`contracts/edit_decision.schema.json`](../contracts/edit_decision.schema.json) |
| Editor | Server, called by the worker (join, analyze, candidates, plan, render) and by Hermes (plan) | files only | `config.json` |

Design rule (decision D3, revised 4 Dec 2026): **Hermes decides, code renders and guards.** The worker does everything that is always the same (join, transcribe, find smiling frames, render, check, send). Hermes makes the judgement like Claude does today with the `mama-video` skill: it decides title, cuts and cover, runs `plan`, looks at the cover and the preview, writes `decision.json` and `config.json`, and ends. The worker then runs `plan` again itself, renders, and runs the gate (`mamactl submit`), which sends the mail only when the code checks pass. Hermes has no way to mail anyone.

## 2. Client: Mama Uploader

- Python 3.12, `pywebview` window, `psutil`, `requests`. Packaged to one `MamaUploader.exe` with PyInstaller by GitHub Actions (`windows-latest`). Decision D13.
- **Window:** a small window (about 960 x 640) that opens by itself when the camera is detected. Its screens are one local HTML page in `client/ui/`, drawn by Microsoft Edge WebView2, which is part of Windows 11 ([FACTS W1](FACTS.md#moms-app-window)); Python and the page talk through pywebview's JS API. Look and tokens: [`client/ui/DESIGN.md`](../client/ui/DESIGN.md), taken from nutricentarzg.com. Texts: only from [UX_COPY_HR.md](UX_COPY_HR.md).
- **Greeting:** by the laptop clock ("Dobro jutro, mama" 05 to 11, "Bok, mama" 11 to 18, "Dobra večer, mama" 18 to 05); the question under it changes once a day from a fixed list (UX_COPY_HR E2). No model, no network.
- **Text or files:** every text field takes typed or pasted text, a dropped file, or a file chosen in the normal Windows Open dialog ([FACTS W2, W3](FACTS.md#moms-app-window)). Accepted: `.docx` and `.txt`. Files travel in the package unchanged (`attachments` in the manifest); the server turns `.docx` into text with `python-docx`, so the client needs no document library.
- **Progress:** one bar that always moves (a light sweep runs along the filled part even while a chunk is waiting), the clip being sent ("Šaljem 5. od 8 snimaka"), percent and minutes left.
- Installed by `install.ps1` into `%LOCALAPPDATA%\MamaUploader\`, shortcut in the Startup folder. Config `client.toml` (server URL, device token) next to the exe.
- Detection, every 2 s:
  - **camera on USB:** a USB device from DJI is present (Windows PnP list; DJI's USB vendor id `2CA3` appears in DJI's Windows driver lists; the Pocket 3's own ids are recorded in Block 5.3, [FACTS D6](FACTS.md#dji-osmo-pocket-3)). Present but no drive for 20 s means mom picked Webcam or Cancel: screen E1.
  - **camera as a drive:** a removable drive with `DCIM\**\*.MP4`. The exact folder and file names of the Pocket 3 are confirmed in Block 5.3 and then hard coded.
- **Which drive counts as the camera:** a removable drive whose folders and file names are the Pocket 3's (`DCIM\DJI_...`, `DJI_..._D.MP4`, exact names fixed in Block 5.3). That covers the camera on its USB cable and its microSD card in a card reader (the fallback in R2), and ignores everything else: other USB sticks, phones, other cameras. Developer mode (`dev_mode = true` in `client.toml`) also takes the fake camera stick of Block 5.1.
- **Always running:** `install.ps1` puts a shortcut in her Startup folder, so the app starts with Windows, hidden, and only shows its window when the camera appears. One instance at a time.
- Keeps the PC awake while busy: `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)`.
- Only `.MP4` clips are copied. Sidecar files (for example `.LRF` proxies, if present) are deleted together with their clip during the wipe and never uploaded.

### Client state machine

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> WaitTransfer: camera on USB, no drive yet
  WaitTransfer --> Detected: drive appears
  WaitTransfer --> Idle: unplugged
  Idle --> Detected: drive appears
  Detected --> AskKind: Što šalješ?
  AskKind --> AskScript: Jedan video, Serijal or Recept
  AskScript --> CopyLocal: Pošalji
  CopyLocal --> VerifyLocal
  VerifyLocal --> Upload
  Upload --> ServerVerify
  ServerVerify --> WipeCamera: receipt hashes match
  WipeCamera --> Done
  Upload --> Deferred: retries exhausted
  Deferred --> Idle: show E5, camera NOT wiped
  Done --> Idle
```

Package on disk: `Videos\Nutricentar\2026-12-27_1830\` with the clips, `skripta.txt`, `prilozi\` (files she attached, unchanged), `manifest.json`, `state.json` (client side status: `local_ok`, `uploaded`, `confirmed`).

On every start, and every 15 minutes while running, the client uploads packages that are not `confirmed`. On the next camera connection, any clip on the camera whose hash is in a confirmed package is wiped without asking.

### Client numbers

| Setting | Value |
|---|---|
| Chunk size | 8 MB |
| Retries per chunk | 5, waiting 10 s, 30 s, 1 min, 2 min, 5 min |
| Give up and show E5 | after the 5th failed retry of one chunk, or when `/v1/health` fails for 10 min |
| Free space needed before copying | clip sizes plus 2 GB |
| Report to the server | at start and every hour while running (`/v1/devices/report`) |
| Update check | at start (`/v1/client/latest`) |

### Report and remote update

Jure is in Berlin and mom's laptop is in Croatia, so the client must never need a visit after installation.
- **Report:** the client posts its version, pending packages, free disk space and its last 50 log lines. `mamactl devices` shows them; if mom's laptop has not reported for 7 days, Jure gets a Telegram notice.
- **Update, without touching her laptop:**
  1. Jure pushes a tag `client-v0.3.0`. GitHub Actions builds `MamaUploader.exe` and attaches it to that GitHub release (only on these tags, FACTS B6).
  2. The server's daily `mamactl maintenance --apply` runs `mamactl client sync`: it reads the newest non draft `client-v*` release of the public repo through the GitHub REST API (no login; `GITHUB_TOKEN` only raises the limit, [FACTS B9](FACTS.md#build-machine-server-host-ci)), downloads `MamaUploader.exe`, checks it against the release's `MamaUploader.exe.sha256`, and publishes it in `/data/client/` with its SHA 256 (the version before stays for a client that falls back). `mamactl client publish <exe> --version X` does the same by hand, for an immediate update.
  3. The client (`client/mama_uploader/update.py`) reports and asks `/v1/client/latest` one minute after start and every hour. A newer version is downloaded over Tailscale into `update/` (a broken download goes on where it stopped), its size and hash checked, and the app switches only while idle: no camera window, nothing being copied or sent. Switching renames the running `MamaUploader.exe` to `MamaUploader.old.exe`, puts the new exe in its place, hands over the single instance lock and starts it with `--after-update`; the new version confirms once it watches for the camera, then the old process exits. No confirmation within 60 s: the old exe is put back, the version is remembered as bad and never tried again, and the next report says so (`mamactl devices`).

## 3. Upload API (inbox)

FastAPI, bound to the server's Tailscale IP only, port 8787. Every request carries `Authorization: Bearer <device token>`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/packages` | body: manifest; returns `package_id` (client chosen ULID, idempotent) |
| `HEAD` | `/v1/packages/{id}/files/{name}` | returns `Upload-Offset` (bytes already stored) |
| `PATCH` | `/v1/packages/{id}/files/{name}` | headers `Upload-Offset`; body is the next chunk (8 MB) |
| `POST` | `/v1/packages/{id}/finalize` | server hashes every file, compares with manifest, enqueues the job; returns receipt `{file: sha256}` |
| `GET` | `/v1/health` | liveness for the client before it starts uploading |
| `POST` | `/v1/devices/report` | client version, pending packages, free disk, last log lines |
| `GET` | `/v1/client/latest` | newest client version and its SHA 256 |
| `GET` | `/v1/client/download/{version}` | the exe |
| `GET` | `/v1/videos` | "Moji videi" (D23): this device's videos, newest first: title, version, Gotov, Radim (with the step 1 to 4) or Zadržan; a video in shadow mode has no version until Jure releases it (D24) |
| `GET` | `/v1/videos/{job}?n=` | versions, the map of version n (`pipeline/timeline.py`), her changes, whether she can change it and rounds left today |
| `GET` | `/v1/videos/{job}/v/{n}/download` | the full quality file (`out_hd.mp4`, E28; `out.mp4` for a version without one) for "Preuzmi video" |
| `GET` | `/v1/videos/{job}/v/{n}/video`, `/cover` | that version's `out.mp4` and first frame (the app keeps a copy and plays it from disk) |
| `POST` | `/v1/videos/{job}/changes` | `{"version", "items"}`: `pipeline/changes.submit`; `409` with a sentence for her screen when a change cannot be made |
| `POST` | `/v1/videos/{job}/restore` | `{"version"}`: that version becomes the newest again and is mailed |

Finalize is idempotent: calling it twice returns the same receipt and does not create a second job. One package is one job, whatever its kind (decision D1); a series job ends with one video per part.

Errors: `401` bad token, `409` manifest differs from an existing package id, `422` hash mismatch at finalize (the client uploads that file again from offset 0), `507` server disk full (the client defers, the server alerts Jure).

## 4. Server layout

```
/data/
  inbox/<package_id>/          raw upload, removed after the job copied it
  jobs/<job_id>/
    package/                   clips, skripta.txt, manifest.json
    src.mp4                    joined source (editor `join`)
    work/                      editor artefacts (tr.json, regions.json, sheets, subs.ass, plan.json, captions.json ...)
    work/gate/                 frames the gate cut from out.mp4
    task.md                    what the worker asked Hermes to do
    decision.json              Hermes' decision, validated by the gate
    config.json                editor config written by Hermes
    checks.json                results of every gate check
    out.mp4                    final video
    hermes.log                 Hermes' full session output
    job.log
  queue.sqlite
  finals/<date>_<slug>.mp4     copy of each delivered video
```

### Database (`queue.sqlite`)

| Table | Columns |
|---|---|
| `devices` | `name`, `token_hash`, `created_at`, `last_report_at`, `last_report_json` |
| `packages` | `id`, `device`, `manifest_json`, `received_at`, `finalized_at` |
| `jobs` | `id`, `package_id`, `video_index`, `state`, `mode`, `title`, `hold_reason`, `created_at`, `updated_at` |
| `stages` | `job_id`, `name`, `status` (`pending`, `running`, `done`, `failed`), `attempts`, `started_at`, `finished_at`, `error` |
| `settings` | `key`, `value` (for example `mode`) |

## 5. Job pipeline

One job at a time (the editor must never run Whisper and a render at the same time). Each stage writes its outputs under a temporary name and renames them when they are complete, then records itself in SQLite, so a crash resumes at the stage that was running and never trusts a half written file.

```mermaid
flowchart TD
  R[received] --> P["prepare: join clips, probe streams"]
  P --> A["analyze: whisper, regions, contact sheets"]
  A --> C["candidates: face scan, smile frames"]
  C --> D["hermes: the session writes decision.json and config.json, then ends"]
  D --> RN["render: out.mp4"]
  RN --> G["gate and send (send.submit): rules and measurements on out.mp4"]
  G -->|pass| DEL["version v<n>, mail with a one-time review link, Telegram"]
  G -->|fail, first time| D
  G -->|fail again| H["held: needs Jure"]
  D -->|hold, no decision, or 60 min| H
  DEL --> DONE[done]
  DONE -->|review page: Napravi v<n+1>| RV[revise]
  RV --> D
  H --> N["Telegram to Jure; in auto mode mail mom: video kasni"]
```

The stage names above are what the code runs (`stages.ORDER`: prepare, analyze, candidates, hermes, render; then
`send.submit`). The rows `check` and `gate` below, and the state `gate_retry`, describe the planned split of the
gate around the render; today one gate runs after the render (section 7, "What runs today").

| Stage | Who | Does | Writes | Typical time (build machine; an old laptop can take 2 to 3 times longer) |
|---|---|---|---|---|
| prepare | worker | copy package into the job folder, write the text of each attached `.docx` or `.txt` to `package/prilozi/<name>.txt` (an unreadable file holds the job with `attachment_unreadable`), `ffprobe` every clip (held with `stream_format` if not 1080x1920), `mama_video.py join` in recording order | `src.mp4`, `prilozi/*.txt` | < 1 min |
| analyze | worker | `mama_video.py analyze src.mp4` (faster whisper, int8, CPU) | `work/tr.json`, `work/regions.json`, `work/sheet_*.png` | 3 to 6 min for 1 to 2 min of speech |
| candidates | worker | provisional `config.json` (`start` 0, `end` = duration, `provisional: true`), `mama_video.py candidates` | `work/candidates.png` | 1 min |
| hermes (decide) | Hermes | follows `skills/mama-video-auto`: writes `decision.json` and `config.json`, runs `assemble` if needed and `plan`, looks at `first_frame.png` and `preview.png`, fixes them, ends. It does not render and does not send (D3) | `decision.json`, `config.json`, `work/hermes.log` | 5 to 15 min |
| check (planned, not built) | worker | runs `plan` itself (fresh `first_frame.png`, `preview.png`, `plan.json`, `captions.json`, E4), then the gate's checks before the render (section 7) | `work/checks_before.json` | 1 min |
| render | worker | `mama_video.py render config.json` (a series: once per part) | `out.mp4` (`out_<n>.mp4`) | 10 to 40 min, less after E11 |
| gate | worker, `send.submit` (the same code as `mamactl submit`) | `gate.check` on config, decision, transcript and `out.mp4` (section 7, what runs today); on a pass keeps `versions/v<n>/` and mails the video with a one-time review link (`gate.mail`, `review.link`) | `work/gate_reasons.json`, `versions/v<n>/` | < 2 min |

Retries: prepare, analyze, candidates and render are tried again up to 2 times with a growing wait, then the job is `failed`. The gate's first refusal moves the job to `needs_fix` and starts one new Hermes session with the reasons in `task.md`; the second refusal holds the job. Under D3 that repair session only writes a new decision and config; when it rewrote both, `advance()` renders it and runs the gate once more with the state still `needs_fix`, so a second refusal holds the job (`send.submit`) instead of starting a third session. A repair session that rewrites nothing is held. Planned, not built: a vision model that gives no valid answer moves the job to `gate_retry`, asked again every 10 minutes, up to 6 times, then held.

### Job states

| State | Meaning | Moved on by |
|---|---|---|
| `received` | the package is complete on the server | worker |
| `prepare`, `analyze`, `candidates`, `hermes`, `render` | that stage is running; after a crash or restart the worker starts it again from its missing output (a config newer than `out.mp4` renders again) | worker |
| `prepared`, `analyzed` | that stage finished | worker |
| `needs_fix` | the gate refused once; one new Hermes session decides again with the reasons, then the worker renders and runs the gate once more; a second refusal holds the job | worker |
| `split` | a series package is being divided into its parts (D26) | worker |
| `parts` | a series package was divided; every part is a job of its own (`<package>-1`, `-2`, ...). Nobody sees this job any more | nobody |
| `gate` | the video is rendered and the vision model did not answer; asked again every 10 minutes for 12 hours, nothing else is repeated | worker |
| `checked` | the gate passed but the mail failed | Jure: `mamactl resend` |
| `held` | needs Jure; the reason is in `hold_reason` | Jure: `mamactl retry` or `approve` |
| `failed` | a stage failed three times | Jure: `mamactl retry` |
| `done` | the video was mailed | nobody, or a new version is asked for on the review page |
| `revise` | the next version was asked for on the review page (D16), by Jure, or by mom in "Moji videi" with a change that needs judgment (D23); one new Hermes session with the corrections comes next, then the worker renders, gates and mails it as `v<n+1>` | worker |
| `rerender` | mom's changes in "Moji videi" that code made exactly (title, captions, sound, removing a graphic or the image, D23): no Hermes session; the worker renders (only the final mix when `config.json` says `mix_only`), runs the gate and mails `v<n+1>` | worker |

Every move into `done`, `checked`, `held` or `failed` sends Jure a Telegram message with the job id and the reason.

### Versions and the review page (decision D16)

Every video that passes the gate is kept as `versions/v<n>/` in the job folder before it is mailed: `config.json` and `decision.json` (what made it), `plan.json` and `captions.json` (the timeline as data, editor change E4: every kept source interval with its place in the output, every word with its output time), `out.mp4`, `first_frame.png` and `meta.json` (when, who, why). When mom downloads the newest version, `versions.keep_newest` deletes the older ones and keeps their `config.json`, `decision.json` and `meta.json` in `versions/history/v<n>/` (D25, `POST /v1/videos/{job}/keep`); nothing else in `versions/` is changed or deleted by the pipeline.

The inbox also serves a review page (`server/inbox/review_routes.py`), so it is reachable only over Tailscale:

```text
end of every video mail  ->  link valid 30 days, can be opened again  --+
                                                                           +->  /review (session cookie, 30 days)
mamactl review-link      ->  one time link, 10 minutes  -------------------+
/review/<job>        player with one tab per version, a timeline with the cuts, the words to click,
                     comments pinned to a second, "Napravi v<n+1>"
```

Both links come from `review.link` (a code from `review.new_code`, swapped for a cookie by `/review/login`), so
the mail and `mamactl review-link` cannot drift apart; only the lifetime differs (`review.MAIL_LINK_DAYS` and
`one_time=False` for the mail). `gate.mail` appends it to every video mail, and in `auto` mode that mail goes to
mom, so she can pin the second that is wrong herself. A device token does not open the page.

"Napravi v<n+1>" calls `review.request_revision`: the open comments become sent and the job moves to `revise`. The worker starts one new Hermes session; `task.md` lists every correction with the second in the old version, the source second it comes from (worked out from `plan.json`) and the words she says there, and the skill section "Corrections" tells Hermes to change only those places and end. The session's new config is newer than `out.mp4`, so the worker renders it, runs the gate and mails it as the next version, with the corrections as its note and a new link. Changing one cut still needs one render of the whole video, but no decision is made again.

Known limit (13 Dec 2026): the page answers only on the tailnet, so the link works on mom's laptop, not on a phone outside it. (The mailed code was a 10 minute one time code until 13 Dec, dead by the time she read the mail; it now lives 30 days and survives being opened, and an expired page tells her to open her latest video mail.)

Later (D16, option C): try `v2` (FACTS P7) on the Linux server host as a second viewer; never `v2 push` mom's footage.

Modes (`mamactl mode shadow|auto`): in `shadow`, a passed gate mails Jure only, and Jure forwards. In `auto`, it mails mom and sends a notice to Jure. Self test jobs (device `selftest`) mail Jure in both modes: mom gets a mail only when the pipeline and the job itself are both in `auto`.

### Planned on 12 December (D17 to D19)

```text
received -> prepare -> analyze -> candidates -> Hermes A (decide) -> render (worker, in layers)
         -> stills -> Hermes B (verify: review.json) + quality.py (quality.json) -> gate (both keys) -> send
                                    ^ one way back to A with the reasons; a second failure holds the job
```

- Hermes A ends with `decision.json` and `config.json`; the worker renders; Hermes B checks the stills against `references/checklist.md` (D17).
- `quality.py` measures the whole video against `assets/brand/quality.json`; the gate needs `review.json` and `quality.json` to pass (D17).
- Brand layers (name tag, booking cards, 2 s outro, music beds) come from `assets/brand/`, checked by hash (D18). Render layers: cuts and zoom, voice, text plus brand plus mix, each reused while its inputs do not change (D18).
- Mom's changes come from "Moji videi" in her app (D23, which replaces the mail replies of D19 for now): code changes go to `rerender`, the rest to `revise`, both through the same versions and gate.

## 6. Decide step: Hermes

The worker starts Hermes headless, once per attempt, in the job folder:

```bash
hermes -p mama chat --oneshot -Q --query-file task.md -s mama-video-auto --max-turns 120 --run-budget 2700
```

Flags from the Hermes CLI reference ([FACTS H1, H2, H7, H14](FACTS.md#hermes-agent)): `-p` picks the profile and is a global option, so it goes before `chat`; `--oneshot` answers and exits (since Hermes 0.21 a bare `-q` on a terminal stays open); `-Q` prints only the final answer; `--query-file` reads the task; `-s` preloads the skill; `--max-turns` limits tool calls; `-m` names another model for the one fallback run. The worker also passes `--run-budget` (a wall clock budget, in the source but not in the CLI reference, H14) and, when Hermes refuses it, runs the same job once more without it. Block 2.1 checks them against `hermes chat --help` on the installed version.

- `task.md` is written by the worker (`server/pipeline/stages.py`): job id, `skill_dir` (the skill folder in the repo: `tools/profile.py` installs `SKILL.md` alone into the profile, so `references/` with golden-set and the style files, and `scripts/`, are read from there), the **kind** (`single`, `series` with its name and number of parts, or `recipe` with its name), the paths of the inputs and of the editor with forward slashes (Hermes' shell on Windows is Git Bash), the mode, and, on a second chance, the gate's reasons.
- **Kinds** (decision D1):
  - `single`: one video from one recording session.
  - `series`: N parts on one topic, recorded in one session. Hermes assigns the clips to parts by the part scripts, or by what is said in the transcript when there are no scripts, and writes one `decision_<n>.json` and `config_<n>.json` per part with the series label (for example "PROBAVA 2/4"). The worker renders `out_1.mp4` to `out_N.mp4` and sends the series only when every part passes.
  - `recipe`: one video from many shots (talking intro and outro, overhead steps). Hermes orders the shots, speeds up slow wordless parts (E10) and shows amounts as notes, following the skill's "Recipe videos" rules.
- **Profile `mama`**: its own config and memory, separate from Alfred. One Nebius Token Factory model for everything ([FACTS H15, N3](FACTS.md#hermes-agent), decision D21):
  - main model: `deepseek-ai/DeepSeek-V4.1-Flash-1017`, with **tool calling** (Hermes works through tools) and image input
  - vision: `model.supports_vision: true` and `agent.image_input_mode: native`, so `vision_analyze` puts the pixels of `first_frame.png` and `preview.png` in front of the editing model itself. `auxiliary.vision` names the same model, only as a fallback describer; the gate asks the same model directly
  - toolsets: terminal, file, vision and skills only. No mail, messaging, browser or web tools.
- **Approvals**: in a `--oneshot` run nobody can approve. Hermes' default `approvals.single_query_mode: deny` blocks a dangerous command and the agent must find another way, so a job never hangs waiting ([FACTS H6](FACTS.md#hermes-agent)). The profile also gets an `approvals.deny` list that even `--yolo` cannot override. Never run the worker's Hermes with `--yolo`.
- **Isolation** ([FACTS H3](FACTS.md#hermes-agent)): a Hermes profile is not a sandbox. Hermes runs as the same user as the worker, on the server host too: started without any secret in its environment, with no mail, messaging or web tools and with an `approvals.deny` list. It ends by writing `decision.json`; the worker renders, checks and sends. **Not built:** the separate Linux user `mamaedit` this page described until 22 Dec 2026. `bootstrap.sh` prepared a profile for it, but the worker never started Hermes as that user, so on a real server no video would have been edited (only a fake Hermes ran in CI). As the same user Hermes could read `/etc/mama-pipeline/.env`; a wall between them is a later step.
- **Time limit**: 60 minutes per session. The worker stops Hermes after that and holds the job with `hermes_timeout`. A session that ends without a decision also holds the job.
- **Fake editor for module tests** (`MAMA_FAKE_EDITOR=1` in `.env`): instead of starting Hermes, the decide stage writes a minimal valid `decision.json` and `config.json`, and the render stage copies the first clip as `out.mp4`. Upload, app and Tailscale tests (modules M3 and M4) then finish in minutes and do not depend on Hermes. The gate marks such jobs as fake and they only ever mail Jure. The GitHub Actions jobs use the same switch. Never set in production; `mamactl selftest` refuses to pass while it is on.
- Hermes never asks questions: nobody is there. When unsure it ends with `"hold": true` and a Croatian `hold_reason` in `decision.json` (rules in the skill).
- The skill is the single source of truth for how mom's videos look and how decisions are made. Improving the edits means improving `skills/mama-video-auto/SKILL.md`, then rerunning the golden set. When the skill has to work around an editor bug, the bug becomes a listed editor change and the workaround leaves the skill.

What Hermes reads: `task.md`, `work/tr.json`, `work/regions.json`, `package/manifest.json` (kind, names, scripts), `package/prilozi/*.txt`, `work/sheet_start.png`, `work/sheet_end.png`, `work/candidates.png`, then its own `work/first_frame.png` and `work/preview.png` after `plan`.

## 7. The gate (`mamactl submit`)

The gate is code that the worker runs in two steps. Hermes checks its own work, and the gate checks it again independently: different code, frames that code made (the worker's own `plan` before the render, frames cut from `out.mp4` after it), and image questions sent straight to the vision model without Hermes' reasoning. Its limits come only from the `.env` file, never from the environment of the process that started it. A video reaches mom only if both agree.

### What runs today (`gate.check`, called by `send.submit` after the render)

| Check | Threshold | On a refusal |
|---|---|---|
| decision | not `hold`; `decision.json` passes the schema; `config.json` is not the provisional one, has a title, and its title and subtitle equal the decision's | `needs_fix`, then held |
| speech | at least 5 s of speech regions between `start` and `end`; at least one word inside; the last shown word ends before `end` | same |
| script coverage | at least 70 % of the script's words in the transcript | same |
| caption words | every shown word with p below 0.5 is in `fixes`, `checked_words` or the script | same |
| invented words | no 3 word phrase repeated back to back; no shown word after her last speech region | same |
| file | `out.mp4` exists, at most `MAX_MAIL_MB` (25), video 1080x1920, an audio stream | same |
| length | within 20 s of `end - start` | same |
| loudness | integrated within 1.5 LU of -14 LUFS | same |
| pictures (only with `MAMA_VLM_GATE=1`) | `work/cover.png` smiling, no box over the face on it and on `preview.png`, no hand to the camera on both sheets | same |

Not checked yet: lip sync (`mama_video.py sync`, E15), the planned split around the render below, and the
measurements table at the end of this section.

### Before the render (stage `check`, planned)
| Check | How | Fail action |
|---|---|---|
| decision valid | `decision.json` passes the JSON schema; `config.json` matches it; `config.json` is not the provisional one | back to Hermes |
| speech present | at least 5 s of speech regions | held |
| script coverage | share of script words found in the transcript (normalised); below 0.70 means mom skipped lines. Attached texts count as known words, not for coverage (a written recipe is never read aloud word for word) | held |
| every caption word confirmed | each word in `captions.json` that had p below 0.5 is in the script, an attachment, `fixes` or `checked_words` | back to Hermes |
| no invented words | no phrase of 3 or more words repeated back to back, and no caption word that starts after her last speech region (models add "hvala" in silence) | back to Hermes |
| cover frame | YuNet finds one face at `start`; VLM answers "smiling, eyes open, looking at camera" yes on `first_frame.png` | back to Hermes |
| title length | hook fits 2 lines (editor already shrinks font; check font size >= 80) | back to Hermes |
| overlays clear of face | VLM on `first_frame.png` and `preview.png`: text over face or mouth? | back to Hermes |

### After the render (stage `gate`, planned)
| Check | How | Fail action |
|---|---|---|
| cover survived the render | VLM on the first frame of `out.mp4`: smiling, no text over the face | back to Hermes |
| card clear of face | VLM on the frame of `out.mp4` half a second after the card appears | back to Hermes |
| camera handling at edges | VLM on start and end sheets cut from `out.mp4` (E12): arm reaching for the camera? | back to Hermes |

"Back to Hermes" happens once per job; the second failure holds the job. "Held" is immediate when Hermes cannot fix it (mom skipped lines, no speech). Images per attempt: 2 before the render and 4 after it (decision D15).

VLM questions are asked one image at a time and must be answered with JSON `{"answer": "yes" | "no", "why": "..."}`:
- cover: "Is the woman smiling at the camera with her mouth and eyes, looking into the lens, without blur?"
- overlays: "Does any text or coloured box cover the woman's face or mouth?"
- handling: "Is anyone reaching toward the camera lens to touch, adjust, stop or cover the recording, or is the camera shaking? Holding or showing food to the viewer does not count."

An empty or invalid answer is asked again up to three times; after that the job goes to `gate_retry` (section 5), never to a pass.

### Measurements on `out.mp4`
| Check | Threshold |
|---|---|
| streams | 1 video 1080x1920 30 fps, 1 audio AAC |
| duration | equals the duration in `plan.json` within 0.3 s |
| loudness | integrated -14 LUFS within 1.5 LU (`ebur128`) |
| lip sync | envelope correlation lag within 35 ms (method from the skill, Verify step) |
| size | at most `MAX_MAIL_MB` (25) |
| no silent hole | no gap above 1.0 s without speech or music inside the video |

A failed measurement goes back to Hermes once, like the checks above.

## 8. Delivery

- Dedicated Gmail account for sending, 2 Step Verification on, app password in `.env`, SMTP `smtp.gmail.com:587` STARTTLS.
- One mail per video; a series sends one mail per part, subject from UX_COPY_HR.md.
- Every video mail ends with a link to the review page, valid 30 days (section 5, versions and the review page).
- Attachment only in v1. The editor's size target is lowered from Claude's 28.5 MB to 25 MB (`max_mb` in config, decision D4) because Gmail's SMTP server takes messages up to 35,882,577 bytes after base64 encoding (about 1.37 times the file, FACTS M2).
- If Gmail ever drops app passwords, switch the sender to Gmail API with OAuth; the deliver stage is the only code that changes.

### Graphics and the mirror check (E21, E22)

- **Mirror check:** `prepare` joins the clips, reads the text in six frames as it is and flipped (`server/editor/mirror.py`, RapidOCR on the machine), and joins again with `--hflip` only when the flipped picture clearly reads better. `task.md` says what it decided. No readable text: nothing changes.
- **Graphics:** Hermes writes at most three `graphics` in `decision.json` (kind, words, second). `server/graphics/gfx.py` checks them (her words and numbers, time to read, not over the name tag or the booking card), HyperFrames draws each as a transparent clip of a few seconds, and the editor lays it over the picture in the final mix. Hermes never writes HTML. Anything that fails is left out, with the reason in `work/graphics.json`; the video goes out without it.
- Node comes from pip (`nodejs-wheel`) next to the editor's Python, HyperFrames and GSAP from `package-lock.json`: `python server/graphics/gfx.py install` on Windows and Linux. The weekly health message says when one of the two helpers is off.

## 9. Notifications and monitoring

- Telegram Bot API message to Jure on `done`, `held`, `failed`, with job id, title and the command to retry. Use a dedicated bot or Alfred's bot token.
- Optional: the worker pings a Healthchecks.io check every 5 min; if the server dies, Healthchecks mails Jure. This is the only way to learn about a dead server without mom noticing first.
- Weekly self test (Block 4.2): every Sunday 06:00 `mamactl selftest` uploads golden video 1 through the inbox as device `selftest`, lets Hermes edit it, runs the gate and mails Jure. The Telegram result says pass or fail and how long each stage took. It catches what breaks silently: an expired app password, a renamed model, a full disk, a Hermes update. A self test job is deleted by the next maintenance and is never archived. The worker service does the work when it runs; a lock file (`data/worker.lock`) keeps two workers from taking the same job.

## 10. Security

- Tailscale ACL: `tag:mama-laptop` may reach only `tag:video-server:8787`. Nothing else on Jure's tailnet is visible to mom's laptop.
- Key expiry disabled by hand for both devices: tagging an already logged in device in the admin console does not change its key expiry ([FACTS T1](FACTS.md#mail-tailscale-monitoring)).
- Device token per client in `client.toml`; server stores only its hash.
- Secrets live in the `.env`: `/etc/mama-pipeline/.env`, owned by `root:mama` with mode 640 on the server host, so the services read it and Hermes cannot, `%LOCALAPPDATA%\mama-pipeline\.env` on the Windows build machine; never in git. See `.env.example`.
- Data sent to Nebius: transcript text, script text and still images (contact sheets, candidate frames, cover and preview frames, frames cut from `out.mp4`). No video, no audio. At most 20 images per Hermes session and 6 per gate attempt (decision D15).
- Hermes profile `mama` has no mail, messaging or web tools and runs as the worker's user (a separate `mamaedit` user is not built, see Isolation), started with an environment that holds no secret. It has no way out: it ends by writing `decision.json`, and the worker (user `mama`) renders, checks and sends. The only sudo rule lets the user `mama` start `hermes` as `mamaedit`.
- Hermes' own Nebius key lives in the profile's `.env`; it can spend AI credits but cannot send anything.
- Retention (D21, D22), all only with a finished video that is also in the archive when `ARCHIVE_DIR` is set: raw clips 7 days after `done`; the joined `src.mp4` after 30 days, because the correction link in the mail lives 30 days and needs it; held and failed jobs after 30 days, and only 7 days after a Telegram about them. Finals and versions are kept. A job that fails or is held gives back its render layers (2 to 3 GB) at once; her clips stay, because the camera may already be wiped.

## 11. Deployment

- Linux (target): systemd services on the host, because the worker starts Hermes, which already lives on the host (`~/.hermes`). Files in `server/deploy/`:
  - `mama-inbox.service`: `uvicorn inbox.app:app` from the repo's venv, bound to the Tailscale IP, `Restart=always`
  - `mama-worker.service`: `python -m pipeline.worker`, `Restart=always`, `Nice=10` and `CPUQuota` to leave room for Hermes' other work and Honcho
  - `mama-maintenance.timer`: daily `mamactl maintenance` (retention, disk check, device report age, `mamactl client sync`)
  - `mama-selftest.timer`: weekly `mamactl selftest`, Sunday 06:00
  - `mamactl` is a console script in the venv, linked to `/usr/local/bin/mamactl`
  - install and update: `server/deploy/install.sh` (idempotent: venv, deps, prefetch models, copy units, `systemctl enable --now`; `--whisper-from <folder>` installs a Croatian model already converted on the build machine)
- **Build machine** (Phases 0 to 5): Jure's Windows laptop, directly. Inbox and worker run in two terminals (`mamactl dev` starts the inbox, `mamactl worker` the worker); the app reaches the inbox as `localhost:8787`. From Block 4.3 the inbox binds to the laptop's Tailscale IP and a second device (the MacBook) uploads over Tailscale, the same path mom's laptop uses later; Windows asks once whether Python may accept connections (allow private networks only). Server code is written to run on Windows and Linux.
- **Linux proof in GitHub Actions**: job `server-install` (Block 3.4) runs `install.sh` on a fresh Ubuntu 24.04 with a fake Hermes and a synthetic test clip, checks the services, kills the worker, sees it restart, runs a job to `done`; job `bootstrap` (Block 6.1) runs `bootstrap.sh --ci` twice on a fresh Ubuntu 24.04 and ends with pytest and `mamactl selftest`.
- **Server host** (Blocks 6.1 and 6.2, decision D8): Ubuntu Server 24.04 LTS on the ProBook or on an old laptop at mom's. `server/deploy/bootstrap.sh` turns a fresh install into the server, started by Hermes through `server/deploy/HANDOVER.md`:
  1. system updates, unattended security upgrades, firewall allowing only SSH and Tailscale
  2. checks that Tailscale is logged in (Jure ran `sudo tailscale up` himself in HANDOVER part C); Jure tags it `video-server` in the admin console and disables its key expiry by hand
  3. laptop as a server: lid close ignored (`HandleLidSwitch=ignore`), no suspend, battery kept between 75 and 80 % by `mama-battery.service` where the kernel supports it ([FACTS B7](FACTS.md#build-machine-server-host-ci)); otherwise the report says so and Jure removes the battery if it is removable
  4. ffmpeg, Python venv (with `python-docx`), Whisper and face models prefetched (fonts come with the repo, E7); the Croatian model is converted by `prefetch` (E5) or, on a host with less than 16 GB RAM, taken from the copy made on the build machine
  5. Linux users `mama` (runs both services, owns `/data`) and `mamaedit` with Hermes, profile `mama` (tool calling model, `auxiliary.vision`, skill, `approvals.deny`), and the one sudo rule that lets `mama` start `hermes` as `mamaedit`; only `NEBIUS_API_KEY` and the two model names are copied from `/etc/mama-pipeline/.env` into `mamaedit`'s Hermes settings
  6. checks that `/etc/mama-pipeline/.env` exists, owned by `root:mama` with mode 640, and every key filled (written before by `server/deploy/secrets.sh`, which Jure runs himself, so no secret passes through Hermes); never prints values
  7. `install.sh`: services and timers
  8. `pytest -q tests` and `mamactl selftest`, then a short report (versions, timings, battery limit yes or no)
- **Heals and cleans itself (D20, Block 3.5):** hardware watchdog; Healthchecks ping every 5 minutes; `mama-maintenance.timer` deletes render layers 7 days after `done` and raw clips after 7 (section 10), caps journald at 500 MB, clears caches and old Hermes logs, and guards the disk (below 15 % free: clean and Telegram; below 5 GB: the inbox answers `507`); a weekly health report on Telegram; nightly update from the newest `server-v*` tag with `mamactl selftest` and a rollback to the previous tag on failure; a weekly copy of finals and versions to the archive disk.
- Moving the server host later = run `bootstrap.sh` on the new machine, copy `/data`, move the Tailscale tag and name. The apps do not change because they talk to the tailnet name `video-server`. When the server host is at mom's, her laptop and the server are on the same home network and Tailscale connects them directly, so uploads take minutes.

## 12. CLI: mamactl

```
mamactl status                 every job at a glance; with an id: state and artifacts
mamactl jobs [--last 20]       list jobs with state
mamactl report [job]            timing and failure reason per stage, from stage_runs
mamactl run <job> --stage S     run one stage: prepare, analyze, candidates, decide (one new Hermes session), check, render or gate
mamactl worker [--once]         advance unfinished jobs, one new Hermes process per decide
mamactl show <job>             stages, checks.json, log tail
mamactl retry <job> [--from S] rerun from a stage
mamactl resend <job> [--to jure|mom]
mamactl submit <job>           (worker, or Jure by hand) run the gate on a rendered job; on pass send the video
mamactl hold <job> <reason>    (Jure) stop the job; Hermes holds through decision.json instead
mamactl approve <job>          send a held job's render to mom (if it was rendered)
mamactl e2e <folder>           one folder of clips all the way to a sent video, mailed to Jure only
mamactl selftest [--send]       e2e on SELFTEST_DIR from the .env (weekly timer, and after every update); exit 3 when it is not set
mamactl correction list|add|rule|drop   the notebook of corrections: what Jure and mom corrected and what came of it (D22)
mamactl dev                    build machine only: start the inbox in the foreground (the worker: mamactl worker)
mamactl mode [shadow|auto]      who gets a finished video first; without a word it says which mode it is
mamactl split <job> "1,2 3 4"   a held series: which clips are part 1, 2, 3 (`show` lists what each clip says)
mamactl device add <name>       create a device token for a client
mamactl enqueue <folder> [--kind series --parts N]   turn a local folder into a job (tests, golden set)
mamactl devices [--log]         last report of every client (version, pending, free disk, update result; --log: its last log lines)
mamactl client publish <exe> --version X   make a new client version available for remote update
mamactl client sync             publish the exe of the newest client-v* GitHub release (daily, inside maintenance)
mamactl client status           the published client version and its SHA 256
mamactl maintenance [--apply]   devices silent for 7 days (Telegram), client sync, retention (daily timer); dry run unless --apply
mamactl test-mail | test-telegram | test-llm
mamactl review-link             one time link (10 minutes) that opens the review page in a browser on the tailnet (D16); the mail carries a 30 day one
mamactl versions <job>          the versions of one job, their notes and the open comments
```
