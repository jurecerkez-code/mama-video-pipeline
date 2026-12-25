# Hermes profile `mama`

The editor brain of the video pipeline. A locked down Hermes profile: it decides the edit of one
video (`decision.json`, `config.json`), looks at its own frames and ends; the worker renders it,
runs the gate and mails it (decision D3). It has no mail, no messaging, no browser and no web.

The skill that carries the editing rules lives in this same repo at
`skills/mama-video-auto/SKILL.md`. This folder is the installable copy of it. Never edit the
copy: edit the skill and run `python tools/profile.py`.

## Install on a machine that has this repo cloned

```bash
python tools/profile.py
```

That syncs the skill, writes the two model names from the pipeline `.env`, installs the
profile and writes its `.env` (one key: `NEBIUS_API_KEY`). On the server:

```bash
~/mama-video-pipeline/server/.venv/bin/python tools/profile.py       # server/deploy/install.sh does it
```

After a `git pull` that changed the skill or the profile, the same command is the update.

## What it is allowed to do

- toolsets: `terminal`, `file`, `vision`, `skills`. Everything else is disabled.
- model: `LLM_TEXT_MODEL` from the pipeline `.env`, provider `nebius-token-factory`.
- vision: the editing model itself (`supports_vision: true`, `image_input_mode: native`,
  FACTS H15). `auxiliary.vision` is `LLM_VISION_MODEL` (default: the editing model) and only
  describes an image when the native path is refused.
- `approvals.deny` blocks delete, upload, ssh, git push, scheduled tasks and process kills
  even if approvals were ever turned off.
- memory is off: the job folder is the only state.

## Verify

```bash
python tools/profile.py --check
hermes -p mama config get model.default
hermes -p mama skills list
```

## Try it by hand

```bash
hermes -p mama -q "Read task.md in the current folder and summarise the job in three lines."
```

## How it reaches mom

It does not. The worker mails after the gate, with a link to the review page; in a chat
run Jure asked for, `mamactl submit <job>` takes the same path. If the profile ever needs mail to
work, the design is broken, not the profile.
