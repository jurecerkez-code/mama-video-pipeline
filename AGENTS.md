# Instructions for coding agents (Claude Code, Hermes, Codex)

You are building the mama video pipeline for Jure. Jure builds with AI agents and cares about structure, setup and security; he does not write code by hand. Explain what you did in plain words.

## Read before any work
On Jure's Windows laptop in Berlin (the build machine), start with `docs/HERMES_START.md`: the state of the machine, what was built ahead of the plan, and the route to the first milestone.

1. `docs/PRD.md`: what and why
2. `docs/ARCHITECTURE.md`: how; contracts are binding
3. `docs/IMPLEMENTATION_PLAN.md`: do only the current block (`python tools/next.py` prints it)
4. `docs/BUILD_GUIDE.md`: the section for that block says where you run, what Jure does himself and the check
5. `features/*.feature`: the scenarios tagged `@block-X.Y` for your block are its acceptance criteria
6. `docs/DECISIONS.md`: do not reopen ✅ decisions; ask Jure about ❓ ones when your block depends on them

## Working rules
- Facts about outside tools (Hermes, Nebius, DJI, Gmail, Tailscale, GitHub, Ubuntu) come only from `docs/FACTS.md`. If you need one that is not there, check the official docs first and add a row with the source and the date in the same commit. Never write a command or a flag from memory.
- One block per session. Finish its "Done when" test, tick the boxes, commit. Do not start the next block.
- Closing a block: tick its boxes in `docs/IMPLEMENTATION_PLAN.md`, add an entry to `docs/BUILD_LOG.md`, update the phase status in `README.md` (⬜ not started, 🔨 in progress, ✅ done), run `pytest -q tests`, commit and push.
- If reality differs from `docs/BUILD_GUIDE.md` (a command, a path, a file name), fix the guide in the same commit. The guide must always be what actually works.
- Tests you cannot run yourself (real camera, mom's laptop): write the exact steps for Jure and stop.
- BDD: write `pytest-bdd` step definitions in `tests/acceptance/` for every non `@manual` scenario tagged with your block, and make them pass. Never edit a scenario to make it pass; if behaviour should change, ask Jure to change the scenario first.
- Contracts in `contracts/` are the interface between client, server and editor. Change them only with Jure's yes, and update every side in the same commit.
- `server/editor/mama_video.py` is the approved editor. Change it only for the listed editor changes (E1, E2, ...) in `server/editor/README.md`; keep its output identical otherwise. Render golden video 1 before and after to prove it.
- `skills/mama-video-auto/SKILL.md` is Hermes' editing skill (profile `mama`). `tools/profile.py` installs `SKILL.md` into the profile, and `task.md` gives the session `skill_dir` so it reads `references/` (golden-set, style-akne, style-srce, style-jetrica) and `scripts/` from the repo; never copy its judgement rules into code. Decision D3: Hermes decides (`decision.json`, `config.json`, `plan`, looking at frames) and ends; the worker renders, runs the gate (`mamactl submit`) and sends, for a first edit, a gate repair (`needs_fix`) and a new version from the review page (`revise`) alike. Every video mail carries a link to the review page (valid 30 days, `review.MAIL_LINK_DAYS`). Never give the `mama` profile mail, messaging or web tools. When the skill works around an editor bug, fix the bug as a listed editor change and delete the workaround from the skill in the same commit.
- The `mama` profile itself is a distribution in `server/hermes/profile/`, installed and updated by `python tools/profile.py` (it syncs the skill there, writes the model names from the `.env`, installs, and writes the profile `.env`). Edit the skill, never the copy. Do not list the composites `debugging`, `coding` or `safe` in `agent.disabled_toolsets`: that subtracts at tool granularity and strips the editor's own terminal. Keep `platform_toolsets` for both `cli` and `local`.
- Python 3.12. Server: FastAPI, SQLite (stdlib `sqlite3`), `jsonschema`, `openai` client for Nebius. Client: `pywebview` (decision D13), `psutil`, `requests`, PyInstaller. Server also uses `python-docx` for scripts mom attaches as Word files. Tests: `pytest`, `pytest-bdd` (acceptance), unit tests in `tests/unit/`. Keep dependencies minimal; ask before adding a new one.
- Every stage and every client step must be idempotent and safe to repeat.
- Never delete footage except: the client wiping camera files whose hashes are in a server receipt, the client deleting its copies 30 days after she took the video (D27, `raw.py`), and the server retention job for raw packages.

## Security
- No secrets in git. Read config from the `.env` (`MAMA_ENV` if set, else `/etc/mama-pipeline/.env` on Linux, `%LOCALAPPDATA%\mama-pipeline\.env` on Windows) or `client.toml` (client).
- Server code runs on Windows (build machine) and Linux (server host): `pathlib`, no shell specific commands, no hard coded `/` paths. Linux only parts live in `server/deploy/` and are proven by the GitHub Actions jobs `server-install` and `bootstrap`.
- Inbox binds to the Tailscale IP only; every request needs a device token.
- Only transcript text, script text and still images of the job may leave the server (to Nebius), never video or audio: at most 20 images per Hermes session and 6 per gate attempt (decision D15).

## Writing style for anything Jure reads
Croatian when talking to Jure, English in code and docs. Short, conclusion first, no em or en dashes, no filler. Mom facing text: only from `docs/UX_COPY_HR.md`.

## Commits
Small commits, message in English, imperative ("Add inbox finalize receipt"). Mention the block id ("Block 4.1").
