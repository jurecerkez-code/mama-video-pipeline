# PRD: Mama Video Pipeline

Owner: Jure Čerkez
Status: ready to build (open decisions in [DECISIONS.md](../DECISIONS.md))
Last update: 2026-11-30

## 1. Problem

Mom (nutricentarzg) records short nutrition videos for Instagram, TikTok and Facebook. Today every video goes through Jure: she sends clips, Jure edits them with Claude using the `mama-video` skill, and sends the result back. That makes Jure the bottleneck, he is in Berlin, and it costs him time every week.

Mom now has a DJI Osmo Pocket 3 Creator Combo. The goal is that she records, plugs the camera into her laptop, and the finished video arrives in her inbox, with nobody in between.

## 2. Users

| User | What they need |
|---|---|
| Mom | Record, plug in, wait for "gotovo", get the video by mail. No settings, no choices she does not understand, no technical words. Croatian only. |
| Jure | Set it up once, then never touch it unless something breaks. Gets told when something breaks. Can rerun or fix a job remotely. |

## 3. Goals

1. Mom's only actions: record, plug camera into laptop, select "file transfer" on the camera, choose one video, series or recipe, optionally paste a script, wait for the done screen, unplug, close laptop.
2. The finished video matches the style already approved in the `mama-video` skill (captions, banner, name tag after the intro, booking card at the end, music, zoom, cover as first frame), on every kind: single video, series part, recipe.
3. No footage is ever lost: the camera is wiped only after the server confirmed it holds verified copies.
4. Zero new spending: an existing laptop as server (an old one at mom's or the ProBook), Nebius credits for AI, free Tailscale, free Gmail.
5. Set up once: after installation at mom's place nothing needs regular maintenance.

## 4. Non goals (for v1)

- Posting to Instagram, TikTok, Facebook or YouTube Shorts automatically, and weekly performance reports. Planned as the later phases Publish and Learn, only if mom wants them.
- Several style variants per video.
- Prop tags with grams and kcal placed on objects in the cover frame (needs precise positions; v2).
- Editing on mom's laptop (too weak).

## 5. User flow (mom)

1. Records one or more clips with the Pocket 3.
2. Plugs the camera into the laptop with the USB C cable, taps the file transfer option on the camera screen.
3. The app window opens by itself and asks what she sends: **Jedan video**, **Serijal** (name, number of parts) or **Recept** (name). Then the script, if she has one.
4. Big message: "Ne vadi kameru i ne zatvaraj laptop", with a progress bar and an estimate.
5. When the server confirmed receipt: camera files are deleted and the screen says "Možeš izvaditi kameru. Video stiže ovdje, čut ćeš zvuk kad bude gotov."
6. She does something else. When the video is ready the app plays a sound and opens on it (D24). She watches it, changes something if she wants, and presses "Preuzmi video": it lands in `Videos\Gotovi videi`, in its own folder with the date and the title. A mail with the video goes out too.

If the internet or the server is down: after retries the app tells her the clips are safe on her laptop, that she can unplug the camera, and that sending will finish by itself next time the laptop is on. The camera is not wiped in that case.

Exact screen texts: [UX_COPY_HR.md](../UX_COPY_HR.md).

## 6. Functional requirements

### Client (mom's Windows laptop)
- C1 Starts with Windows, runs in the background, uses no noticeable CPU while idle.
- C2 Detects the Pocket 3 as a drive (a removable drive with a `DCIM` folder holding DJI video files) within 5 s.
- C3 Asks what she sends: one video, a series (name and number of parts) or a recipe (name); one kind per camera connection (D1).
- C4 Asks for the script: one field for a single video or a recipe, one optional field per part for a series; sending without a script is allowed.
- C5 Copies clips to `Videos\Nutricentar\<date time>\` on her disk and verifies each copy by SHA 256.
- C6 Uploads to the server with resumable chunked upload; survives internet drops and laptop sleep.
- C7 Keeps the laptop awake while working.
- C8 Wipes from the camera only files the server confirmed by hash.
- C9 Pending packages are uploaded automatically next time the app runs.
- C10 Never shows technical errors to mom; logs them locally and sends them with its report to the server at start and every hour.
- C11 Updates itself from the server, so a fix never needs a visit to Croatia; falls back to the previous version if a new one does not start.

### Server
- S1 Receives packages only over Tailscale, only from authorised devices.
- S2 Processes one job at a time in a queue; survives restarts and continues from the last finished stage.
- S3 Transcribes with faster whisper locally.
- S4 Hermes (profile `mama`, Nebius tool calling model plus a vision model, `mama-video-auto` skill) edits the video: start, end, title, subtitle, word fixes, kept pauses, cover frame, card start word; it looks at the frames itself.
- S5 Hermes renders with the existing `mama_video.py` editor and sends through `mamactl submit`.
- S6 The gate (`mamactl submit`) runs independent checks before anything is sent (see ARCHITECTURE section 7).
- S7 Mails the finished video to mom (attachment, at most 25 MB).
- S8 Has two modes: `shadow` (result goes to Jure only) and `auto` (result goes to mom). Starts in `shadow`.
- S9 Sends Jure a Telegram message for every finished, failed or held job.
- S10 Exposes a CLI `mamactl` for status, retry, resend and mode switch.

## 7. Non functional requirements

| Area | Requirement |
|---|---|
| Data safety | At any moment at least two verified copies exist before a camera wipe. |
| Privacy | Footage stays on mom's laptop and Jure's server. Only transcript text and a few still frames go to the AI provider. |
| Security | Server API reachable only on the tailnet; per device token; mom's device can reach only the inbox port. No secrets in git. |
| Cost | 0 € per month beyond what exists. |
| Turnaround | Mail within 45 minutes after upload finished, for a video up to 3 minutes of raw footage. |
| Hardware | Must run on an old laptop with Ubuntu Server 24.04 (slow CPU, no GPU), at most about an hour per video; developed on Windows, Linux parts proven in GitHub Actions. |
| Maintenance | No regular manual steps. Tailscale key expiry disabled for both devices. |

## 8. Success metrics

The success criterion as an executable scenario: [features/00_success.feature](../../features/00_success.feature). All acceptance criteria: [features/](../../features/README.md).

- 5 shadow mode videos in a row that Jure would have sent to mom unchanged, then switch to `auto`.
- After that: at least 9 of 10 videos reach mom without Jure touching them.
- Zero lost clips.

## 9. Open questions

See [DECISIONS.md](../DECISIONS.md). The ones that need Jure: D1 (several videos in one connection). D6 (mom's name tag and the booking card) was decided on 7 Dec 2026.
