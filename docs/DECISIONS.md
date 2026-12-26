# Decisions

Status: ✅ decided, ❓ open (needs Jure), 🔁 revisit later.

| # | Decision | Status |
|---|---|---|
| D1 | Three kinds: one video, series, recipe | ✅ |
| D2 | Wipe camera only after server receipt | ✅ |
| D3 | Hermes decides, code renders and guards (revised 4 Dec 2026) | ✅ |
| D4 | Mail attachment only, 25 MB target (revised 7 Dec 2026) | ✅ 🔁 |
| D5 | Shadow mode first, then auto | ✅ |
| D6 | Mom's name tag and booking card on every video, nothing on the cover (decided 7 Dec 2026) | ✅ |
| D7 | Custom resumable upload instead of Syncthing | ✅ |
| D8 | Server host | ❓ |
| D9 | Camera settings | ✅ |
| D10 | No prop tags in v1 | ✅ |
| D11 | Acceptance criteria in Gherkin (BDD) | ✅ |
| D12 | Croatian transcription chosen by measurement | ✅ |
| D13 | Mom's app: small branded window, text or files in every field | ✅ |
| D14 | Jure's own Gmail, Telegram bot and Nebius key while building | ✅ 🔁 |
| D16 | Versions and a review page with a timeline; v2 later | ✅ |
| D15 | Still images to Nebius: up to 20 per Hermes session, 6 per gate attempt | ✅ |
| D17 | Two keys: Hermes checks the finished video, the code measures it, the mail needs both | ✅ |
| D18 | Brand kit with fixed assets, a 2 s outro, render in layers | ✅ |
| D19 | Mom asks for changes by replying to the mail; the hackathon Gmail becomes the pipeline Gmail | ✅ |
| D20 | The server heals and cleans itself; an archive disk; mom's laptop copies stay for now | ✅ 🔁 |
| D21 | One Nebius model sees, edits and checks; corrections become general rules | ✅ |
| D22 | Natural pace, graphics from templates, a server that keeps itself right | ✅ |
| D23 | Mom changes a finished video in her own app ("Moji videi"); mail replies wait | ✅ |
| D24 | The video comes back to her app: a sound when it is ready, a tidy folder, full quality; in shadow mode Jure lets it through first | ✅ |
| D25 | Her icon opens the app at any time; downloading the newest version deletes the older ones | ✅ |

## D1 Three kinds: one video, series, recipe ✅
Jure's decision (1 Dec 2026). When mom connects the camera the app asks **"Što šalješ?"**:
- **Jedan video**: one topic, one recording session (it may be cut, but it is one video). Optional script.
- **Serijal**: several parts on one topic, recorded in one session. She types the series name and the number of parts; a script per part is optional. Hermes assigns the clips to parts by the scripts, or by what is said in the transcript when there are none.
- **Recept**: one video from many shots. She types the recipe name; the recipe text is optional.

Rule for mom (on the card): one recording session, one camera connection. A series or a recipe is recorded completely, then the camera is plugged in, sent and wiped, before the next session. This keeps every package one kind and removes all guessing about what belongs together.

## D2 Wipe only after server receipt ✅
The camera is the last copy to go. Order: copy to mom's disk, verify, upload, server verifies hashes, receipt, wipe. If the upload fails, the camera keeps the clips and the next connection wipes whatever the server confirmed meanwhile.

## D3 Hermes decides, code renders and guards ✅
Jure's choice (30 Nov 2026, revised 4 Dec 2026): Hermes makes the editing decisions the way Claude does today with the `mama-video` skill, and code does everything that is always the same.

- **Hermes** (one short session per attempt): reads the transcript, the script and the frames, writes `decision.json` and `config.json`, runs the editor's `plan`, looks at the cover and the preview, fixes them, and ends. It does not render and it does not send. When the job cannot be done right it ends with `"hold": true` and a Croatian reason in `decision.json`.
- **The worker** (code): prepare, analyze, candidates, then after Hermes runs `plan` again itself, the gate's checks before the render, the render, the gate's checks on `out.mp4`, and the mail. Every frame the gate judges is made by code, never taken from Hermes.
- A failed gate gives Hermes one second chance: a new session with the gate's reasons in `task.md`. A second failure holds the job for Jure. A vision model that does not answer is retried later and does not use up that chance.

