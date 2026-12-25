# Testing: every part alone, then the whole chain

<img src="images/test_map.svg" alt="Seven parts in a row: Camera, App, Inbox, Worker, Hermes, Gate, Mail, with six handshakes H1 to H6 between them. Below, six bars show which parts each end to end test covers: E2E 1 Golden from Worker to Mail, E2E 2 Door from Inbox to Mail, E2E 6 Weekly self test from Inbox to Mail, E2E 3 Stick from App to Mail, E2E 4 Camera and E2E 5 Mom from Camera to Mail" width="100%">

## The idea in three lines

1. **Each part is tested alone** with unit tests (does the upload resume at the right byte, does the gate catch text over a face).
2. **Each handshake is tested** where two parts meet (H1 to H6): if both sides keep the contract, the parts fit together.
3. **The chain is tested end to end** (E2E 1 to 6), each test a bit longer than the one before, until mom does the last one at home. E2E 6 keeps running every Sunday, forever.

When a later E2E fails, the shorter ones tell you where: if E2E 1 passes and E2E 2 fails, the problem is in the upload, not in Hermes.

## The handshakes

| # | Between | What crosses | Test asserts | Where | First in step |
|---|---|---|---|---|---|
| H1 | Camera → App | video files on a drive | the app finds every clip, ignores other drives, never touches a clip twice | `tests/unit/test_detect.py`, fake `DCIM` folder | 15 |
| H2 | App → Inbox | manifest, chunks, receipt | manifest valid against `contracts/manifest.schema.json`; a resumed upload equals the original byte for byte; the receipt hashes match | `tests/unit/test_upload.py`, `tests/acceptance` | 13 |
| H3 | Inbox → Worker | one job per package, with its kind | finalize twice gives one job; kind, names and scripts arrive unchanged | `tests/unit/test_inbox.py` | 13 |
| H4 | Worker → Hermes | `task.md` and the prepared job folder | every input Hermes needs exists before Hermes starts; time limit kills Hermes after 60 min | `tests/unit/test_hermes_edit.py` (Hermes replaced by a fake that writes known files) | 9 |
| H5 | Hermes → Gate | `decision.json`, `config.json`, `out.mp4`, `mamactl submit` | invalid JSON is rejected; text over face is caught; second failure holds | `tests/unit/test_gate.py` with saved good and bad examples | 10 |
| H6 | Gate → Mail | the mail with the attachment | subject and text equal UX_COPY_HR.md; one mail per series part; attachment at most 25 MB; shadow mode never mails mom; self test never mails mom | `tests/unit/test_deliver.py` (SMTP replaced by a local fake) | 11 |

The contracts that make handshakes testable live in [`contracts/`](../../contracts) and [ARCHITECTURE.md](../ARCHITECTURE.md). If a handshake test fails, one side broke the contract.

## The end to end tests

Each one is longer than the one before. Run them in this order the first time; afterwards `mamactl selftest` (E2E 6) covers most of the chain every week.

### E2E 1 · Golden (step 11)
| | |
|---|---|
| Covers | Worker → Hermes → Gate → Mail |
| Start | `mamactl enqueue ~/golden/3` on the build machine |
| Pass when | the edited video is in your inbox, Telegram says done, `mamactl show` lists every gate check as passed |
| Time | about 25 minutes |

### E2E 2 · Door (step 13)
| | |
|---|---|
| Covers | Inbox → Worker → Hermes → Gate → Mail, from Windows |
| Start | `python client\dev_upload.py <folder>` on your Windows laptop |
| Also do | stop the inbox for 30 s in the middle (Ctrl+C in the `mamactl dev` window, then start it again) |
| Pass when | the upload continues where it stopped, a job starts, the video is in your inbox |

### E2E 2b · Tailscale (step 15)
| | |
|---|---|
| Covers | the real network path: another machine → Tailscale → inbox on the server → mail |
| Start | `python3 dev_upload.py --server http://<windows laptop>:8787 ...` on the MacBook |
| Also do | Wi‑Fi off for 30 s on the MacBook in the middle; `curl` to the laptop's normal Wi‑Fi IP must time out |
| Pass when | the upload resumes, the video is in your inbox, the inbox answers only on the Tailscale address |

