# Mama Video Pipeline

Mom records with a DJI Osmo Pocket 3, plugs it into her laptop, and the finished nutricentarzg video arrives in her inbox. Nobody in between.

```
record → plug in → (script) → "GOTOVO" → unplug, close laptop → video by mail
```

## Status
Preparation done, build not started. Next: Phase 0, Block 0.1 in [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md).

Open decisions that need Jure: **D1** (several videos per connection) and **D6** (credentials text on the cover), see [`docs/DECISIONS.md`](docs/DECISIONS.md).

## Map
| File | What it is |
|---|---|
| [`docs/PRD.md`](docs/PRD.md) | Problem, users, goals, requirements, success metrics |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Components, upload API, job pipeline, checks, security, deployment |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Phases and small blocks with "Done when" tests |
| [`docs/SETUP.md`](docs/SETUP.md) | One time setup: accounts, Tailscale, server, mom's laptop, camera |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Decisions and open questions |
| [`docs/RISKS.md`](docs/RISKS.md) | Failure modes and how each is handled |
| [`docs/UX_COPY_HR.md`](docs/UX_COPY_HR.md) | Every text mom sees (Croatian) |
| [`contracts/`](contracts) | JSON schemas between client, server and editor |
| [`server/editor/mama_video.py`](server/editor/mama_video.py) | Approved editor from the `mama-video` skill |
| [`skills/mama-video-auto`](skills/mama-video-auto/SKILL.md) | Decision rules: Hermes skill and decide step prompt |
| [`skills/mama-pipeline-ops`](skills/mama-pipeline-ops/SKILL.md) | Hermes skill to operate the pipeline |
| [`AGENTS.md`](AGENTS.md) | Rules for coding agents building this |

## Building with an agent
Open the repo in Claude Code or Hermes and say:

```
Read AGENTS.md and do the next unticked block in docs/IMPLEMENTATION_PLAN.md.
```

## Installing the Hermes skills
Copy `skills/mama-video-auto` and `skills/mama-pipeline-ops` into your Hermes skills folder on the server (or symlink them so `git pull` updates them).

## Cost
0 € extra: existing laptop as server, Nebius credits, Tailscale personal plan, Gmail, optional Healthchecks.io free tier.
