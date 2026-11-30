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
  subgraph Srv["Server: HP ProBook Linux (bridge: MacBook)"]
    IN[inbox API] --> Q[("SQLite job queue")]
    Q --> W[worker]
    W --> ED[mama_video.py editor]
    W --> DATA[("/data/jobs")]
  end
  W -- "transcript, stills" --> NB["Nebius Token Factory: LLM + VLM"]
  W -- SMTP --> GM["Gmail sender account"] --> MOM["Mom's inbox"]
  W -- Bot API --> TG[Telegram to Jure]
  W -- ping --> HC["Healthchecks.io (optional)"]
```

Three parts, one contract between each:

| Part | Runs on | Talks to | Contract |
|---|---|---|---|
| Client | Mom's laptop | Inbox API | [`contracts/manifest.schema.json`](../contracts/manifest.schema.json) and the upload API below |
| Server (inbox + worker) | Jure's server | Nebius, Gmail, Telegram | job states below |
| Editor | Server, called by worker | files only | `config.json` = [`contracts/edit_decision.schema.json`](../contracts/edit_decision.schema.json) |

Design rule: the worker is a fixed, deterministic pipeline. AI is used in exactly two places (decide, check), each with a JSON schema for its output. No free running agent in the loop. Hermes may observe and operate the pipeline through `mamactl` (see `skills/mama-pipeline-ops`), but it does not drive it.

## 2. Client: Mama Uploader

- Python 3.12, tkinter UI, `psutil`, `requests`. Packaged to one `MamaUploader.exe` with PyInstaller by GitHub Actions (`windows-latest`).
- Installed by `install.ps1` into `%LOCALAPPDATA%\MamaUploader\`, shortcut in the Startup folder. Config `client.toml` (server URL, device token) next to the exe.
- Detection, every 2 s:
  - **camera on USB:** a USB device from DJI is present (Windows PnP list; DJI's USB vendor id, believed to be `0x2CA3`, is confirmed in Block 5.3). Present but no drive for 20 s means mom picked Webcam or Cancel: screen E1.
  - **camera as a drive:** a removable drive with `DCIM\**\*.MP4`. The exact folder and file names of the Pocket 3 are confirmed in Block 5.3 and then hard coded.
- Ignores any drive that is not the camera (USB sticks, phones), except in developer mode (`dev_mode = true` in `client.toml`, used for the fake camera stick in Block 5.1).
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
  Detected --> AskScript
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

Package on disk: `Videos\Nutricentar\2026-12-27_1830\` with the clips, `skripta.txt`, `manifest.json`, `state.json` (client side status: `local_ok`, `uploaded`, `confirmed`).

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
- **Update:** `mamactl client publish MamaUploader.exe` stores a new build on the server with its SHA 256. At start the client compares versions, downloads the new exe over Tailscale, verifies the hash, and swaps it in on the next start. A failed start of the new version falls back to the previous exe.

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

Finalize is idempotent: calling it twice returns the same receipt and does not create a second job. A manifest with several entries in `videos` (decision D1) creates one job per entry.

Errors: `401` bad token, `409` manifest differs from an existing package id, `422` hash mismatch at finalize (the client uploads that file again from offset 0), `507` server disk full (the client defers, the server alerts Jure).

## 4. Server layout

```
/data/
  inbox/<package_id>/          raw upload, removed after the job copied it
  jobs/<job_id>/
    package/                   clips, skripta.txt, manifest.json
    src.mp4                    joined source (editor `join`)
    work/                      editor artefacts (tr.json, regions.json, sheets, subs.ass ...)
    decision.json              validated LLM output
    config.json                editor config derived from decision.json
    checks.json                results of every QC check
    out.mp4                    final video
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

## 5. Job pipeline (worker)

One worker process, one job at a time (the editor must never run Whisper and a render at the same time). Each stage writes its outputs, then marks itself done in SQLite, so a crash resumes at the next stage.

