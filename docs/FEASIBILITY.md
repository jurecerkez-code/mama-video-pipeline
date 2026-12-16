# Technical feasibility, 16 December 2026

What was tried for real, what only exists in code, and what that means for the trip on 22 December. Everything marked "proven" was run on mom's real recordings or on a fresh Ubuntu server, not only in a unit test. It replaces the short table in [STATUS.md](STATUS.md#technical-feasibility) of 5 December.

## Verdict

**Feasible.** The editing, the graphics, the mirror check, the install, the cleaning and the rollback work. Two links have never been run in one piece: Hermes using the new rules by himself, and a mail that really goes out. Both need Jure's laptop and keys, take one evening, and should be done before 22 December. Until five videos in a row need no change, the pipeline stays in shadow mode and only Jure gets the videos (D21).

## What was measured

Two raw phone recordings (golden 1, histamin, 98 s; golden 4, burnout, 94 s) went through the code of this branch on a cloud machine with 2 cores and no graphics card. The decisions (title, captions, which graphics) were made by Claude, not by Hermes.

| Step | Golden 4, 94 s of raw video | Note |
|---|---|---|
| Join, mirror check, join again turned back | 4 min 7 s | a recording that is not mirrored needs about half |
| Transcript (Whisper large-v3) | 3 min 20 s | |
| Hermes | not measured here | his limit is 45 minutes |
| Render with graphics, final quality | 9 min 3 s | golden 1 with the faster preset: about 5 min |
| **Without Hermes** | **about 17 min** | |

| Quality | Golden 1 | Golden 4 |
|---|---|---|
| Length: raw, old approved cut, new cut | 98 s, 87.2 s (same editor, old pause rule), 93.7 s | 94 s, 80.8 s, 87.7 s |
| Cuts | 3 instead of 18 | 8 |
| Voice against lips (limit 15 ms) | 10 ms | 10 ms |
| Loudness (target -14) | -14.2 LUFS | -14.2 LUFS |
| Size | 24.8 MB | 24.8 MB |
| Mirrored recording | found and turned back | found and turned back |
| Graphics | 3 drawn, 1 with an invented number refused | 3 drawn |

## Piece by piece

| Piece | Proven | Not proven |
|---|---|---|
| Natural pauses (E19) | two recordings measured | Jure's ear; a recipe, a series, srce and akne |
| Graphics (E22) | five templates on a fresh Ubuntu 24.04 in CI, three real graphics in each of two videos | Hermes choosing them himself; on Windows |
| Mirror check (E21) | 4 of 4 on two recordings and their flipped copies; both corrected in the real prepare stage | a recording without any text stays as it is, and says so |
| Server from zero | `bootstrap.sh` twice in a row on a fresh Ubuntu 24.04 in CI, services, timers, graphics and text reader on | the HP itself, and Tailscale on it |
| Update and rollback | a broken tag went back by itself in CI, services came up again | an update with a real self test video (`SELFTEST_DIR`) |
| Cleaning | in CI and in tests: layers, raw clips, held jobs, self tests; nothing goes without a finished video | a month of real use |
| Notebook of corrections | commands and review page, in tests | the weekly round with Hermes |
| Mail to mom | code and tests; only when the pipeline and the job are both in `auto` | never sent for real: needs the Gmail app password |
| Pocket 3 | file names and wipe logic in tests | a full run with the real camera |
| A reach for the lens in the middle of a video | at the start and the end the gate looks | between cuts nobody looks in code yet (E23) |

## Disk

For one video of about 95 s:

| What | Size | How long |
|---|---|---|
| Working files of the render | 2.6 GB | 7 days |
| Raw clips | 0.23 GB from the phone; the Pocket 3 is not measured | 7 days |
| Joined recording, for corrections | 0.24 GB | 30 days |
| Finished video, every version | 25 MB | for good |

With five videos a week (an assumption) that settles at about 20 GB, plus about 7 GB of finished videos a year for each version kept. A 256 GB disk is enough for years, and the disk guard starts at 15 % free.

## Cost

No new subscription. HyperFrames and RapidOCR are Apache 2.0, GSAP is free of charge, all three run on our machine. Nebius is used as before, for Hermes and the gate; the graphics add nothing but a few lines to his answer. What one video costs in tokens has not been measured.

## What can go wrong

| Risk | What happens |
|---|---|
| Hermes picks a weak or needless graphic | Jure sees it in shadow mode, says so, it becomes a correction. `MAMA_GRAPHICS=0` switches graphics off |
| Node, the browser or the text reader is missing | the video goes out without it; the weekly Telegram says which one is off and the command that fixes it |
| HyperFrames changes | the version is pinned; an update is a commit with a demo before and after |
| The server is slower than expected | an hour per video is still fine, mom gets it by mail |
| Transcript errors | six places in golden 4 needed a correction (for example "o burn -outu", "pridržavaju", "tiskobe"); this is still the weakest link, and Hermes must catch it |

## Before 22 December, in this order

1. Merge, then `tools\update_laptop.cmd` on the laptop. It must end with "Sve je spremno".
2. Golden 1 through the worker with Hermes: does he choose sensible graphics and leave the pauses alone?
3. `mamactl test-mail`, then one whole video to Jure's own mail.
4. `SELFTEST_DIR` in the `.env`, then `mamactl selftest` must say PASS.
5. One clip from the Pocket 3 from the camera to the mail.

If 2 fails, the trip still stands: the install does not depend on the quality of the edit.
