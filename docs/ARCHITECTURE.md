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
    HE --> ED[mama_video.py editor]
    HE -- "mamactl submit" --> G{gate}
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
| Hermes (profile `mama`) | Jure's server, started by the worker | editor, `mamactl submit` | [`skills/mama-video-auto`](../skills/mama-video-auto/SKILL.md), `decision.json` = [`contracts/edit_decision.schema.json`](../contracts/edit_decision.schema.json) |
| Editor | Server, called by Hermes | files only | `config.json` |

Design rule (decision D3): **Hermes edits, code guards.** The worker does the heavy work that is always the same (join, transcribe, find smiling frames). Hermes then edits the video like Claude does today with the `mama-video` skill: it decides title and cuts, looks at the frames, renders, and sends by calling `mamactl submit`. That command is the gate: it sends the mail only when the code checks pass. Hermes can never mail anyone in another way.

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
  2. The server's daily `mamactl maintenance` runs `mamactl client sync`: it downloads the exe of the newest client release with `gh release download --pattern MamaUploader.exe` ([FACTS B8](FACTS.md#build-machine-server-host-ci)), which is already logged in since HANDOVER part C, and publishes it with its SHA 256. `mamactl client publish <exe>` does the same by hand, for an immediate update.
  3. The client asks `/v1/client/latest` at start and every hour while it is idle. A newer version is downloaded over Tailscale, its hash checked, and the app restarts into it only while idle: no window open, nothing being copied or sent. A new version that fails to start falls back to the previous exe, and the report says so.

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

Finalize is idempotent: calling it twice returns the same receipt and does not create a second job. One package is one job, whatever its kind (decision D1); a series job ends with one video per part.

Errors: `401` bad token, `409` manifest differs from an existing package id, `422` hash mismatch at finalize (the client uploads that file again from offset 0), `507` server disk full (the client defers, the server alerts Jure).

## 4. Server layout

```
/data/
  inbox/<package_id>/          raw upload, removed after the job copied it
  jobs/<job_id>/
    package/                   clips, skripta.txt, manifest.json
    src.mp4                    joined source (editor `join`)
    work/                      editor artefacts (tr.json, regions.json, sheets, subs.ass ...)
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

One job at a time (the editor must never run Whisper and a render at the same time). Each stage writes its outputs, then marks itself done in SQLite, so a crash resumes at the stage that was running.

```mermaid
flowchart TD
  R[received] --> P["prepare: join clips, probe streams"]
  P --> A["analyze: whisper, regions, contact sheets"]
  A --> C["candidates: face scan, smile frames"]
  C --> E["edit: Hermes decides, looks, renders"]
  E -->|mamactl submit| G{"gate: rules, image checks, measurements"}
  G -->|pass| DEL["send: mail, Telegram, finals"]
  G -->|fail, first time| E
  G -->|fail again| H["held: needs Jure"]
  E -->|no submit in 60 min, or mamactl hold| H
  DEL --> DONE[done]
  H --> N["Telegram to Jure; in auto mode mail mom: video kasni"]
