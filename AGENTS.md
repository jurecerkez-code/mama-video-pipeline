# Instructions for agents (Hermes, Claude Code, Codex)

This repository is the pipeline that turns mom's recordings into finished videos. Jure owns it. He builds with agents, does not write code by hand, and cares about structure, setup and security. Talk to him in Croatian, in everyday words, conclusion first. No em or en dashes, no filler.

## 1. First: which computer is this?

| You see | This is | Do |
|---|---|---|
| Linux, and the command `mamactl` exists | **the running server** | section 2 |
| Linux without `mamactl`, and Jure says it is the new laptop, computer or server | **the future server**, also when an installation stopped half way | section 3 |
| anything else (Jure's Windows laptop, a cloud sandbox) | a place to work on the code | section 4 |

## 2. On the server: operate, never change the code

- Everything goes through `mamactl`. `mamactl check` first, then the skill [mama-pipeline-ops](skills/mama-pipeline-ops/SKILL.md) and [KAD_ZAPNE.md](KAD_ZAPNE.md). `[!!]` has to be fixed and says how, `[--]` works without it. One remedy repairs whatever is missing: section 3, step 3.
- **Never edit, commit or push in this folder, never `git pull`.** The nightly update brings what Jure merged and refuses when it finds local changes. A fix is a pull request made on another computer.
- **Never read, print, copy or change `/etc/mama-pipeline/.env`.** It holds passwords. When a setting is missing or wrong, tell Jure the name of the setting and the two commands from KAD_ZAPNE.md.
- Never touch `/data` by hand and never send, release or approve anything to mom without Jure's yes in this conversation.

## 3. A new computer that should become the server

Everything is in one script, `server/deploy/setup.sh`. It installs what is missing, skips what is there, and ends with `mamactl check`. But the settings, the music and the speech model are only on Jure's Windows laptop, and **the double click there that brings them also starts the script.** So:

1. Run `bash server/deploy/setup.sh --check`. It needs no password and changes nothing. Its last lines say what comes next, with the address of this computer.
2. Tell Jure in a few lines what is missing, and the two double clicks on his Windows laptop, on the same network as this computer: `tools\update_laptop.cmd`, then `tools\novi_server.cmd`, where he types `user@address`. It asks twice for this computer's password (nothing shows while he types) and shows a link to log in to Tailscale. About an hour, most of it downloads. **You cannot do this for him, and never ask for a password in the chat.**
3. The story is in `~/mama-setup.log` from the moment it starts. Read its last 30 lines when he writes to you; do not wait for the end in one command, yours are cut off after ten minutes. When it stopped: the cause in one sentence, one fix, and then the same double click again. Once the settings are here, this line in his own terminal on this computer does the same: `bash ~/mama-video-pipeline/server/deploy/setup.sh`
4. It is done when `mamactl check` ends with "Server je spreman". Then he goes on with [POSTAVLJANJE.md](POSTAVLJANJE.md), part 1 d) and part 2.

Facts for this part: Ubuntu Server **24.04** only; x86-64; 16 GB of memory (8 works, slower); 30 GB free on the disk; a network cable; the repository is public, so no GitHub login.

## 4. Changing the code

**Read first:** [ARCHITECTURE](docs/ARCHITECTURE.md) (contracts are binding), the part of [DECISIONS](docs/DECISIONS.md) your change touches (do not reopen ✅ ones), and the matching file in [features/](features/README.md).

- One change, one branch, one pull request, tests green. Jure merges. What is merged to `main` installs itself on the server the next night, and a new number in `client/mama_uploader/__init__.py` goes to mom's laptop: raise it whenever `client/` changes. Both only go forward. A bad version of her program is taken back with a revert and a still higher number.
- Facts about outside tools (Hermes, Nebius, DJI, Gmail, Tailscale, GitHub, Ubuntu, Windows) come from [FACTS](docs/FACTS.md). One that is missing: check the official docs, add a row with source and date in the same commit. Never write a command or a flag from memory.
- A scenario in `features/` never changes to make a test pass. If the behaviour should change, Jure says so first.
- `contracts/` is the interface between client, server and editor. Change it only with Jure's yes, every side in the same commit.
- `server/editor/mama_video.py` is the approved look. Change it only as a numbered editor change (E1, E2, ...) in its [README](server/editor/README.md).
- Hermes decides, code renders and guards (D3). Its rules live in `skills/mama-video-auto/`; edit them there and run `python tools/profile.py --no-install`, which refreshes the copy in `server/hermes/profile/`. Never copy its judgement into code, never give the profile `mama` mail, messaging or web tools, never list the composites `debugging`, `coding` or `safe` in `agent.disabled_toolsets` (it takes the terminal away). When the skill works around an editor bug, fix the bug and delete the workaround.
- Every step on both sides can be repeated and can be cut off by a power cut. Whatever you add that writes files says who deletes them and when: the table at the top of `server/pipeline/retention.py` is the one place for the server, `client/mama_uploader/raw.py` for her laptop.
- Never delete footage except in the three places that exist: the camera after the server's receipt (`wipe.py`), her copies (`raw.py`), the server (`retention.py`).
- Words mom reads come only from [UX_COPY_HR](docs/UX_COPY_HR.md). `README.md`, `POSTAVLJANJE.md` and `KAD_ZAPNE.md` are in Croatian, for Jure; code and `docs/` are in English.
- Server code runs on Linux and Windows: `pathlib`, no shell specific commands. Linux only parts live in `server/deploy/`. Python 3.12, few dependencies; ask before adding one.
- After a change: [BUILD_LOG](docs/BUILD_LOG.md) gets one entry (what, why, what proved it, what surprised you), DECISIONS a new one when you decided something.

**Checks before a pull request**

```bash
python -m pytest -q                         # 2 minutes
python tests/e2e/whole_path.py              # the whole path with stand ins, 15 minutes; needs ffmpeg, node and playwright
```

On his Windows laptop, after a merge: `tools\update_laptop.cmd`. To see what Hermes does with new rules before they go live: `tools\try_hermes.cmd`.

## 5. Security, everywhere

- No secret in git, in a chat, in a log or on a screen. Settings are read from the `.env` (`MAMA_ENV`, else `/etc/mama-pipeline/.env` on Linux, `%LOCALAPPDATA%\mama-pipeline\.env` on Windows) and `client.toml` on mom's laptop.
- No picture, voice or footage of mom in this public repository.
- The inbox listens only on the Tailscale address, and every request needs a device token.
- Only transcript text, script text and still images may leave the server, and only to Nebius: at most 20 images per Hermes session and 6 per check (D15). Never video, never audio.
