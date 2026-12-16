---
name: mama-pipeline-ops
description: Operate Jure's mama video pipeline on the video server: answer "where is mom's video", check queue and job status, retry or resend jobs, switch shadow and auto mode, and diagnose common failures. Use when Jure asks about mom's videos, the pipeline, a held or failed job, or the upload app.
---

# Mama pipeline operations

The pipeline turns mom's Pocket 3 recordings into finished videos and mails them; Hermes profile `mama` on the server host does the editing. Code and docs: `~/mama-video-pipeline` (see `docs/ARCHITECTURE.md`). You operate it only through `mamactl`, on the server host or over `ssh video-server "mamactl ..."` when you run elsewhere; never edit `/data` by hand and never run the editor directly on a live job.

Reply to Jure in Croatian, short, no dashes, no filler.

## Safe commands (run without asking)
```
mamactl status
mamactl jobs --last 20
mamactl show <job>
mamactl test-mail | test-telegram | test-llm
mamactl selftest               # a whole test video through the pipeline; mails nobody
mamactl correction list        # what Jure and mom corrected, and what came of it
```

## Commands that change something (ask Jure first, state what will happen)
```
mamactl retry <job> [--from <stage>]
mamactl resend <job> --to jure|mom
mamactl approve <job>          # sends a held job's render to MOM
mamactl mode shadow|auto
```
Never send anything to mom without Jure's explicit yes in this conversation.

## Answering "where is mom's video?"
1. `mamactl jobs --last 5`: find the newest job.
2. No new job: the upload did not arrive. Likely her laptop was closed or offline (R11), or the server was down (R12). The clips are safe on her laptop and on the camera; it resumes when her laptop is on.
3. Job running: say which stage and the usual remaining time (analyze 3 to 6 min, Hermes edit with render 15 to 25 min). `hermes.log` in the job folder shows what Hermes is doing.
4. Job held or failed: `mamactl show <job>`, explain the reason in one sentence and propose the fix below.

## Common held or failed reasons
| Reason in checks.json | Meaning | Proposal |
|---|---|---|
| `script_coverage` | she skipped script lines | ask Jure: record the rest, add end card, or publish as is (`approve`) |
| `cover_no_smile` | no smiling start frame | retry from `edit`; if it fails again, Jure picks a start time |
| `overlay_on_face` | text covers face or mouth | retry from `edit` (new intro_y) |
| `camera_handling` | arm reaching for the camera visible | retry from `edit` |
| `hermes_timeout` | Hermes did not submit within 60 min | read `hermes.log`; retry from `edit` |
| `stream_format` | camera set to 16:9, D-Log M or HLG | camera settings must be fixed (docs/DECISIONS.md D9); the job can still render, ask Jure |
| `smtp_auth` | Gmail app password rejected | Jure must create a new app password; then `resend` |
| `llm_*` | Nebius error or model gone | `test-llm`; swap model name in `.env` |
| `disk_space` | server disk full | tell Jure the free space; propose deleting finished raw clips (maintenance does it after 7 days) |

## The notebook of corrections: how the videos get better
Every correction Jure or mom pins on the review page is saved by itself (`mamactl correction list`). A correction Jure says in chat you add with `mamactl correction add "<his words>"`.

Once a week, when Jure asks or the weekly health message shows open corrections:
1. Read the open ones. Look for the same remark in two or more videos. One remark about one video is already fixed in that video and is not a rule: `mamactl correction drop <id> "<why>"`.
2. Pick at most ONE. Write it as one short rule in `skills/mama-video-auto/SKILL.md`, next to the rule it changes. Change an old sentence rather than adding a new one.
3. Copy the skill to `server/hermes/profile/skills/mama-video-auto/SKILL.md`, run the tests, and run `plan` on three approved videos with the new rule. Compare the cuts and the length with the approved ones.
4. Branch, pull request, and tell Jure in two sentences: what she or he said, what changes. He merges, never you.
5. After the merge: `mamactl correction rule <id> "<the rule>"`. The nightly update brings it to the server.

Never change the skill straight on the server: the weekly health message reports that difference, and the next update cannot carry it.

## Do not
- Delete anything in `/data` or on mom's laptop.
- Change `mama-video-auto` skill rules on your own; propose the change to Jure.
- Switch to `auto` mode without Jure.