Why it was revised: in the first version Hermes also rendered (25 to 40 minutes inside one session) and called `mamactl submit` itself. Sessions ran into their turn and time limits, a render could outlive its session with nobody left to submit, and the gate judged pictures Hermes had made. Rendering and sending are always the same steps, so they belong to code; the judgement stays with Hermes and keeps improving through the skill.

The first version (30 Nov) had no agent in the loop at all; it was replaced because Hermes, guarded by the gate, gives the same safety and lets the edit improve through the skill.

## D4 Attachment only, 25 MB ✅ 🔁
Jure's choice (revised 7 Dec 2026): the video reaches mom by mail as an attachment, capped at 25 MB (`MAX_MAIL_MB=25`, also the render's `max_mb`).

Why 25 and not 17: mom's videos run about four minutes, and 17 MB gave about half the video bitrate of Claude's approved renders (28.5 MB), so the picture was visibly softer. Gmail's SMTP server takes messages up to 35,882,577 bytes after base64 encoding (FACTS M2), so a 25 MB file (about 34.2 MB encoded) fits; 27 MB would not. 25 MB still gives about 13 to 15 % less video bitrate than Claude's 28.5 MB; no attachment can carry more than about 26 MB. Before the first real job, `mamactl test-mail --attach <a 25 MB mp4>` proves it on Jure's account; if mom's own mail provider refuses big mails, the fallback is a private link (Tailscale Funnel or Google Drive).

First version (30 Nov): 17 MB, from the belief that the 25 MB message limit left only about 18 MB of file.

## D5 Shadow mode first ✅
The first 5 jobs mail the result to Jure only. When 5 in a row are good enough to send unchanged: `mamactl mode auto`.

## D6 Mom's name tag and booking card ✅
Decided by Jure on 7 Dec 2026 after mom's request (her Word script and WhatsApp: her titles on screen and a "naruči se" button):
- Name tag on every video, NOT on the cover: lower left below the captions, for 5 s from the moment the intro leaves (about 3 to 4 s after she starts talking; she asked for "3 s after I start", starting at the intro end keeps the cover clean). Text, female forms chosen by Jure: `Ružica Čerkez` / `mag. ing. prehrambene tehnologije` / `nutricionistica, fitoterapeutkinja`. Not "nutricionist, fitoterapeut" and not the initials "R.Č.".
- Booking card instead of the plain `nutricentarzg.com` card: `Konzultacije o prehrani`, a green `NARUČI SE` button and `nutricentarzg.com`, at the bottom below the captions, from her closing sentence to the end. A button inside a video cannot be clicked: the real link goes in the post or on the profile (link in bio, Facebook page button).
- Built as editor change E13 (on by default; `name_tag: false` and `card_style: "text"` turn them off). The cover credentials line (E3) is dropped.

Earlier draft (1 Dec 2026, from what Jure told): a credentials line under the subtitle pill on the cover; replaced by the above.

## D7 Custom resumable upload ✅
Syncthing was considered. With the "wait until the server confirmed" flow, the client needs an explicit receipt per file, which a direct API gives for free. Fewer apps on mom's laptop, about 200 lines of code, fully under our control.

## D8 Server host ✅
Jure, 24 Dec 2026: a used laptop or a small computer, bought for this, standing at mom's on the same router. Not his ProBook and not the Mac mini of 2012 (4 GB of memory and stuck at the start). 16 GB of memory, an SSD of 256 GB, an x86-64 processor from 2016 or later. Uploads stay in the house, the battery is held at 80 %, and when he moves to Croatia it is already there. Moving to another machine: POSTAVLJANJE, part 5.

## D9 Camera settings ✅
Set once on the Pocket 3: video 1080p in 9:16 (1080x1920), 30 fps, colour mode normal (not D-Log M, not HLG). Matches the editor's 1080x1920 at 30 fps and keeps uploads small.