```mermaid
flowchart TD
  R[received] --> P["prepare: join clips, probe streams"]
  P --> A["analyze: whisper, regions, contact sheets"]
  A --> C["candidates: face scan, smile frames"]
  C --> D["decide: LLM + VLM, writes decision.json"]
  D --> PL["plan: first_frame.png, preview.png"]
  PL --> PRE["precheck: rules + VLM on stills"]
  PRE -->|pass| REN[render]
  PRE -->|fail twice| H["held: needs Jure"]
  REN --> POST["postcheck: ffprobe, loudness, lip sync, size"]
  POST -->|pass| DEL["deliver: mail"]
  POST -->|fail| H
  DEL --> DONE[done]
  H --> N["Telegram to Jure; in auto mode mail mom: video kasni"]
```

| Stage | Does | Writes | Typical time on ProBook |
|---|---|---|---|
| prepare | copy package into the job folder, `ffprobe` every clip (fails with `stream_format` if not 1080x1920), `mama_video.py join` in recording order | `src.mp4` | < 1 min |
| analyze | `mama_video.py analyze src.mp4` (faster whisper, int8, CPU) | `work/tr.json`, `work/regions.json`, `work/sheet_*.png` | 3 to 6 min for 1 to 2 min of speech |
| candidates | writes a provisional `config.json` (`start` 0, `end` = duration), runs `mama_video.py candidates` | `work/candidates.png` | 1 min |
| decide | Nebius chat completion with the skill as system prompt, JSON schema validation, one repair try; if `segments` is set, `mama_video.py assemble` | `decision.json`, `config.json` | < 1 min |
| plan | `mama_video.py plan config.json` | `work/plan.json`, `work/first_frame.png`, `work/preview.png` | < 1 min |
| precheck | rules and VLM questions below | `checks.json` | < 1 min |
| render | `mama_video.py render config.json` | `out.mp4` | about 10 min |
| postcheck | measurements below | `checks.json` | < 1 min |
| deliver | mail, Telegram, copy to `finals/` | | < 1 min |

Retries: each stage up to 2 retries with backoff. After that the job is `held`.

Modes (`mamactl mode shadow|auto`): in `shadow`, deliver sends to Jure only, and Jure forwards. In `auto`, deliver sends to mom and a copy notice to Jure.

## 6. Decide step (the only creative AI step)

Input to the model, all text plus a few images:
- transcript with word timings and probabilities (`work/tr.json`), speech regions and pauses
- mom's script and instructions (`skripta.txt`), may be empty
- `work/sheet_start.png`, `work/sheet_end.png` (camera handling)
- `work/candidates.png` (smiling frame candidates with timestamps)

Rules come from [`skills/mama-video-auto/SKILL.md`](../skills/mama-video-auto/SKILL.md); the worker uses that file as the system prompt, so the skill is the single source of truth for both Hermes and the worker.

Output: JSON valid against `contracts/edit_decision.schema.json`. The worker validates it, then maps it 1:1 to the editor `config.json`. Invalid JSON gets one repair attempt, then the stage fails.

Models (names in `.env`, confirmed at setup against the Nebius model list):
- `LLM_TEXT_MODEL`: strongest instruct model available on Token Factory
- `LLM_VISION_MODEL`: a VLM such as Qwen2.5-VL-72B-Instruct

## 7. Quality checks

### Precheck (before render)
| Check | How | Fail action |
|---|---|---|
| speech present | at least 5 s of speech regions | held |
| script coverage | share of script words found in transcript (normalised); below 0.70 means mom skipped lines | held |
| cover frame | YuNet finds one face at `start`; VLM answers "smiling, eyes open, looking at camera" yes | pick next candidate, then held |
| title length | hook fits 2 lines (editor already shrinks font; check font size >= 80) | ask LLM for a shorter title once |
| overlays clear of face | VLM on `first_frame.png` and `preview.png`: text over face or mouth? | held |
| camera handling at edges | VLM on `sheet_start.png`, `sheet_end.png`: arm reaching for camera inside the kept range? | move start or end, replan once |

