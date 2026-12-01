# Decisions

Status: ✅ decided, ❓ open (needs Jure), 🔁 revisit later.

| # | Decision | Status |
|---|---|---|
| D1 | Three kinds: one video, series, recipe | ✅ |
| D2 | Wipe camera only after server receipt | ✅ |
| D3 | Hermes edits, code guards | ✅ |
| D4 | Mail attachment only, 17 MB target | ✅ 🔁 |
| D5 | Shadow mode first, then auto | ✅ |
| D6 | Credentials line on the cover | ❓ (draft ready, mom confirms) |
| D7 | Custom resumable upload instead of Syncthing | ✅ |
| D8 | Server host | ❓ |
| D9 | Camera settings | ✅ |
| D10 | No prop tags in v1 | ✅ |
| D11 | Acceptance criteria in Gherkin (BDD) | ✅ |
| D13 | Mom's app: small branded window, text or files in every field | ✅ |
| D14 | Jure's own Gmail, Telegram bot and Nebius key while building | ✅ 🔁 |

## D1 Three kinds: one video, series, recipe ✅
Jure's decision (1 Dec 2026). When mom connects the camera the app asks **"Što šalješ?"**:
- **Jedan video**: one topic, one recording session (it may be cut, but it is one video). Optional script.
- **Serijal**: several parts on one topic, recorded in one session. She types the series name and the number of parts; a script per part is optional. Hermes assigns the clips to parts by the scripts, or by what is said in the transcript when there are none.
- **Recept**: one video from many shots. She types the recipe name; the recipe text is optional.

Rule for mom (on the card): one recording session, one camera connection. A series or a recipe is recorded completely, then the camera is plugged in, sent and wiped, before the next session. This keeps every package one kind and removes all guessing about what belongs together.

## D2 Wipe only after server receipt ✅
The camera is the last copy to go. Order: copy to mom's disk, verify, upload, server verifies hashes, receipt, wipe. If the upload fails, the camera keeps the clips and the next connection wipes whatever the server confirmed meanwhile.

## D3 Hermes edits, code guards ✅
Jure's choice (30 Nov 2026): Hermes edits the video and sends it to mom, the way Claude edits mom's videos today with the `mama-video` skill.
To keep surprises rare without anyone approving: the heavy, always identical work (join, transcribe, find smiling frames) is code; Hermes does the judgement (title, cuts, cover, looking at frames) and the render; Hermes can send only through `mamactl submit`, a code gate with independent checks. A failed gate gives Hermes one second chance, then holds the job for Jure. An earlier version of this decision had no agent in the loop; it was replaced because Hermes, guarded by the gate, gives the same safety and lets the edit improve through the skill.

## D4 Attachment only, 17 MB ✅ 🔁
Gmail limits a message to 25 MB including base64 overhead. 17 MB file is safe. For a 60 s video that is about 2.2 Mbit/s total, enough for phone viewing (platforms re encode anyway). Revisit if mom's videos get longer than about 90 s: then add a private link (Tailscale Funnel or Google Drive).

## D5 Shadow mode first ✅
The first 5 jobs mail the result to Jure only. When 5 in a row are good enough to send unchanged: `mamactl mode auto`.

## D6 Credentials on the cover ❓ (draft ready, mom confirms)
What Jure told (1 Dec 2026): Ružica Čerkez; fitoterapeutkinja, nutricionistica, prehrambena biotehnologinja; completed Chinese medicine and preclinical medicine; runs the holistic centre Biram zdravlje, Zavrtnica 17, Zagreb; posts as Nutricentar ZG (nutricentarzg), Biram zdravlje and Ružica Čerkez. These titles could not be checked online, so the exact wording comes from mom.

Draft lines for the cover (max 64 characters, one line under the green subtitle):
- A: `Ružica Čerkez · nutricionistica i fitoterapeutkinja`
- B: `Ružica Čerkez · nutricionistica`
- C: `Ružica Čerkez · Biram zdravlje`

Open: which line (or another), and whether the site card stays `nutricentarzg.com` for every video. Until mom confirms, `credentials` stays empty and nothing is drawn.

## D7 Custom resumable upload ✅
Syncthing was considered. With the "wait until the server confirmed" flow, the client needs an explicit receipt per file, which a direct API gives for free. Fewer apps on mom's laptop, about 200 lines of code, fully under our control.

## D8 Server host ❓
Decide by Block 6.2. Building does not wait for it: everything is built and tested on Jure's Windows laptop directly, the Linux parts are proven in GitHub Actions on a fresh Ubuntu 24.04, and `bootstrap.sh` turns any fresh Ubuntu 24.04 into the server.

| | Old laptop at mom's (Zagreb) | ProBook (Berlin) |
|---|---|---|
| Uploads | same home network: minutes, no dependence on her internet upload speed | over the internet from Croatia: slower |
| Hardware state | unused, may be old and slow; battery must be limited or removed | disk or SATA cable error to fix first |
| Speed | probably 30 to 60 min per video | faster |
| When you move to Croatia | already there | moves with you |
| Maintenance | over Tailscale; if it is off, mom can switch it on | over Tailscale, at your place |
| Also runs | only this | Hermes, Honcho, Kronike pljačke |

Leaning: the old laptop at mom's, because nothing has to cross the internet and the ProBook is not needed. Later option for either: a small cloud server; moving is `bootstrap.sh`, copy `/data`, move the Tailscale name.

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

   Published numbers are read speech from other people. **Measured on 4 of mom's own recordings on 2026-12-01 ([ASR_BENCHMARK.md](ASR_BENCHMARK.md)): the ParlaSpeech HR model 4.6 % WER, large-v3 6.9 %, the other three 11 to 15 %.** Default: the ParlaSpeech HR model, large-v3 as fallback. Block 1.3 confirms it with references Jure checks by ear and checks that its word timings keep the captions in sync. Cloud services were left out: they cost money or send her voice to a third party.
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
- Later (not v1): publishing and a schedule, see IMPLEMENTATION_PLAN "Later".

## D14 Jure's own Gmail, Telegram bot and Nebius key while building ✅ 🔁
Jure's decision (1 Dec 2026).
- **Mail:** the pipeline sends from Jure's own Gmail with an app password named `mama-pipeline`, instead of a new address only for this. Faster to start; in shadow mode every mail goes to Jure anyway.
- **Risk, accepted for now:** an app password gives the app access to the whole Google account, not only sending ([FACTS M3](FACTS.md#mail-tailscale-monitoring)). So the `.env` that holds it stays on Jure's laptop and later the server host (never in git, never in a chat), and Hermes' profile `mama` cannot read it on the server host (ARCHITECTURE section 6). If the laptop or the `.env` is ever lost, remove the app password in the Google account; changing the Google password also revokes it.
- **Telegram and Nebius:** Jure's existing bot and his existing Token Factory key.
- 🔁 **Revisit before auto mode (Block 7.1):** mails to mom then come from Jure's address. Decide then whether that stays or a dedicated sender takes over (only `SMTP_USER` and `SMTP_APP_PASSWORD` change).
