# Instructions for coding agents (Claude Code, Hermes, Codex)

You are building the mama video pipeline for Jure. Jure builds with AI agents and cares about structure, setup and security; he does not write code by hand. Explain what you did in plain words.

## Read before any work
1. `docs/PRD.md`: what and why
2. `docs/ARCHITECTURE.md`: how; contracts are binding
3. `docs/IMPLEMENTATION_PLAN.md`: do only the current block (first unticked block)
4. `docs/DECISIONS.md`: do not reopen ✅ decisions; ask Jure about ❓ ones when your block depends on them

## Working rules
- One block per session. Finish its "Done when" test, tick the boxes, commit. Do not start the next block.
- Tests you cannot run yourself (real camera, mom's laptop): write the exact steps for Jure and stop.
- Contracts in `contracts/` are the interface between client, server and editor. Change them only with Jure's yes, and update every side in the same commit.
- `server/editor/mama_video.py` is the approved editor. Change it only for the listed editor changes (E1, E2, ...) in `server/editor/README.md`; keep its output identical otherwise. Render golden video 1 before and after to prove it.
- `skills/mama-video-auto/SKILL.md` is both the Hermes skill and the decide step's system prompt. Load it from disk at runtime, never copy it into code.
- Python 3.12. Server: FastAPI, SQLite (stdlib `sqlite3`), `jsonschema`, `openai` client for Nebius. Client: tkinter, `psutil`, `requests`, PyInstaller. Keep dependencies minimal; ask before adding a new one.
- Every stage and every client step must be idempotent and safe to repeat.
- Never delete footage except: the client wiping camera files whose hashes are in a server receipt, and the server retention job for raw packages.

## Security
- No secrets in git. Read config from `/etc/mama-pipeline/.env` (server) or `client.toml` (client).
- Inbox binds to the Tailscale IP only; every request needs a device token.
- Only transcript text, script text and at most 4 still images per job may leave the server (to Nebius).

## Writing style for anything Jure reads
Croatian when talking to Jure, English in code and docs. Short, conclusion first, no em or en dashes, no filler. Mom facing text: only from `docs/UX_COPY_HR.md`.

## Commits
Small commits, message in English, imperative ("Add inbox finalize receipt"). Mention the block id ("Block 4.1").
