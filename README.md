<div align="center">

<img src="docs/images/pipeline.svg" alt="The pipeline: mom records with the Pocket 3, plugs it into her laptop, the laptop copies, verifies and uploads over Tailscale and then wipes the camera, the server transcribes, Hermes edits and renders it, the gate checks it, and the finished video arrives by mail with the cover as its first frame" width="100%">

[![Checks](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/checks.yml/badge.svg)](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/checks.yml)
![Status](https://img.shields.io/badge/status-building-f2b84b)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Camera](https://img.shields.io/badge/camera-DJI%20Osmo%20Pocket%203-1f2328)
![Network](https://img.shields.io/badge/network-Tailscale-4a5568)
![Cost](https://img.shields.io/badge/extra%20cost-0%20%E2%82%AC-3e8e41)

**Mom records, plugs the camera into her laptop, and the finished nutricentarzg video arrives in her inbox. Set up once, then it runs by itself.**

[Start here](#start-here) · [Roadmap](docs/ROADMAP.md) · [Build guide](docs/BUILD_GUIDE.md) · [What goes where](docs/SETUP_MAP.md) · [Testing](docs/TESTING.md) · [Verified facts](docs/FACTS.md) · [Acceptance criteria](features/README.md) · [Build status](#build-status) · [How it works](#how-it-works) · [What runs by itself](#what-runs-by-itself) · [Troubleshooting](docs/TROUBLESHOOTING.md)

</div>

---

## Start here

**Postavljaš server ili mamin laptop? [POSTAVLJANJE.md](POSTAVLJANJE.md)**, jedna stranica, redom.

**Agent on Jure's Windows laptop in Berlin? Start with [HERMES_START.md](docs/HERMES_START.md)** (what Jure pastes into a new Hermes session, the machine's state, what is built ahead).

**Where does it really stand?** [STATUS.md](docs/STATUS.md): the review of 5 December 2026, requirement by requirement. What is proven and what is not: [FEASIBILITY.md](docs/FEASIBILITY.md), 16 December.

**Correcting a video:** `mamactl review-link` opens the review page: versions, a timeline, comments pinned to a second, "Napravi v2" (decision D16).

**New here? Open [ROADMAP.md](docs/ROADMAP.md) first:** the whole build as 29 numbered steps on one page, in five modules you can test one by one.

1. **Where am I?** Run `python tools/next.py`. It prints the progress and the next block with its tasks.
2. **What do I do?** Open that block in the [build guide](docs/BUILD_GUIDE.md). It says on which machine, what you do yourself, and the exact prompt for the agent.
3. **Is it done?** Run the block's check yourself, and its scenarios in [features/](features/README.md) must pass. Done means it works on your screen.
4. **Close it.** The agent ticks the plan, writes the [build log](docs/BUILD_LOG.md), commits and pushes. Next evening, step 1 again.

```text
$ python tools/next.py
Mama Video Pipeline · build status · 2/29 blocks done
  ...
Now, before everything else: Block 0.1, 5.4, 3.5, 5.3, 4.3, 6.1 (IMPLEMENTATION_PLAN, section Now)
Next: step 1 of 29 · Block 0.1 Accounts and keys
  Done when: a test mail from the sender account reached you, the bot sent you a Telegram message, and both model names appear in Nebius' `/v1/models` list.
  How:       docs/BUILD_GUIDE.md#block-01-accounts-and-keys
```

## Contents

1. [Overview](#overview)
2. [Build status](#build-status): the phases and what each one gives you
3. [How it works](#how-it-works)
4. [What runs by itself](#what-runs-by-itself)
5. [What you set up once](#what-you-set-up-once)
6. [When something goes wrong](#when-something-goes-wrong)
7. [Repository structure](#repository-structure)
8. [Open decisions](#open-decisions)

---

## Overview

The success criterion, as written in [features/00_success.feature](features/00_success.feature):

```gherkin
Scenario: Recording to inbox with nobody in between
  Given the pipeline runs in auto mode
  And mom has recorded a video with the Pocket 3
  When she connects the camera to her laptop and chooses file transfer
  And she clicks "Jedan video"
  And she pastes her script and clicks "Pošalji"
  And she waits until she sees "Hvala ti, mama!"
  And she unplugs the camera and closes the laptop
  Then she receives an email "Tvoj video je gotov: {naslov videa}"
  And the attached video is ready to post without changes
  And Jure did nothing between her click and her email
```

Mom (nutricentarzg) records short nutrition videos for Instagram, TikTok and Facebook. Until now every video went through Jure and Claude by hand. This repository turns that into a pipeline with nobody in between, in the style mom and Jure already approved: captions word by word, green banner, mom's name tag with her titles after the intro, a booking card for online consultations at the end, light music, gentle zoom, and a first frame that works as the cover. The same look on all three kinds: a single video (one or more clips), a series (each part one or more clips) and a recipe (one or more clips).

| Mom does | The system does |
|---|---|
| records with the Pocket 3 | copies the clips to her disk and checks every copy |
| plugs it into her laptop, taps "file transfer" on the camera | uploads to Jure's server over a private network |
| chooses one video, a series or a recipe, pastes the script (or sends without one) | wipes the camera only after the server confirmed every file |
| waits for **"Hvala ti, mama!"**, unplugs, closes the laptop | transcribes, then **Hermes** decides like Claude does today: title, cuts, cover; the server renders it |
| finds the finished video in her mail | the server sends it through a gate of automatic checks, Jure gets a Telegram |

| | |
|---|---|
| Camera | DJI Osmo Pocket 3, 1080p 9:16, 30 fps |
| Mom's side | Windows laptop, `MamaUploader.exe`, starts with Windows |
| Server | built on your Windows laptop (Linux parts proven in GitHub Actions); runs for good on an old laptop at mom's or the ProBook (D8), Ubuntu Server 24.04, set up by Hermes with one handover prompt |
| AI | faster whisper on the server; **Hermes** (profile `mama`) edits with Nebius models (one for tool calling, one for vision); the gate checks independently |
| Delivery | Gmail, attachment up to 25 MB |
| Status | 22 December 2026: on Jure's laptop a clip added in the app came back as a finished video in 38 minutes with nobody touching it. Not done yet: the server host, a real mail, mom's laptop, series and recipes with Hermes. Next: `python tools/next.py` |

---

## Build status

Each phase ends with something that works on its own. The agent updates this table when a phase is done.

| Phase | When it is done you have | Status |
|---|---|---|
| 0 · Safe, your keys and your build machine | accounts and keys ready, a build machine with Hermes and your old videos | 🔨 |
| 1 · Editor, renders on the build machine | an old approved video rendered again, identical | 🔨 |
| 2 · Brain, Hermes edits like you would | Hermes edits single videos, series and recipes as well as you did | 🔨 |
| 3 · Factory, jobs run, are checked and sent by themselves | a folder of clips becomes a checked video in your mail, survives restarts | 🔨 |
| 4 · Door, uploads and the weekly self test | Windows uploads to the server; every Sunday the whole chain tests itself | 🔨 |
| 5 · App, mom's Windows app | plug in the real Pocket 3, the video arrives by mail; the app updates itself remotely | 🔨 |
| 6 · Mom, server host and install at mom's (Christmas trip) | the server host running for good, and mom doing it alone at home | 🔨 |
| 7 · Live, shadow to auto | videos go straight to mom | ⬜ |

**Make it Safe, teach the Editor, give it a Brain, build the Factory, open the Door, ship the App, visit Mom, go Live.** The whole route on one page: [ROADMAP.md](docs/ROADMAP.md).

⬜ not started · 🔨 in progress · ✅ done. Details per block: [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

---

## How it works

1. **Client** on mom's laptop sees the camera as a drive, asks for the script, copies and verifies the clips, uploads them in chunks that survive a dropped connection, and wipes the camera only after the server's receipt.
2. **Inbox** on the server accepts uploads only over Tailscale and only with a device token, checks every file's hash and queues a job.
3. **Worker** does the heavy, always identical part: join clips, transcribe, find frames where mom smiles. A crash resumes where it stopped.
4. **Hermes** decides: it reads the transcript and mom's script, follows [skills/mama-video-auto](skills/mama-video-auto/SKILL.md), decides title, cuts and cover, looks at the frames, and ends. The worker renders with the approved [`mama_video.py`](server/editor/mama_video.py).
5. **The gate:** the worker runs `mamactl submit`, which sends only if independent checks pass (schema, script coverage, smile on the cover, no text over the face, loudness, lip sync, size), on frames that code made. One second chance for Hermes, then Jure gets a Telegram.
6. **Shadow mode** sends the first videos to Jure only. After 5 good ones in a row, `mamactl mode auto` sends them to mom.

Hermes decides, code renders and guards (decision D3). Full design: [ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## What runs by itself

This is what "set up once" means in practice. After Phase 6 none of these needs a person.

| Part | How it keeps running | If it stops |
|---|---|---|
| MamaUploader on mom's laptop | Startup folder, starts with Windows | clips stay on her laptop and camera; resumes on next start |
| Upload after a dropped connection | resumes from the last chunk | asks nothing of mom; retries next start |
| Fixes to mom's app | remote update from the server, checked by hash | falls back to the previous version |
| Knowing her laptop is fine | hourly report to the server | Telegram when no report for 7 days |
| Tailscale on both machines | key expiry disabled | set at install ([SETUP 2](docs/SETUP.md#2-tailscale-15-min)) |
| Inbox and worker on the server | systemd services, `Restart=always`, start on boot | Healthchecks mails Jure |
| The whole chain | weekly self test every Sunday through upload, Hermes, gate and mail | Telegram says what failed, before mom notices |
| Old raw uploads | daily retention timer, 7 days after the video is done | disk check warns on Telegram |
| Decisions and checks | rules in the skill file, versioned in git | held job, Telegram to Jure |

---

## What you set up once

Everything is in [SETUP.md](docs/SETUP.md), in this order:

1. **Accounts:** sender Gmail with app password, Nebius key, Telegram bot, optional Healthchecks.
2. **Tailscale:** two tags, one rule (mom's laptop reaches only port 8787 on `video-server`), key expiry off.
3. **Server host:** Ubuntu Server 24.04, then one handover prompt to Hermes ([HANDOVER](server/deploy/HANDOVER.md)): `bootstrap.sh` installs everything, including Hermes profile `mama`.
4. **Mom's laptop:** Tailscale, `install.ps1`, one test mail marked "not spam".
5. **Camera:** 1080p, 9:16, 30 fps, normal colour.

---

## When something goes wrong

You hear about problems on Telegram, never from mom first.

| Message | What it means | Do |
|---|---|---|
| done | video delivered | nothing |
| held | a check did not pass, the reason is in the message | `mamactl show <job>`, fix, `retry` or `approve` |
| failed | a stage failed twice | same as held |
| Healthchecks mail | the server is down | reboot it; mom's clips wait safely |

You can also ask Alfred: the [mama-pipeline-ops](skills/mama-pipeline-ops/SKILL.md) skill lets Hermes check status and propose fixes. Every symptom and its fix: [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

---

## Repository structure

```
mama-video-pipeline/
├── README.md                 you are here
├── POSTAVLJANJE.md           set up the server and mom's laptop, one page (Croatian)
├── AGENTS.md                 rules for Claude Code, Hermes, Codex
├── docs/
│   ├── ROADMAP.md            the whole build on one page: 8 phases, 29 steps, 5 modules
│   ├── BUILD_GUIDE.md        how to do each step: where, who, prompt, check
│   ├── SETUP_MAP.md          what is set up at mom's and what on your side
│   ├── TESTING.md            handshake tests, end to end tests, chaos drills
│   ├── MAMA_KARTICA.md       the 4 step card for mom, printable
│   ├── IMPLEMENTATION_PLAN.md  the blocks with their tasks and "Done when"
│   ├── BUILD_LOG.md          what was built, one entry per block
│   ├── SETUP.md              everything you set up once
│   ├── PRD.md                what and why
│   ├── ARCHITECTURE.md       how: API, stages, checks, security, deployment
│   ├── FACTS.md              every outside fact the build relies on, with its source
│   ├── ASR_BENCHMARK.md      which transcription model hears mom best, measured
│   ├── DECISIONS.md          decided and open questions
│   ├── RISKS.md              34 failure modes and how each is handled
│   ├── TROUBLESHOOTING.md    symptom, check, fix
│   ├── UX_COPY_HR.md         every text mom sees, in Croatian
│   └── images/               pipeline.svg and the figures from make_figures.py
├── features/                 acceptance criteria in Gherkin, tagged per block
├── contracts/                JSON schemas between client, server and editor
├── server/
│   └── editor/mama_video.py  the approved editor
├── client/                   Windows client (Phase 5)
├── skills/
│   ├── mama-video-auto/      Hermes' editing skill: how mom's videos are cut, titled and sent
│   └── mama-pipeline-ops/    Hermes skill to run the pipeline
├── tools/next.py             where the build stands, what is next
└── tests/                    keeps docs, plan, guide, features and contracts consistent
```

---

## Open decisions

| # | Question | Default if not decided |
|---|---|---|
| [D8](docs/DECISIONS.md#d8-server-host-) | Server host: an old laptop at mom's or the ProBook? | building does not wait: decide by Block 6.2 |

---

Editor and style from Jure's `mama-video` skill, built with Claude.