### E2E 6 · Weekly self test (step 14, on the server host from step 21, then every Sunday)
| | |
|---|---|
| Covers | Inbox → Mail, the same way a real upload goes, as device `selftest` |
| Start | `mamactl selftest`, or the timer every Sunday 06:00 |
| Pass when | it prints PASS with the time of every stage and Telegram says PASS |
| Why forever | it catches what breaks silently: expired app password, renamed model, full disk, Hermes update |

### E2E 3 · Stick (step 17)
| | |
|---|---|
| Covers | App → Mail, with a USB stick pretending to be the camera |
| Start | reboot your Windows laptop, plug the stick (fake `DCIM` folder, `dev_mode = true`) |
| Pass when | the app opens by itself, every screen matches UX_COPY_HR.md, one video, a series and a recipe each arrive in your inbox, the stick is emptied only after "Hvala ti, mama!" |

### E2E 4 · Camera (step 18)
| | |
|---|---|
| Covers | Camera → Mail, the real Pocket 3, on your laptop |
| Start | record 2 clips of 20 s with the D9 settings, plug in, choose file transfer |
| Pass when | the video made from your recording is in your inbox |

### E2E 5 · Mom (step 22)
| | |
|---|---|
| Covers | everything, at her place, with her |
| Start | she records a short video and follows the card |
| Rule | you watch and do not help; write down every moment she hesitates |
| Pass when | she did it alone and the video arrived (to you, shadow mode) |

## Chaos drills: break it on purpose

A system that runs alone must survive the usual accidents. Each drill is part of a step's check.

| Drill | How | Expected | Step |
|---|---|---|---|
| Worker crash | Ctrl+C during Whisper and during Hermes' render | job continues, transcription not repeated | 9 |
| Bad video | golden package with half the script not recorded | held, reason `script_coverage`, Telegram | 10 |
| Restart | CI kills the worker (`server-install`); on the server host a reboot with the lid closed | services back by themselves, a job still mails | 12, 20 |
| Server down | `systemctl stop mama-worker` on the server host | Healthchecks mails you within about 15 min | 20 |
| Connection drop | inbox stopped with Ctrl+C mid upload | upload resumes from the last chunk | 13 |
| Broken model | wrong model name in `.env`, `mamactl selftest` | FAIL with a reason naming the model | 14 |
| Camera pulled | unplug the stick during copying | nothing deleted, copy starts again on reconnect | 15 |
| No internet at mom's | laptop offline, plug camera | screen E5, camera not wiped, uploads later by itself | 16 |
| Bad update | publish a broken exe | the app falls back to the previous version | 18 |

## Does it fit the big picture?

The success criterion in [features/00_success.feature](../../features/00_success.feature), line by line, and the test that proves it:

| Line of the success criterion | Proven by |
|---|---|
| she connects the camera and chooses file transfer | H1, E2E 4 |
| she clicks "Jedan video", pastes her script and clicks "Pošalji" | E2E 3, scenarios in `02_script.feature` |
| she waits until she sees "Hvala ti, mama!" | H2 receipt, E2E 3 |
| she unplugs the camera and closes the laptop | wipe only after receipt (`03_send.feature`), E2E 3 |
| she receives an email with the finished video | H6, E2E 1 to 6 |
| the video is ready to post without changes | golden comparison (Blocks 2.4 and 2.5), the gate (H5), 5 shadow videos (Block 7.1) |
| Jure did nothing in between | E2E 5 with mom, then auto mode (Block 7.1) |

## When to run what

| Moment | Run |
|---|---|
| every push | docs, unit, acceptance tests (GitHub Actions, about 1 minute) |
| after changing the skill or the editor | golden set (`~/golden/report.md`) and `mamactl selftest` |
| after every block from Block 3.3 on | `mamactl selftest` |
| every Sunday | E2E 6 by itself |
| after any change on mom's laptop | ask her for one real video, or wait for the next one in shadow mode |