```

| Stage | Who | Does | Writes | Typical time (build machine; an old laptop can take 2 to 3 times longer) |
|---|---|---|---|---|
| prepare | worker | copy package into the job folder, write the text of each attached `.docx` or `.txt` to `package/prilozi/<name>.txt` (`python-docx`; an unreadable file holds the job with `attachment_unreadable`), `ffprobe` every clip (held with `stream_format` if not 1080x1920), `mama_video.py join` in recording order | `src.mp4`, `prilozi/*.txt` | < 1 min |
| analyze | worker | `mama_video.py analyze src.mp4` (faster whisper, int8, CPU) | `work/tr.json`, `work/regions.json`, `work/sheet_*.png` | 3 to 6 min for 1 to 2 min of speech |
| candidates | worker | provisional `config.json` (`start` 0, `end` = duration), `mama_video.py candidates` | `work/candidates.png` | 1 min |
| edit | Hermes | follows `skills/mama-video-auto`: writes `decision.json` and `config.json`, runs `assemble` if needed, `plan`, looks at `first_frame.png` and `preview.png`, fixes, `render`, then `mamactl submit` | `decision.json`, `config.json`, `out.mp4`, `hermes.log` | 15 to 25 min including the render |
| gate | `mamactl submit` | schema, rules, independent image checks, measurements (section 7) | `checks.json` | < 1 min |
| send | `mamactl submit` after a pass | mail, Telegram, copy to `finals/` | | < 1 min |

Retries: worker stages up to 2 retries with backoff. Hermes gets one second chance after a failed gate, with the reasons in its task. After that the job is `held`.

Modes (`mamactl mode shadow|auto`): in `shadow`, a passed submit mails Jure only, and Jure forwards. In `auto`, it mails mom and sends a notice to Jure. Self test jobs (device `selftest`) mail Jure in both modes.

## 6. Edit step: Hermes

The worker starts Hermes headless, once per job, in the job folder:

```bash
hermes chat -p mama --oneshot -Q --query-file task.md -s mama-video-auto --max-turns 80
```

Flags from the Hermes CLI reference ([FACTS H1, H2, H7](FACTS.md#hermes-agent)): `-p` picks the profile, `--oneshot` answers and exits (since Hermes 0.21 a bare `-q` on a terminal stays open), `-Q` prints only the final answer, `--query-file` reads the task, `-s` preloads the skill, `--max-turns` limits tool calls. Block 2.1 checks them against `hermes chat --help` on the installed version.

- `task.md` is written by `server/pipeline/hermes_edit.py`: job id, the **kind** (`single`, `series` with its name and number of parts, or `recipe` with its name), paths of the inputs, the mode, and, on a second chance, the gate's reasons.
- **Kinds** (decision D1):
  - `single`: one video from one recording session.
  - `series`: N parts on one topic, recorded in one session. Hermes assigns the clips to parts by the part scripts, or by what is said in the transcript when there are no scripts, and renders one video per part with the series label (for example "PROBAVA 2/4"). Outputs `out_1.mp4` to `out_N.mp4`, one `decision_N.json` each.
  - `recipe`: one video from many shots (talking intro and outro, overhead steps). Hermes orders the shots, speeds up slow wordless parts and shows amounts as notes, following the skill's "Recipe videos" rules.
- **Profile `mama`**: its own config and memory, separate from Alfred. Two Nebius Token Factory models ([FACTS H4, N2, N3](FACTS.md#hermes-agent)):
  - main model: a model with **tool calling** (for example Qwen3.5-397B-A17B or Qwen3-30B-A3B-Instruct-2507), because Hermes works through tools
  - `auxiliary.vision`: a **vision** model (for example Qwen2.5-VL-72B-Instruct). With a provider like Nebius, Hermes' `vision_analyze` tool sends each frame to this model and gets a text description back; that is how Hermes "looks" at `first_frame.png` and `preview.png`
  - toolsets: terminal, file, vision and skills only (`-t` or the profile config). No mail, messaging, browser or web tools.
- **Approvals**: in a `--oneshot` run nobody can approve. Hermes' default `approvals.single_query_mode: deny` blocks a dangerous command and the agent must find another way, so a job never hangs waiting ([FACTS H6](FACTS.md#hermes-agent)). The profile also gets an `approvals.deny` list (for example `*rm -rf*`, `*curl*`, `*wget*`, `*ssh*`) that even `--yolo` cannot override. Never run the worker's Hermes with `--yolo`.
- **Isolation** ([FACTS H3](FACTS.md#hermes-agent)): a Hermes profile is not a sandbox. On the server host Hermes runs as its own Linux user `mamaedit`: it can write only `/data/jobs`, read the repo, and cannot read `/etc/mama-pipeline/.env` (mail password, Telegram token). Its only way out is a sudo rule that allows exactly `mamactl submit` and `mamactl hold` as the pipeline user. On the Windows build machine there is no isolation; acceptable because only the golden test videos are there.
- **Time limit**: 60 minutes per attempt. The worker kills Hermes after that and holds the job.
- **Fake editor for module tests** (`MAMA_FAKE_EDITOR=1` in `.env`): instead of starting Hermes, the edit stage copies the first clip as `out.mp4` and writes a minimal valid `decision.json`, then calls `mamactl submit` like Hermes would. Upload, app and Tailscale tests (modules M3 and M4) then finish in minutes and do not depend on Hermes. The gate marks such jobs as fake and they only ever mail Jure. The GitHub Actions jobs use the same switch. Never set in production; `mamactl e2e` refuses to pass while it is on.
- Hermes never asks questions: nobody is there. When unsure it holds the job with `mamactl hold <job> "<reason in Croatian>"` (rules in the skill).
- The skill is the single source of truth for how mom's videos look and how decisions are made. Improving the edits means improving `skills/mama-video-auto/SKILL.md`, then rerunning the golden set.

What Hermes reads: `work/tr.json`, `work/regions.json`, `package/manifest.json` (kind, names, scripts), `work/sheet_start.png`, `work/sheet_end.png`, `work/candidates.png`, then its own `work/first_frame.png` and `work/preview.png` after `plan`.

## 7. The gate (`mamactl submit`)

Hermes checks its own work, and the gate checks it again independently: different code, and image questions sent straight to the vision model without Hermes' reasoning. A video reaches mom only if both agree.

### Rules and image checks
| Check | How | Fail action |
|---|---|---|
| decision valid | `decision.json` passes the JSON schema; `config.json` matches it | back to Hermes |
| speech present | at least 5 s of speech regions | held |
| script coverage | share of script words found in transcript (normalised); below 0.70 means mom skipped lines | held |
| every caption word confirmed | each word with p below 0.5 that stays on screen is in the script, in `fixes` or in `checked_words` | back to Hermes |
| no invented words | no phrase of 3 or more words repeated back to back, and no caption word that starts after her last speech region (models add "hvala" in silence) | back to Hermes |
| cover frame | YuNet finds one face at `start`; VLM answers "smiling, eyes open, looking at camera" yes | back to Hermes |
| title length | hook fits 2 lines (editor already shrinks font; check font size >= 80) | back to Hermes |
| overlays clear of face | VLM on `first_frame.png` and `preview.png`: text over face or mouth? | back to Hermes |
| camera handling at edges | VLM on `sheet_start.png`, `sheet_end.png`: arm reaching for camera inside the kept range? | back to Hermes |

"Back to Hermes" happens once per job; the second failure holds the job. "Held" is immediate because Hermes cannot fix it (mom skipped lines, no speech).

VLM questions are asked one image at a time and must be answered with JSON `{"answer": "yes" | "no", "why": "..."}`:
- cover: "Is the woman in this image smiling at the camera with her mouth and eyes, looking into the lens, with her face not blurred?"
- overlays: "Does any text or coloured box in this image cover the woman's face or mouth?"
- handling: "In any of these frames, is a hand or arm reaching towards the camera, or is the picture shaking as if the camera is being started or stopped? Give the frame timestamps." 

### Measurements on `out.mp4`
| Check | Threshold |
|---|---|
| streams | 1 video 1080x1920 30 fps, 1 audio AAC |
| duration | equals planned duration within 0.3 s |
| loudness | integrated -14 LUFS within 1.5 LU (`ebur128`) |
| lip sync | envelope correlation lag within 35 ms (method from the skill, Verify step) |
| size | at most `MAX_MAIL_MB` (17) |
| no silent hole | no gap above 1.0 s without speech or music inside the video |

A failed measurement goes back to Hermes once, like the checks above.

## 8. Delivery

- Dedicated Gmail account for sending, 2 Step Verification on, app password in `.env`, SMTP `smtp.gmail.com:587` STARTTLS.
- One mail per video; a series sends one mail per part, subject from UX_COPY_HR.md.
- Attachment only in v1. The editor's size target is lowered from 28.5 MB to 17 MB (`max_mb` in config) because Gmail's 25 MB message limit counts the base64 encoded attachment (about 1.37 times the file).
- If Gmail ever drops app passwords, switch the sender to Gmail API with OAuth; the deliver stage is the only code that changes.

## 9. Notifications and monitoring

- Telegram Bot API message to Jure on `done`, `held`, `failed`, with job id, title and the command to retry. Use a dedicated bot or Alfred's bot token.
- Optional: the worker pings a Healthchecks.io check every 5 min; if the server dies, Healthchecks mails Jure. This is the only way to learn about a dead server without mom noticing first.
- Weekly self test (Block 4.2): every Sunday 06:00 `mamactl e2e` uploads golden video 1 through the inbox as device `selftest`, lets Hermes edit it, runs the gate and mails Jure. The Telegram result says pass or fail and how long each stage took. It catches what breaks silently: an expired app password, a renamed model, a full disk, a Hermes update.

## 10. Security

- Tailscale ACL: `tag:mama-laptop` may reach only `tag:video-server:8787`. Nothing else on Jure's tailnet is visible to mom's laptop.
- Key expiry disabled by hand for both devices: tagging an already logged in device in the admin console does not change its key expiry ([FACTS T1](FACTS.md#mail-tailscale-monitoring)).
- Device token per client in `client.toml`; server stores only its hash.
- Secrets live in the `.env`: `/etc/mama-pipeline/.env` with mode 600 on the server host, `%LOCALAPPDATA%\mama-pipeline\.env` on the Windows build machine; never in git. See `.env.example`.
- Data sent to Nebius: transcript text, script text and still images (contact sheets, candidate frames, cover and preview frames). No video.
- Hermes profile `mama` has no mail, messaging or web tools and runs as the Linux user `mamaedit`, which can write only `/data/jobs` and cannot read the `.env`. The only way out is `sudo -u mama mamactl submit` (or `hold`), allowed by one sudo rule; submit runs the gate first.
- Hermes' own Nebius key lives in `mamaedit`'s Hermes `.env`; it can spend AI credits but cannot send anything.
- Retention: raw packages on the server deleted 30 days after `done`; finals kept.

## 11. Deployment

- Linux (target): systemd services on the host, because the worker starts Hermes, which already lives on the host (`~/.hermes`). Files in `server/deploy/`:
  - `mama-inbox.service`: `uvicorn inbox.app:app` from the repo's venv, bound to the Tailscale IP, `Restart=always`
  - `mama-worker.service`: `python -m pipeline.worker`, `Restart=always`, `Nice=10` and `CPUQuota` to leave room for Hermes' other work and Honcho
  - `mama-maintenance.timer`: daily `mamactl maintenance` (retention, disk check, device report age, `mamactl client sync`)
  - `mama-e2e.timer`: weekly `mamactl e2e`, Sunday 06:00
  - `mamactl` is a console script in the venv, linked to `/usr/local/bin/mamactl`
  - install and update: `server/deploy/install.sh` (idempotent: venv, deps, prefetch models, copy units, `systemctl enable --now`; `--whisper-from <folder>` installs a Croatian model already converted on the build machine)
- **Build machine** (Phases 0 to 5): Jure's Windows laptop, directly. Inbox and worker run in two terminals (`mamactl dev` starts both); the app reaches the inbox as `localhost:8787`. From Block 4.3 the inbox binds to the laptop's Tailscale IP and a second device (the MacBook) uploads over Tailscale, the same path mom's laptop uses later; Windows asks once whether Python may accept connections (allow private networks only). Server code is written to run on Windows and Linux.
- **Linux proof in GitHub Actions**: job `server-install` (Block 3.4) runs `install.sh` on a fresh Ubuntu 24.04 with a fake Hermes and a synthetic test clip, checks the services, kills the worker, sees it restart, runs a job to `done`; job `bootstrap` (Block 6.1) runs `bootstrap.sh --ci` twice on a fresh Ubuntu 24.04 and ends with pytest and `mamactl e2e`.
- **Server host** (Blocks 6.1 and 6.2, decision D8): Ubuntu Server 24.04 LTS on the ProBook or on an old laptop at mom's. `server/deploy/bootstrap.sh` turns a fresh install into the server, started by Hermes through `server/deploy/HANDOVER.md`:
  1. system updates, unattended security upgrades, firewall allowing only SSH and Tailscale
  2. checks that Tailscale is logged in (Jure ran `sudo tailscale up` himself in HANDOVER part C); Jure tags it `video-server` in the admin console and disables its key expiry by hand
  3. laptop as a server: lid close ignored (`HandleLidSwitch=ignore`), no suspend, battery charge limited to 75/80 % with TLP only if `tlp-stat -b` shows support for this laptop's vendor ([FACTS B7](FACTS.md#build-machine-server-host-ci)); otherwise the report says so and Jure removes the battery if it is removable
  4. ffmpeg, Python venv (with `python-docx`), Whisper and face models prefetched (fonts come with the repo, E7); the Croatian model is converted by `prefetch` (E5) or, on a host with less than 16 GB RAM, taken from the copy made on the build machine
  5. Linux user `mamaedit` with Hermes, profile `mama` (tool calling model, `auxiliary.vision`, skill, `approvals.deny`), and the sudo rule for `mamactl submit` and `hold`; only `NEBIUS_API_KEY` and the two model names are copied from `/etc/mama-pipeline/.env` into `mamaedit`'s Hermes settings
  6. checks that `/etc/mama-pipeline/.env` exists with mode 600 and every key filled (written before by `server/deploy/secrets.sh`, which Jure runs himself, so no secret passes through Hermes); never prints values
  7. `install.sh`: services and timers
  8. `pytest -q tests` and `mamactl e2e`, then a short report (versions, timings, battery limit yes or no)
- Moving the server host later = run `bootstrap.sh` on the new machine, copy `/data`, move the Tailscale tag and name. The apps do not change because they talk to the tailnet name `video-server`. When the server host is at mom's, her laptop and the server are on the same home network and Tailscale connects them directly, so uploads take minutes.

## 12. CLI: mamactl

```
mamactl status                 every job at a glance; with an id: state and artifacts
mamactl jobs [--last 20]       list jobs with state
mamactl report [job]            timing and failure reason per stage, from stage_runs
mamactl run <job> --stage S     run prepare, analyze, candidates or hermes (one new session)
mamactl worker [--once]         advance unfinished jobs, one new Hermes process per job
mamactl show <job>             stages, checks.json, log tail
mamactl retry <job> [--from S] rerun from a stage
mamactl resend <job> [--to jure|mom]
mamactl submit <job>           (Hermes) run the gate; on pass send the video
mamactl hold <job> <reason>    (Hermes) stop the job and alert Jure
mamactl approve <job>          send a held job's render to mom (if it was rendered)
mamactl e2e                    full self test through the inbox, mails Jure only
mamactl dev                    build machine only: start inbox and worker in the foreground
mamactl mode shadow|auto
mamactl device add <name>       create a device token for a client
mamactl enqueue <folder>       turn a local folder into a job (tests, golden set)
mamactl devices                 last report of every client (version, pending, free disk, errors)
mamactl client publish <exe>    make a new client version available for remote update
mamactl client sync             publish the exe of the newest client-v* GitHub release (daily, inside maintenance)
mamactl maintenance             retention, disk space, device report checks and client sync (daily timer)
mamactl test-mail | test-telegram | test-llm
```
