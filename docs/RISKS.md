# Risks and failure modes

Each row: what can go wrong, how we notice, what the system does.

## Camera and mom's laptop
| # | Failure | Detection | Handling |
|---|---|---|---|
| R1 | Mom taps Webcam or Cancel on the camera, no drive appears | camera on USB but no drive for 20 s | screen E1 with a picture of the right option |
| R2 | Windows does not recognise the DJI drive (known issue on some PCs) | same as R1, persists | test at install; fix is reinstalling the DJI device in Device Manager; fallback microSD card reader |
| R3 | Mom mixes two sessions in one connection | Hermes sees two unrelated topics | rule on the card (one session, one connection); Hermes holds and says what it found (D1) |
| R4 | Camera unplugged during copy | file read error | stop, keep partial copy out of the package, show E1 again on reconnect; nothing wiped |
| R5 | Laptop goes to sleep or lid closed during upload | upload stalls | app keeps PC awake; if it sleeps anyway, resume on wake |
| R6 | Unsigned exe warning (SmartScreen) | at install | Jure installs it in person |
| R7 | Mom's disk fills up | free space check before copy | screen E6, camera not touched |
| R8 | Wrong camera settings (D-Log M, HLG, 16:9) | prepare stage probes streams | job held with clear reason; Jure fixes the setting |
| R9 | External mic off or out of battery, voice quiet | loudness and speech checks | editor normalises to -14 LUFS; if speech share is tiny, held |
| R28 | A bug in the app shows up after installation, Jure in Berlin | client report, mom calls | remote update (`mamactl client publish`), automatic fallback to the previous version |

## Network and server
| # | Failure | Detection | Handling |
|---|---|---|---|
| R10 | Tailscale device key expires after 180 days | client health check fails | disable key expiry by hand for both devices at setup; tagging alone does not (FACTS T1) |
| R11 | Internet down at mom's | upload retries fail | screen E5, auto resume next start, camera not wiped |
| R12 | Server down (like the current SSD problem) | Healthchecks ping missing | Jure gets mail; clips wait on mom's laptop |
| R13 | Two packages at once | queue | sequential processing |
| R14 | Worker crash mid job | stage not marked done | resume from last finished stage on restart |
| R15 | Server disk full | worker checks free space before each job | held + Telegram |
| R16 | Old laptop as server is slow or hot | weekly self test timings | medium Whisper model, capped threads; up to an hour per video is acceptable |
| R33 | Old laptop battery swells from being always on the charger | report shows battery health where available | battery limit at 80 % only where `tlp-stat -b` shows vendor support (FACTS B7; HP is not on TLP's list), otherwise remove the battery if it is removable; check it at every visit |
| R34 | Power cut at mom's | Healthchecks alarm | BIOS power on after AC loss where available, services start on boot; mom switches it on otherwise |

## Editing quality
| # | Failure | Detection | Handling |
|---|---|---|---|
| R17 | Whisper mishears dialect or invents "Hvala što pratite kanal" | low word probability, script comparison | skill rules + script as reference for fixes |
| R18 | Weak or wrong hook | not detectable automatically | shadow mode first 5 videos; skill title rules |
| R19 | Cover frame without a smile | VLM check | next candidate, else held |
| R20 | Text over face or mouth | VLM on stills | held |
| R21 | Camera handling visible at start, end or clip joins | VLM on contact sheets | move cut, replan once, else held |
| R22 | Mom skipped script lines | coverage below 0.70 | held, Jure decides (record rest, end card, or end early) |
| R23 | LLM returns invalid JSON | schema validation | one repair attempt, else stage fails |
| R24 | Nebius model renamed or removed | test-llm at setup, weekly self test | model names in `.env`, swap without code change |
| R29 | Hermes gets stuck or loops | no submit after 60 min | Hermes stopped, job held, Telegram |
| R30 | Hermes does something outside the job | profile limited to the job folder, no mail or message tools | the only way out is `mamactl submit` through the gate |
| R31 | A Hermes update changes flags or behaviour | weekly self test | Telegram on Sunday; pin the Hermes version on the server if needed |
| R32 | Hermes cannot see images with a Nebius model | Block 2.1 check | DeepSeek V4.1 Flash sees images natively in the profile (FACTS H15, tested 14 Dec); the gate's own image checks still run |
| R35 | The phone records mirrored, a diploma or logo reads backwards | mirror check in `prepare` (E21) | turned back by itself; without readable text `task.md` says "not checked" |
| R36 | Graphics cannot be drawn (Node, browser, a bad entry) | `work/graphics.json`, weekly health message | the video goes out without them; `python server/graphics/gfx.py install` |
| R37 | Hermes edits his installed skill instead of the repo | weekly health message compares the two | bring the change back as a pull request, then `python tools/profile.py` |

## Delivery
| # | Failure | Detection | Handling |
|---|---|---|---|
| R25 | Video too big for mail | postcheck size | editor targets 25 MB; if still above, re-encode once at lower bitrate |
| R26 | Google stops app passwords | SMTP auth error | held + Telegram; switch deliver to Gmail API OAuth |
| R27 | First mail lands in spam | mom does not see it | at install send a test mail and mark "not spam" together with mom |