## D10 No prop tags in v1 ✅
Tags with grams and kcal need exact positions on objects; a wrong position is visible on the cover. v1 covers use hook and subtitle only. v2: VLM proposes positions, precheck verifies.

## D11 Acceptance criteria in Gherkin ✅
Behaviour is specified as BDD scenarios in `features/*.feature`, one tag per block (`@block-X.Y`). A block is done when its "Done when" check passes and its scenarios pass: automated ones through `pytest-bdd` step definitions in `tests/acceptance/`, `@manual` ones checked by Jure and logged in BUILD_LOG.md. English keywords so the tooling runs them; mom's texts quoted exactly from UX_COPY_HR.md.

## D12 Croatian transcription ✅ ParlaSpeech HR model by measurement, confirmed in Block 1.3
Captions show every word mom says, so the transcript must be right. No speech model is error free, so correctness comes from four layers:

1. **The best model for her voice, measured, not assumed.** Candidates, all free, local, CPU, Croatian ([FACTS A1 to A4](FACTS.md#croatian-transcription)):

   | Model | License | Published Croatian result |
   |---|---|---|
   | `openai/whisper-large-v3` (today's editor) | MIT | about 14.5 % WER, 5.1 % CER on FLEURS |
   | `GoranS/whisper-large-v3-turbo-hr-parla` (fine tuned on Croatian parliament speech plus 400 h) | Apache 2.0 | 8.7 % WER on FLEURS |
   | `BuzzASR/croatian` (fine tuned large-v3, EMNLP 2026) | MIT | 10.6 % WER, 3.4 % CER on FLEURS |

   | `5roop/whisper-large-v3-ParlaSpeech-HR` (large-v3 fine tuned on Croatian parliament speech) | CC BY SA 4.0 | none published |

   Published numbers are read speech from other people. **Measured on 4 of mom's own recordings on 2026-12-01 ([ASR_BENCHMARK.md](arhiva/ASR_BENCHMARK.md)): the ParlaSpeech HR model 4.6 % WER, large-v3 6.9 %, the other three 11 to 15 %.** Default: the ParlaSpeech HR model, large-v3 as fallback. Block 1.3 confirms it with references Jure checks by ear and checks that its word timings keep the captions in sync. Cloud services were left out: they cost money or send her voice to a third party.
2. **Her script** fixes every sentence she wrote down (skill rule, already in place).
3. **Hermes proofreads** every caption sentence as Croatian and must fix or explicitly confirm every word the model was unsure about.
4. **The gate** rejects a video while any uncertain caption word is unconfirmed, or while the transcript has a repeated phrase or words after her last speech (models invent "hvala" in silence) (ARCHITECTURE section 7). Shadow mode lets Jure read the first videos before mom gets them.

Audio quality matters as much as the model: the Creator Combo's DJI Mic 2 connects straight to the Pocket 3 ([FACTS D8](FACTS.md#dji-osmo-pocket-3)). Block 5.3 records the same text with and without it; if the mic clearly lowers errors, it goes on mom's card.

## D13 Mom's app: small branded window, text or files in every field ✅
Jure's decision (1 Dec 2026, design session on the canvas "Mama Uploader: ekrani za mamu").
- **Look:** nutricentarzg.com's own colours, Google Sans and card style ([client/ui/DESIGN.md](../client/ui/DESIGN.md)), her logo top left. No stock UI look.
- **Greeting:** "Dobro jutro, mama", "Bok, mama" or "Dobra večer, mama" by the laptop clock, and a question that changes once a day from a fixed list. Plain rules, no AI in the app.
- **Text or files:** every text field takes typed or pasted text, a dropped Word or text file, or one chosen in the normal Windows Open dialog. A series takes all texts at once by default and Hermes matches them to the parts; "Želim sama povezati" lets her link one text per part.
- **Sending:** "Ne vadi kameru i ne zatvaraj laptop." with a bar that always moves, the clip being sent, percent and minutes left. Then "Hvala ti, mama!" with a soft sound.
- **Technology:** `pywebview` instead of tkinter, because tkinter has no file drop without an extra package and cannot show this design; pywebview gives the full path of a dropped file and the native Open dialog, and draws with WebView2, which Windows 11 includes (FACTS W1 to W4). The server adds `python-docx` to read Word files, so the client stays small.
- Later (not v1): publishing and a schedule, see [the old plan, Later](arhiva/IMPLEMENTATION_PLAN.md).

## D14 Jure's own Gmail, Telegram bot and Nebius key while building ✅ 🔁
Jure's decision (1 Dec 2026).
- **Mail:** the pipeline sends from Jure's own Gmail with an app password named `mama-pipeline`, instead of a new address only for this. Faster to start; in shadow mode every mail goes to Jure anyway.
- **Risk, accepted for now:** an app password gives the app access to the whole Google account, not only sending ([FACTS M3](FACTS.md#mail-tailscale-monitoring)). So the `.env` that holds it stays on Jure's laptop and later the server host (never in git, never in a chat), and Hermes' profile `mama` cannot read it on the server host (ARCHITECTURE section 6). If the laptop or the `.env` is ever lost, remove the app password in the Google account; changing the Google password also revokes it.
- **Telegram and Nebius:** Jure's existing bot and his existing Token Factory key.
- 🔁 **Revisit before auto mode (Block 7.1):** mails to mom then come from Jure's address. Decide then whether that stays or a dedicated sender takes over (only `SMTP_USER` and `SMTP_APP_PASSWORD` change).

## D15 Still images to Nebius ✅
Jure's decision (4 Dec 2026). The earlier rule allowed at most 4 still images per job, but a real edit needs more: Hermes looks at the candidate sheet, both contact sheets, the cover and the preview, often two or three times while it fixes them, and the gate asks its own questions. The rule now:
- Only transcript text, script text and still images of the job go to Nebius. Never video, never audio.
- At most 20 still images per Hermes session (the skill tells Hermes to look on purpose, not to scan).
- At most 6 still images per gate attempt: cover and preview before the render, then the first frame, the card frame and the start and end sheets cut from `out.mp4`. Asking again about the same image after an empty answer does not count as a new image.

## D16 Versions and a review page with a timeline; v2 later ✅
Jure's choice (5 Dec 2026, option C of [STATUS.md](arhiva/STATUS.md#timeline-and-versions-for-the-editing-jure-chose-c-on-5-dec-decision-d16)). Correcting a video by a free text prompt meant redoing everything and losing track of what changed.
- **Versions:** every video that passes the gate is kept as `versions/v<n>/` with what made it and a note of why it exists (first edit, or Jure's corrections).
- **Review page:** served by the inbox over Tailscale, Croatian, works on the phone. Watch a version, click a second on the timeline or a word, write what is wrong, collect several comments, then "Napravi v<n+1>".
- **Hermes repairs, it does not start over:** the worker translates every comment into the source second and the words there; Hermes changes only those places and keeps every other decision.
- **v2 (FACTS P7) later:** it is macOS and Linux only and days old, so it is tried on the Ubuntu server host once that runs in Zagreb, never with `v2 push` for mom's footage.
- Details: ARCHITECTURE section 5, "Versions and the review page".

## D17 Two keys: Hermes checks the finished video, the code measures it, the mail needs both ✅
Jure (12 Dec 2026): Hermes must analyse the video, follow the cookbook, check that everything is right, and only then may the video go to mom; the check covers the whole video, technically right, made to convert, simple to follow.
- **Two Hermes sessions per job:** session A analyses and decides (`decision.json`, `config.json`); the worker renders; session B checks the finished `out.mp4` against `references/checklist.md` with stills cut by the code and writes `review.json`. One way back from B to A with the reasons, a second failure holds the job.
- **The cookbook (`references/kuharica.md`)** is Claude's approved `mama-video` skill, word for word, kept equal by a test, so Claude and Hermes never drift apart.
- **The code measures the rest (`quality.json`):** format, size, loudness, black or frozen frames, sharpness, lip sync, cuts inside words, zoom timing, safe zone, text off her face, caption reading speed, time to the first word, dead air, length, card and outro time. Limits in `assets/brand/quality.json`, first measured on the approved golden videos.
- **Two keys:** the gate mails only when `review.json` approves every point and `quality.json` passes. Hermes still has no way to mail anyone.
- Whether a video converts shows only in the platform statistics (Later: Learn); the card makes sure every video follows the recipe that already worked.
- Blocks 2.2 and 2.3.

## D18 Brand kit with fixed assets, a 2 s outro, render in layers ✅
Jure (12 Dec 2026): the credentials are not made again for every video; an outro with a call to action; as efficient as possible while staying exact.
- **Brand kit:** `assets/brand/brand.json` holds every fixed text, colour, font and position; `tools/make_brand_assets.py` draws the name tag, the booking card (bottom and top) and the outro once; the gate checks each brand layer against its approved hash. A change of a title is one edit in `brand.json`, new assets, and Jure's approval.
- **Outro:** 2 s after her last frame, with the logo, "Konzultacije o prehrani · nutricentarzg.com" and "Prati za još savjeta". Jure chose it; mom approves its look before it goes into the kit. It adds 2 s to every video.
- **Music:** 3 or 4 ready beds instead of synthesis for every video.
- **Render in layers:** cuts and zoom, voice, and text plus brand plus mix, each reused while its inputs do not change; E11 moves the zoom from a Python loop to OpenCV. A text change then costs minutes, not the whole render.
- Blocks 1.4 and 1.5.

## D19 Mom asks for changes by replying to the mail; the hackathon Gmail becomes the pipeline Gmail ✅
Jure (12 Dec 2026).
- **Channel:** mom replies to the mail that brought the video, in her own words. A screen in her app ("Moji videi") may come later.
- **Pipeline Gmail:** the Gmail Jure made for a hackathon sends the videos and reads mom's replies (IMAP, app password, 2 Step Verification). It replaces Jure's own Gmail (D14), which the server should not read. Only mails from `MAIL_MOM` that answer a video mail are read.
- **Safety:** a confirmation mail says what will change before the work; an unclear request gets one question back; at most 3 changes per video a day; earlier versions can always be sent again; for the first weeks Jure can stop any change from Telegram.
- Block 7.2; Block 0.1 sets up the account.

## D20 The server heals and cleans itself; an archive disk; mom's laptop copies stay for now ✅ 🔁
Jure (12 Dec 2026): the server laptop is wiped and used only for this; it must repair itself and delete rubbish so it does not fill up.
- **Heals:** systemd restarts services, the worker resumes jobs (built); a hardware watchdog restarts a frozen machine; Healthchecks mails Jure when the server goes silent; the weekly self test catches silent breakage; updates come only from `server-v*` tags, run the self test, and roll back by themselves when it fails. BIOS "power on after AC loss" is set by hand at mom's.
- **Cleans:** render layers 7 days after `done` (long enough for mom's changes), raw clips after 30 days, logs capped, caches cleared; a disk guard cleans at once below 15 % and stops new uploads below 5 GB. Finals and versions are never deleted by the pipeline.
- **Archive disk:** Jure's idea, a portable USB disk on the server host that keeps a copy of the finals and versions (and, if he wants, of the raw clips before retention deletes them).
- 🔁 **Mom's laptop copies** (`Videos\Nutricentar`): stay until Jure decides; the device report warns when her disk runs low.
- Block 3.5.

## D21 One Nebius model sees, edits and checks; corrections become general rules; plan to the trip ✅
Jure (14 Dec 2026), after the audit of 14 Dec (13 Dec jobs: three of four title pairs swapped or retold, fewer zoom jumps than the approved videos because the source was cut into segments before the editor, sessions that render though `task.md` forbids it).
- **Christmas:** shadow mode. Every video goes to Jure first; he forwards it until five in a row need no change (Block 7.1), then `mamactl mode auto`.
- **Model:** `deepseek-ai/DeepSeek-V4.1-Flash-1017` for editing, for looking at frames and for the gate. It takes images on Nebius (FACTS H15); Nemotron leaves the profile. No Kimi (too expensive for what it gave Jure). No model bake off: the held out test videos are the check.
- **The finished video is looked at before it is sent** (replaces session B of D17): the code cuts stills from the rendered video and asks the same model directly with fixed questions; one Hermes repair, then a hold. The cookbook copy of D17 (`references/kuharica.md`) is dropped.
- **The skill is cleaned, not rewritten:** the existing `mama-video-auto` skill loses its contradictions, the chat run instructions and the answers of the test videos (those move to test data). What is always the same is computed by code (`intro_y`, `until_word`, `end` before a reach, a unique `card_from_word`, the pause rule, the mirror check); a single take is never cut into segments.
- **Corrections become general rules, approved by Jure:** when Jure tells Hermes a small thing, Hermes proposes how an existing rule changes (not a new line), and the skill changes only after Jure says yes. A measurable rule goes into the gate as a number instead.
- **Disk on the server:** only finished videos and their versions stay; raw clips and working files go 7 days after the mail, and the finals are copied to Jure. Changes D20's 30 days.
- **Brand assets made once:** name tag, booking card, banner and intro style, the music, and a 2 s outro (draft now, mom approves it at Christmas).
- Plan: the section Now of the [old plan](arhiva/IMPLEMENTATION_PLAN.md) (14 Dec).

## D22 Natural pace, graphics from templates, and a server that keeps itself right ✅
Jure (15 and 16 Dec 2026): the videos are too fast and cut what should stay; put everything from the plan in.
- **Pace:** pauses follow the punctuation (E19), a caption does not end on a leaning word (E20).
- **Graphics:** HyperFrames, for small layers only, not for the whole video: FFmpeg keeps the cut, the captions and the sound. Remotion does the same picture but took 114 s against 84 s for the same 18 s here, weighs about 511 MB and has a company licence. Five fixed templates, at most three per video, Hermes only fills them in. They are optional in the strict sense: no Node, no browser or a bad entry means a video without graphics, never a held video.
- **Mirror check** in the prepare stage, because two approved videos went out with a diploma that reads backwards.
- **Getting better:** every correction is saved in a notebook (`mamactl correction`). Once a week at most one becomes a rule, as a pull request that Jure merges. Hermes never changes his own skill on the server; the weekly health message reports when the installed skill differs from the repo.
- **Retention**, a change to D21: raw clips 7 days, but the joined recording 30 days, because the link in the mail promises corrections for 30 days. Without it a correction on day 8 could not be made.
- **Updates** restart the services, run the self test on a real recording (`SELFTEST_DIR`) and go back by themselves when it fails.
- What is proven and what is not: [FEASIBILITY.md](arhiva/FEASIBILITY.md).

## D23 Mom changes a finished video in her own app ("Moji videi"); mail replies wait ✅
Jure (22 Dec 2026): the review page did not open for her (it answers only on Tailscale, and the link lives in a mail), and he wants an editor in the app she already uses, as simple as the rest of it: a timeline where she picks the title, captions, sound, graphics or a sentence to cut, a change that carries its second, and one general box. "Ne želim da mora koristiti previše stvari."
- **Where:** a fourth card "Moji videi" on the first screen of Mama Uploader, and a "Moji videi" shortcut on her desktop that opens the same window. No browser, no link, no login: the app already reaches the inbox over Tailscale with its device token (D7), and a device sees only the videos it sent.
- **What she sees:** her videos with cover, date and one of three words (Gotov, Radim novu verziju, Jure ga gleda). One video plays from a copy on her laptop. When she pauses, the panel offers only what is on screen at that second: Naslov while the title shows, Grafika while a graphic shows, Slika proizvoda, Kraj videa on the booking card, the sentence she is saying (Titlovi, Izreži ovu rečenicu), and Zvuk always. The map comes from files the editor already writes (`plan.json`, `captions.json`, `graphics.json`, `config.json`), read by `pipeline/timeline.py`; nothing new is rendered for it.
- **Who changes what:** title, captions, music louder or quieter, strong noise cleaning, and removing a graphic or the product image are made by code (`pipeline/changes.py`) and take the fast mix when the render layers are still there (D20); since 24 Dec also cutting a sentence (E34, full render); new words on a graphic, the booking card and the general note go to one Hermes session with the second and the words (D16). Mixed changes: code first, then Hermes.
- **Limits** (from D19): only the latest version of a finished video, at most 3 rounds per video a day, an older version can always come back ("Vrati ovu", which saves it as the newest version and mails it). Shadow mode still mails every new version to Jure first (D5).
- **Look:** the app's light look plus a soft dark mode (green tinted charcoal, never black), following Windows until she presses the moon once; text at least 4.5:1 and the timeline zones 3:1 in both, checked by a test; every zone also has its name in the legend; keyboard: Space plays and pauses, arrows move 5 s.
- **Changes D19:** the app is the channel. Reading her mail replies (D19) is not built and waits until she asks for it; its scenarios (`features/12_changes_by_mail.feature`) were taken out and come back from git history with it. The review page stays for Jure.
- Block 7.2; texts E7 and E8 in UX_COPY_HR.

## D24 The video comes back to her app: a sound, a tidy folder, full quality ✅
Jure (22 Dec 2026): mom plugs the camera in and the video gets made; nobody asks her anything in between, she has other work. Not "close the laptop, the video comes by mail" but "take the camera out, the video comes here".
- **One place:** the app is where she sends, waits, watches, changes and downloads. The mail still goes out as a second copy, her screens no longer mention it.
- **Two sounds:** two notes mean "you can take the camera out" (as before); three rising notes mean "the video is ready", and the window opens on it (E9). It never opens over a send or over clips from the camera, and never leaves a video she is changing; it waits.
- **Waiting:** a video in the making is in "Moji videi" from the start, with four plain steps. The app asks the server every minute while something is being made, else every ten. The server does not need her laptop: a closed one gets the sound when it opens.
- **Download:** "Preuzmi video" gives 1080 x 1920 in full quality (E28), not the 25 MB mail version. It lands in `Videos\Gotovi videi\2026-12-22 Naslov\Naslov.mp4`; a new version takes its place (D25); every part of a series goes to one folder "2026-12-22 Serijal Ime" as "1 od 4 Naslov.mp4". The place is `finished_dir` in `client.toml` (`install.ps1 -Folder`). Raw clips stay in `Videos\Nutricentar`.
- **Shadow mode holds in the app too** (D5): until Jure presses "Pusti mami" on the review page, or runs `mamactl release <job>`, she reads "Jure ga gleda". Her own later changes to a released video come straight back to her. In auto nothing waits.
- **Later:** a button that schedules the video to several networks ([the old plan](arhiva/IMPLEMENTATION_PLAN.md)).

## D25 Her icon opens the app at any time; her download deletes older versions ✅
Jure (22 Dec 2026): the app must open when the camera is plugged in and also when she clicks it; the window must be much larger; and a system that only fills up does not keep itself.
- **Opening:** one icon, "Nutricentar". A click opens the window whether the app already runs hidden or not: on the camera's clips when it is plugged in, else on "Moji videi". Only Windows' own start (`--background`) and a start after an update stay hidden. The window takes the whole screen and the letters grow with it.
- **One home:** without clips there is no screen with three cards that lead nowhere. "Novi video" asks for the files first and then shows the three kinds.
- **Older versions:** "Preuzmi video" on the newest version is her yes to it. Once the whole file is on her laptop, the server deletes the older versions' videos, her laptop deletes its copies and the file she saved from an earlier version. What made them (`config.json`, `decision.json`, `meta.json`) stays in `versions/history/`, a few kB, so corrections can still be learned from. Nothing goes while a new version is being made, or when the newest video is not there.
- Her raw clips in `Videos\Nutricentar`: D27.

## D26 Code decides what code can know; the words are read before the render; a series is N ordinary videos ✅
Jure (24 Dec 2026): everything that did not work, was not finished or worked partly must work, as one system, so that it can be shown to mom ("riješene si ruke").
- **Series:** the package is transcribed once, then `pipeline/series.py` divides it: by her texts, by the number of clips, or by one question to the model whose answer is checked for completeness. Unclear means held, with what each clip says. Each part is then an ordinary job; there is no second path for series anywhere.
- **Before the render** the gate reads the decision: Croatian dictionary (hunspell), words mom corrected before, and one opinion of the model about words that make no sense. This costs one Hermes session, never his second chance and never an hour of rendering. An opinion never holds a video; a word that is not Croatian and not confirmed does.
- **Learning without a rule:** a caption word mom corrected, a word confirmed in a video she took home, and which camera records mirrored are data the next video uses at once. Rules in the skill still go through a pull request Jure merges (D22).
- **By code, not by Hermes:** cutting a sentence (`drop`, E34), the series label, the shift of the voice to her lips, the transcript of an assembled recipe (E9).
- **Updates:** what Jure merges is tagged for the server when it installs on a fresh Ubuntu, and a new version number of the app becomes a release when it installs and updates itself on Windows.
- Tried and left out: PyTorch models for exact word times and for sounds (about 1 GB on the server, BUILD_LOG 24 Dec). `task.md` lists loud places without a word instead.

## D27 Raw clips leave mom's laptop 30 days after she took the video ✅
Jure (24 Dec 2026), closing the open point of D20 and D25. A clip in `Videos\Nutricentar` is deleted when the server's receipt names it with the same hash, she pressed "Preuzmi video" on the newest version (of every part, for a series), 30 days have passed since then (`keep_raw_days` in `client.toml`, 0 keeps everything) and the file is unchanged. Her texts, the finished videos and any file the app did not write stay.

## D28 Nothing stops the others, nothing is kept without a reason, everything says how it ended ✅
From the audit of 24 and 25 Dec 2026, when the whole application was broken on purpose (one computer, one virtual Ubuntu). Jure asked for one simple system that cleans up after itself and only needs a machine.
- **One bad video is one bad video.** Whatever breaks inside a job ends in `failed` with a reason, and the worker goes on. A try is counted before it starts. A model or an internet that is away is not a failure: the job waits, up to 12 hours, and spends nothing.
- **Every notice arrives.** Telegram, else mail, else it waits in a file until one of them works. The clock towards deleting a stopped video starts only when Jure was really told.
- **One table says what is deleted and when** (`retention.py`). New in it: after she took the video, clips and layers go the same night; work files and `src.mp4` after 30 days; the full quality file 30 days after she took it, else 90; a stopped video without a version 30 days after it stopped; uploads that never ended after 14 days. On her laptop a clip whose video she never took goes after three months, because she may publish from the mail.
- **Every way a send can end has its own screen, and none of them says more than is true.** Before: a pulled cable ended on "Snimke su sigurno spremljene na laptopu", and a laptop without a token played the send back and said thank you.
- **The camera is emptied at the receipt** (D2 as written), no longer only when the server is free.
- **The same clips twice** make no second video, and she is told where the first one is. If the first one failed, the second try counts.
- **One script for the server** (`setup.sh`), one double click that starts it (`novi_server.cmd`), one short line for her laptop. The address is a name, so a new server takes over without touching her laptop.
- **Fewer pages:** README, POSTAVLJANJE and KAD_ZAPNE for Jure, AGENTS for agents, the rest of the building time in `docs/arhiva`.

## D29 What she says and does is the video ✅
Jure (26 Dec 2026), after watching the first recipe Hermes made alone: a word in the wrong place, a sentence that raced past, and a tasting that was recorded and not shown ("To se ne smije događati"). He asked for the plan first and then said yes to three rules.
- **On the screen stands exactly what she says.** Her words in her order; only the spelling may be better than her dialect. The program compares both before the render, and the video waits until they agree or Hermes has confirmed the words. A caption mom or Jure wrote is right as it is.
- **Her sentences are neither cut nor sped up.** Only work without words runs faster. A sentence that is not in the video is asked about once, because some belong out (a line she starts again, a word to dad), and then stands in Jure's mail.
- **The video ends when she has finished**: when she reaches for the camera, not a second after her last word. The tasting, a greeting or an invitation stay whole. What she did not say is not added.
