# Decisions

Status: ✅ decided, ❓ open (needs Jure), 🔁 revisit later.

| # | Decision | Status |
|---|---|---|
| D1 | Several videos in one camera connection | ❓ |
| D2 | Wipe camera only after server receipt | ✅ |
| D3 | Hermes edits, code guards | ✅ |
| D4 | Mail attachment only, 17 MB target | ✅ 🔁 |
| D5 | Shadow mode first, then auto | ✅ |
| D6 | Credentials line on the cover | ❓ |
| D7 | Custom resumable upload instead of Syncthing | ✅ |
| D8 | Server hardware | ✅ 🔁 |
| D9 | Camera settings | ✅ |
| D10 | No prop tags in v1 | ✅ |
| D11 | Acceptance criteria in Gherkin (BDD) | ✅ |

## D1 Several videos in one connection ❓
Mom may record two or three different videos before plugging in. One script for all of them breaks the edit.
Options:
- A: rule "one connection = one video". Simplest UI; relies on mom remembering.
- B (recommended): the client groups clips by recording time; a gap above 20 minutes starts a new group. If there is more than one group, screen E2b shows each group with a thumbnail and its own script field. One group behaves exactly like A.
Default if Jure does not decide: B. The manifest already supports several videos.

## D2 Wipe only after server receipt ✅
The camera is the last copy to go. Order: copy to mom's disk, verify, upload, server verifies hashes, receipt, wipe. If the upload fails, the camera keeps the clips and the next connection wipes whatever the server confirmed meanwhile.

## D3 Hermes edits, code guards ✅
Jure's choice (30 Nov 2026): Hermes edits the video and sends it to mom, the way Claude edits mom's videos today with the `mama-video` skill.
To keep surprises rare without anyone approving: the heavy, always identical work (join, transcribe, find smiling frames) is code; Hermes does the judgement (title, cuts, cover, looking at frames) and the render; Hermes can send only through `mamactl submit`, a code gate with independent checks. A failed gate gives Hermes one second chance, then holds the job for Jure. An earlier version of this decision had no agent in the loop; it was replaced because Hermes, guarded by the gate, gives the same safety and lets the edit improve through the skill.

## D4 Attachment only, 17 MB ✅ 🔁
Gmail limits a message to 25 MB including base64 overhead. 17 MB file is safe. For a 60 s video that is about 2.2 Mbit/s total, enough for phone viewing (platforms re encode anyway). Revisit if mom's videos get longer than about 90 s: then add a private link (Tailscale Funnel or Google Drive).

## D5 Shadow mode first ✅
The first 5 jobs mail the result to Jure only. When 5 in a row are good enough to send unchanged: `mamactl mode auto`.

## D6 Credentials on the cover ❓
Jure wants mom's credentials on the opening frame. Needs the exact text (for example her title and qualification) and whether it shows only on the cover or also in the banner. Until decided, `credentials` stays empty and the editor draws nothing.

## D7 Custom resumable upload ✅
Syncthing was considered. With the "wait until the server confirmed" flow, the client needs an explicit receipt per file, which a direct API gives for free. Fewer apps on mom's laptop, about 200 lines of code, fully under our control.

## D8 Server hardware ✅ 🔁
Target: HP ProBook (Linux), always on, after the SSD or SATA cable is fixed. Bridge: MacBook Pro 13 2019 with capped threads and the medium Whisper model. Later option: small cloud server; moving is copying `/data` and `.env`.

## D9 Camera settings ✅
Set once on the Pocket 3: video 1080p in 9:16 (1080x1920), 30 fps, colour mode normal (not D-Log M, not HLG). Matches the editor's 1080x1920 at 30 fps and keeps uploads small.

## D10 No prop tags in v1 ✅
Tags with grams and kcal need exact positions on objects; a wrong position is visible on the cover. v1 covers use hook and subtitle only. v2: VLM proposes positions, precheck verifies.

## D11 Acceptance criteria in Gherkin ✅
Behaviour is specified as BDD scenarios in `features/*.feature`, one tag per block (`@block-X.Y`). A block is done when its "Done when" check passes and its scenarios pass: automated ones through `pytest-bdd` step definitions in `tests/acceptance/`, `@manual` ones checked by Jure and logged in BUILD_LOG.md. English keywords so the tooling runs them; mom's texts quoted exactly from UX_COPY_HR.md.
