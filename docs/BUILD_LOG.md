# Build log

What was built, in order. One entry per finished block, written by the agent when it closes the block, checked by Jure. Each entry names the commit and the check that proved it, so every step can be traced back.

Conventions: dates are local (Berlin), job ids are as `mamactl jobs` prints them, golden videos are `golden/1` to `golden/3` (not in git; the folder names are the reference).

---

## Template

### YYYY-MM-DD · Block X.Y Title

| | |
|---|---|
| Commit | `abc1234` |
| Machine | ProBook / MacBook / Windows laptop / mom's laptop |
| Check | the command or action from BUILD_GUIDE and what it showed |
| Result | pass |

What changed: _one or two sentences_.

Surprises: _anything that did not go as the guide says; if the guide was wrong, fix the guide in the same commit_.

---

## Entries

### 2026-11-30 · Preparation

| | |
|---|---|
| Commit | first commits on `main` |
| Machine | none |
| Check | `pytest tests/` passes (docs consistent, schemas valid, editor compiles) |
| Result | pass |

What changed: PRD, architecture, implementation plan, build guide, setup guide, decisions, risks, UX texts, JSON contracts, the approved editor copied from the `mama-video` skill, two Hermes skills, Gherkin acceptance criteria tagged per block.

Review pass the same evening found and closed these gaps: no remote update or health report for mom's laptop (new Block 5.4), Tailscale rule that would have let mom's laptop reach the whole tailnet under the default policy, private repo release that mom's laptop could not download, `candidates` needing a provisional config before decide, missing database schema, API error codes, client retry numbers, exact VLM questions, schedule and test strategy.

### 2026-12-01 · Hermes edits, visual guides

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed; figures regenerated and viewed |
| Result | pass |

What changed: Jure decided that Hermes edits and sends mom's videos (D3 rewritten: Hermes edits, code guards through `mamactl submit`). Phases got memorable names (Safe, Editor, Brain, Factory, Door, App, Mom, Live) and steps 1 to 19. New Block 4.2 weekly self test. New pages: ROADMAP, SETUP_MAP, TESTING, MAMA_KARTICA with generated figures. Server runs as systemd services because Hermes lives on the host.

Surprises: none.

### 2026-12-01 · Three kinds, build machine, server host undecided

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed; figures regenerated and viewed |
| Result | pass |

What changed: D1 decided (one video, series, recipe; one session per camera connection; series parts by scripts or transcript). Everything is now built on Jure's Windows laptop in Ubuntu (WSL); the server host (D8, old laptop at mom's or the ProBook) is set up at the end by `bootstrap.sh` through a Hermes handover prompt, rehearsed in a fresh WSL Ubuntu (new Block 6.1). Recipes moved from v2 into Block 2.3. D6 has a draft line from what Jure told about mom. Later phases Publish and Learn added, only if mom wants them. 22 steps.

Surprises: mom's titles could not be found online; the cover line waits for her confirmation.

### 2026-12-01 · Build on Windows, Linux proven in GitHub Actions

| | |
|---|---|
| Commit | see git log for this date |
| Machine | none |
| Check | `pytest -q tests`: 19 passed |
| Result | pass |

What changed: Jure does not want Ubuntu (WSL) on his Windows laptop. The build machine is now Windows directly, where Hermes already runs; server code must run on Windows and Linux (new editor change E7 for fonts). The Linux parts are proven in GitHub Actions on a fresh Ubuntu 24.04: job `server-install` (Block 3.4) and job `bootstrap` (Block 6.1, run twice for idempotency). Reboot and Healthchecks checks move to the real server host (Block 6.2).

Surprises: none.