VLM questions are asked one image at a time and must be answered with JSON `{"answer": "yes" | "no", "why": "..."}`:
- cover: "Is the woman in this image smiling at the camera with her mouth and eyes, looking into the lens, with her face not blurred?"
- overlays: "Does any text or coloured box in this image cover the woman's face or mouth?"
- handling: "In any of these frames, is a hand or arm reaching towards the camera, or is the picture shaking as if the camera is being started or stopped? Give the frame timestamps." 

### Postcheck (after render)
| Check | Threshold |
|---|---|
| streams | 1 video 1080x1920 30 fps, 1 audio AAC |
| duration | equals planned duration within 0.3 s |
| loudness | integrated -14 LUFS within 1.5 LU (`ebur128`) |
| lip sync | envelope correlation lag within 35 ms (method from the skill, Verify step) |
| size | at most `MAX_MAIL_MB` (17) |
| no silent hole | no gap above 1.0 s without speech or music inside the video |

## 8. Delivery

- Dedicated Gmail account for sending, 2 Step Verification on, app password in `.env`, SMTP `smtp.gmail.com:587` STARTTLS.
- Attachment only in v1. The editor's size target is lowered from 28.5 MB to 17 MB (`max_mb` in config) because Gmail's 25 MB message limit counts the base64 encoded attachment (about 1.37 times the file).
- If Gmail ever drops app passwords, switch the sender to Gmail API with OAuth; the deliver stage is the only code that changes.

## 9. Notifications and monitoring

- Telegram Bot API message to Jure on `done`, `held`, `failed`, with job id, title and the command to retry. Use a dedicated bot or Alfred's bot token.
- Optional: the worker pings a Healthchecks.io check every 5 min; if the server dies, Healthchecks mails Jure. This is the only way to learn about a dead server without mom noticing first.

## 10. Security

- Tailscale ACL: `tag:mama-laptop` may reach only `tag:video-server:8787`. Nothing else on Jure's tailnet is visible to mom's laptop.
- Key expiry disabled for `tag:mama-laptop` and `tag:video-server` devices.
- Device token per client in `client.toml`; server stores only its hash.
- Secrets live in `/etc/mama-pipeline/.env` (server) with mode 600, never in git. See `.env.example`.
- Data sent to Nebius: transcript text, script text, up to 4 still images per job. No video.
- Retention: raw packages on the server deleted 30 days after `done`; finals kept.

## 11. Deployment

- Linux (target): Docker Compose file `server/docker-compose.yml` with two services built from one image (`server/Dockerfile`: Python 3.12, ffmpeg, Inter fonts, faster whisper and the models prefetched, the editor):
  - `inbox`: `uvicorn inbox.app:app`, published only on the Tailscale IP, `restart: unless-stopped`
  - `worker`: `python -m pipeline.worker`, `restart: unless-stopped`, CPU limited to leave room for Hermes and Honcho
  - volumes: `/data` and `/etc/mama-pipeline/.env` (read only); `mamactl` runs as `docker compose exec worker mamactl ...` behind a small wrapper script in `/usr/local/bin/mamactl`
  - a daily systemd timer runs `mamactl maintenance` (retention, disk check, device report age)
- MacBook (bridge only): run both services natively with `uv` under `launchd`; `WHISPER_THREADS=2`, `WHISPER_MODEL=medium` to limit heat; `caffeinate` style sleep prevention; battery charge capped at 80 %.
- Moving server = copy `/data` and `.env`, start compose, update the Tailscale tag. The client does not change because it talks to the tailnet name `video-server`.

## 12. CLI: mamactl

```
mamactl status                 queue, current job, mode, disk space
mamactl jobs [--last 20]       list jobs with state
mamactl show <job>             stages, checks.json, log tail
mamactl retry <job> [--from S] rerun from a stage
mamactl resend <job> [--to jure|mom]
mamactl approve <job>          send a held job's render to mom (if it was rendered)
mamactl mode shadow|auto
mamactl device add <name>       create a device token for a client
mamactl enqueue <folder>       turn a local folder into a job (tests, golden set)
mamactl devices                 last report of every client (version, pending, free disk, errors)
mamactl client publish <exe>    make a new client version available for remote update
mamactl maintenance             retention, disk space and device report checks (daily timer)
mamactl test-mail | test-telegram | test-llm
```
