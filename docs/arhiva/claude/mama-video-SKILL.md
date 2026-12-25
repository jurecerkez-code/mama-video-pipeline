<!-- Copy of Claude's mama-video skill (Jure's claude.ai skill) as saved on 12 Dec 2026 (lip sync E15, music E16). Source of the approved style; the pipeline editor server/editor/mama_video.py descends from the script at its end. The skill also bundles the music file assets/leva-eternity.mp3, which is not in this public repo (Pixabay license). Read only: change the skill in claude.ai, then copy it here again. -->

---
name: "mama-video"
description: "Edit mom's (nutricentarzg) selfie nutrition clips into one finished 9:16 video with captions, banner, her name tag, booking card and music, whose first frame is the cover."
---

# Mama video (nutricentarzg)

Jure sends one or more selfie clips of his mother talking about nutrition (Croatian), often with her instructions as a WhatsApp screenshot (title, wishes). Output: ONE finished 9:16 video whose FIRST FRAME IS THE COVER. Mom only uploads the video. She never picks a cover, a frame or a thumbnail in the app, and Jure does not want to repeat this. Everything below is the style both of them already approved; do not redesign it unless asked.

Reply in Jure's language (Croatian or English), short, no em/en dashes, no filler. SendUserMessage for mid task notes, AskUserQuestion for questions.

## Analyze everything first, then wait (Jure's rule)
Before editing anything, go through ALL material: every clip (transcribe, contact sheets) and every script photo or screenshot. Then send Jure one short report per video: what each clip contains, script lines that are missing or different, transcription words that will be corrected, proposed titles, and any problem (no matching shot for a requested overlay, file name limits). Ask the open points in ONE AskUserQuestion and do not start configs or renders until he says to go ("kreni").

## Approved style (fixed)
- Cut camera on/off at start and end; cut pauses down to about 0.23 s, BUT keep natural pauses she wants (before a list, after a key statement, before a punchline like "Pun sam.") via `keep_pauses`.
- Captions: Inter Black, white UPPERCASE, 1 to 3 words, the spoken word turns green, small pop per chunk, lower middle. Standard Croatian spelling even when she says dialect (tanjur not tanjir, krumpir not krompir); mention it to Jure.
- Top banner: green box with title (line 1) and subtitle (line 2), from the end of the intro to the end. Mom usually gives the title in her message; drop parentheses.
- Name tag on EVERY video (mom's wish, Dec 2026): "Ružica Čerkez" in a green box, under it "mag. ing. prehrambene tehnologije" and "nutricionistica, fitoterapeutkinja" in a dark box, lower left below the captions, for 5 s from the moment the intro leaves (about 3 to 4 s after she starts talking; she asked for 3 s, starting at the intro end keeps the cover clean). The script draws it by default (`name_tag`). Jure chose these female forms: do not switch to "nutricionist, fitoterapeut" or the initials "R.Č.".
- Booking card on EVERY video, instead of the old plain site card: dark box at the BOTTOM below the captions with "Konzultacije o prehrani", a green NARUČI SE button and nutricentarzg.com, from the closing sentence (`card_from_word`, usually "Zapamtite" or "Sljedeći") to the end, never over her face or mouth. The script draws it by default (`card_style` "book"). When the food sits in that bottom band at the end (bowl or plate held low, spreading on a plate) and her face is not in the frame, set `card_top` 450 (under the banner, over her shirt); in a wide talking shot keep the default and start the card at a later word (while she eats). The button in the video cannot be clicked: the real link goes in the post or on the profile (link in bio, Facebook page button); say this once if mom or Jure ask for a "gumb ispod videa".
- Zoom: punch in/out only at real pauses, at most every 1.8 s, plus slow eased drift inside shots. Never flicker, never inside a word, never at the very end.
- End: about 1 s after her last word, 0.3 s fade, BEFORE she reaches to stop the camera (check sheet_end.png). Never cut mid word.
- NEVER show her stopping or starting the camera inside the video (reaching for the phone, silent seconds at a clip join). Mom notices it at once. Handling noise is quiet but above the analyze threshold, so it looks like speech: `clean_regions` (on by default) drops short wordless regions and trims tails that run past the last word; `plan` prints each change as "camera noise:". Still check every clip join yourself (see Verify).
- Voice cleaned and loud (-14 LUFS; she records quietly). Music: ALWAYS the bundled track `assets/leva-eternity.mp3` ("Leva, Eternity" by lemonmusicstudio, Pixabay; Jure chose it in Dec 2026 and does not want to send music every time). Setup copies it to `~/mama/music/leva-eternity.mp3` and the script uses it by default. Level `music_lufs` -24.5 (about 10 dB under her voice), ducked while she talks: clearly heard, never overpowering (-30.5 was too quiet, "glazba se slabo čuje"). Use another track only when Jure sends one (`music_file`). Never the built in synth: Jure rejected synthesized music as muffled, dreamy, goofy and too AI.

## The first frame is the cover (Jure's rule)
Instagram, TikTok and Facebook use the first frame as the default cover, so the video itself must open looking like a catchy cover:
- Start on a frame where she SMILES at the camera (mouth and eyes). She often smiles holding the props for 0.3 to 0.8 s before her first word: start there (`assemble` segment start or config `start`) and add a `keep_pauses` entry so that silence is not cut. Choose by looking at face crops at 3 or 4 timestamps: eyes open toward the camera beat a wider mouth (Dec 2026: 3.3 s looked down, 2.8 s was the warm smile).
- The hook `y` changes per video because her framing changes: on work/first_frame.png the hook must start below her chin (Dec 2026: 1190 in one video, 1030 in the next).
- `until_word`: the end of her first sentence, but when that sentence runs longer than about 6 s, use its first comma so the intro lasts about 4 s.
- `intro` overlay on that opening: soft dark band, big hook (white Inter Black, black stroke, max 2 lines), green subtitle pill, and tags on what she shows (props, grams, kcal, e.g. "37 g ČIPSA" orange, "230 g KRUMPIRA" green, note "200 kcal"). It fades out when her first sentence ends (`until_word`); the banner and captions start then.
- The hook describes what the video shows (the comparison, the numbers, the props) and makes people curious. Potentially viral, not shock. Banner title and subtitle = intro hook and subtitle, always the same text.
- Titles in natural spoken Croatian word order, read them aloud: "NISU SVE KALORIJE ISTE", not "SVE KALORIJE NISU ISTE". Check grammar of every title and subtitle ("Istih 200 kalorija", not "Isti 200 kalorija").
- NEVER prepend a separate cover image or slide before the video (looks cheap) and never tell mom to set a cover in the app. No separate cover files unless Jure asks.
- Nothing over her face or mouth; key text inside the centre 4:5 area (y 285 to 1635).

## Workflow
1. Setup: `mkdir -p ~/mama/<slug> && cd ~/mama/<slug>`, copy the upload to `src.mp4`. If `~/mama/mama_video.py` is missing, write the script at the bottom of this file to it verbatim. If `~/mama/music/leva-eternity.mp3` is missing, copy `assets/leva-eternity.mp3` from this skill's folder there. `pip install --break-system-packages -q faster-whisper` if missing.
   Several clips: usually retakes of one recording. Join them in recording order (filename time) with `python3 ~/mama/mama_video.py join src.mp4 clip1.mp4 clip2.mp4 ...` and analyze once. NEVER join with a plain ffmpeg concat: each phone clip's audio is about 0.02 s shorter than its video (and starts 5 to 30 ms late), so plain concat lets the audio run ahead clip by clip (after 14 clips the last one was 0.18 s off and mom saw it at once). `join` trims each clip's video to whole frames and pads or trims its audio to exactly that length. Files named "x (1).mp4", "x (2).mp4" with the same size are duplicates: use one. Prefer the take where she looks into the camera; drop off-camera talk, pets, rehearsal. Make a 1 fps contact sheet of the whole thing to spot those parts.
   Mirror check (Dec 2026): crop the shirt logo in every clip. If "NutricentarZg" reads backwards the camera recorded mirrored (all clips of 9 Dec, talking and overhead): join with `--hflip` (`python3 ~/mama/mama_video.py join --hflip src.mp4 clip1.mp4 ...`). Audio and timing do not change, so a transcript stays valid. Tell Jure.
   Files over 400 MB cannot be staged: split them on Jure's computer with device_bash and stream copy (`ffmpeg -i in.mp4 -map 0 -c copy -f segment -segment_time 120 -reset_timestamps 1 _privremeno/name_%d.mp4` inside the connected folder), stage the parts in batches under 500 MB per call, treat them as consecutive clips in `join`, and at the end ask for delete permission and remove `_privremeno`.
2. Analyze (whisper large-v3 on CPU, 3 to 6 min; Bash timeout is 10 min, so background + poll):
   `(setsid nohup python3 ~/mama/mama_video.py analyze src.mp4 > analyze.log 2>&1 &)` then poll `grep -q 'contact sheets' analyze.log` in a loop under 9 min.
   Sources over about 4 min: whisper large-v3 on the whole file is OOM killed (8 GB), and so is one process going window by window. Transcribe in windows of at most 60 to 70 s cut in the middle of silences, ONE PROCESS PER WINDOW, loudnorm once to `work/norm.f32` and each window reads its slice; keep finished windows (`work/win_i.json`) so a rerun skips them; a window over continuous frying noise can still die: redo it as 20 s windows. The scripts are in Jure's repo `jurecerkez-code/mama-video-pipeline` under `tools/claude_helpers/` (`analyze_chunked.py`, `whisper_win.py`, `prompt_test.py`, `assemble_speed.py`; attach the repo with read access and copy them to `~/mama/`).
3. Read analyze.log: transcript (`(?0.xx)` = uncertain), speech start/end, pauses. View work/sheet_start.png and work/sheet_end.png for camera handling. A lone short region before speech is a click. Check that the transcript starts where speech starts and has no long hole: whisper can silently skip a whole stretch (Dec 2026: the first 30 s of a 1:50 clip were missing, no error). Re-transcribe the missing span in windows of 8 to 15 s without loudnorm and merge those words into work/tr.json in place of the bad segments.
4. Uncertain words: re-transcribe a window of 8 s or more around the word WITHOUT loudnorm (short or loudnormed windows hallucinate "Hvala što pratite kanal"). Look at the unprompted result first, then compare candidate phrasings as `initial_prompt` by `avg_logprob` (higher wins). Croatian: write "inzulin" (not insulin); she addresses the viewer with "ti" or "vi" as she says it. Whisper also hallucinates "Hvala što pratite kanal" after her last word in the full transcript: drop it with a fix whose `to` is `[]`. Known misses: "crjeva" = crijeva, "crvjena" = crijevna, "uvinu" = uginu, "Šla u fi" = Šlaufi, "obseg" = opseg, "gladoanja" = gladovanja, "ostavlja gladni" = ostavlja gladnim.
5. If parts are reordered or takes are picked: `python3 ~/mama/mama_video.py assemble <base_dir> <out_dir> '[[s,e],...]'` (source seconds, play order, cut only in silences; find exact cut points in the energy envelope). It shifts transcript and regions, no re-transcription. Then config `src: src.mov`, `start: 0`, `end: <printed length>`.
6. Send Jure a short plan (SendUserMessage), then ONE AskUserQuestion call with only open points (hook/title if not given: propose ones that describe what is shown; card start sentence; pause to keep; end point if unclear). Recommended option first.
7. Write `config.json` with `intro`, run `plan`. Every region line must read as a sensible phrase. VIEW work/first_frame.png (this is the cover: she smiles, hook readable, tags sit on the props) and work/preview.png (booking card at bottom, captions clear of it and of her face) and work/name_tag_preview.png (name tag lower left, below the captions). Adjust tag x/y and re-run plan until right. Print `Edit(cfg).iv`: if the opening interval is split by a short cut (a word snapped to a click just before her first word), add a `keep_pauses` entry over that gap.
8. Render in background (about 10 min): `(setsid nohup python3 ~/mama/mama_video.py render config.json > render.log 2>&1 &)`, poll for `DONE`. Do not run whisper and a render at the same time (2 CPUs; ffmpeg gets OOM killed).
9. Verify: frame 0 (= cover), a frame just after the intro (banner + captions), card time, last second; AND every clip join and every gap longer than 0.6 s in the output: make a 5 fps contact sheet of 2 s around each one and look for her arm reaching to the phone, a frozen silent face, or a jump in framing. Any of these means cut more (trim the region in config with an extra fix or a shorter `end`, or use `assemble`) and re-render; loudness `ffmpeg -i out.mp4 -af ebur128 -f null -` near -14 LUFS. Also a frame 1 s after the intro (name tag) and one after `card_from_word` (booking card). Lip sync: correlate the log energy envelope (10 ms frames) of the output audio with the source audio at the start time, only inside the first uncut interval (`Edit(cfg).iv[0]`; a cut inside the window shows up as a fake lag equal to the cut); the lag must be within about 35 ms (one frame). Fix and re-render if off. Simpler: after every render run `python3 ~/mama/mama_video.py sync config.json`; the median must be within 15 ms, otherwise set the `voice_advance` it prints and re-run render with `mix_only`. Dec 2026: Jure saw the voice "run away from the lips": the old render dropped about one video frame per cut (0.56 s drift after 37 cuts) and the voice chain landed 50 ms late. Cuts now snap to the frame grid and `voice_advance` 0.05 corrects the chain; `sync` catches a new phone or setting. A single check at the start misses drift: always check the whole video.
10. Deliver the video with SendUserFile (under 30 MB). Final message: what was done, words to double check. Mom just uploads it.

## Series (several parts at once) and missing lines
- Jure may send one folder per part, each with 4 or so short clips plus a photo of mom's printed script. The clips are usually consecutive paragraphs, not retakes: join them in filename order. Phone clips are 1920x1080 with rotation 90; the concat re-encode makes them 1080x1920.
- Read the script photo (exif rotate) and compare it line by line with the transcript. If she did not record part of the script, tell Jure plainly with a numbered list of what each clip contains and which sentences are missing, then offer: she records the rest, an end card with the missing text, or end where she stopped. Do not just ask "what do we do with the missing end"; he may not understand it.
- Her paper often lists cover text options ("Tekst NA NASLOVNICI", circled one = her pick) and post captions. Use the circled option as hook and banner title.
- Series label: config `series` ("PROBAVA 1/4") draws a small black box above the banner, and an intro tag `{"text": "PROBAVA 1/4", "x": 540, "y": <hook y - 110>, "color": "black", "size": 40}` puts it above the hook on the cover.
- Banner title wraps (and overlaps the subtitle) when wider than about 900 px at 58 px Inter ExtraBold: measure with PIL and set `title_size` (53 to 55) for long titles.
- End card for missing lines: build `src_ext.mp4` with `trim=0:<just after last word>,tpad=stop_mode=clone:stop_duration=<card s>` and `apad`, set `end` into the frozen part, render, then overlay full screen card PNG layers (forest green gradient, Inter, fully opaque alpha 255; 238 lets the banner bleed through) with staggered alpha fades. Render without the overlay first, then a separate ffmpeg pass.
- Several renders: run them one after another in one background script (about 13 min each), never in parallel.
- Clip joins are where camera handling hides (end of one clip, start of the next): verify each join in every part before delivering, not only the first video.

## Recipe videos (cooking in steps)
- Format: mostly overhead b-roll of the steps, mom talks into the camera only at the start and the end. The talking intro is often recorded LAST: put it first anyway (it carries the smiling cover frame), then the steps in recording order, then her closing words. Mom may send the order as clip numbers; follow it, but keep a clip she skipped in the list if it holds a line she corrected.
- Compare her recipe document step by step with the footage before reporting. If a step has no footage (e.g. the stick mixer), say plainly "ta snimka nije u folderu" with the clip times on both sides, and ask Jure for it; she has usually recorded it. Never write that a part was cut when it was never there.
- Slow wordless parts (mixing, taking bread out of the mould, slicing): speed up 3x (video setpts/3, audio atempo=2,atempo=1.5 at volume 0.2 to 0.6) and give the sped part ONE region so the silence cutter keeps it whole. Mom asks for this.
- Amounts, temperatures and storage she does not say: config `notes` (orange boxes under the banner) at the moment that step is on screen. When she says the numbers herself, drop the note.
- Keep the natural pauses while she pours or adds ingredients (`keep_pauses`), and the close-up bread shots after her closing line.
- A word whisper keeps hearing that makes no sense for what is on screen ("lišće" while pouring seeds back) is wrong: ask mom for the exact words instead of guessing.
- One long overhead take where she names the steps (Dec 2026): build the cut segment by segment with `tools/claude_helpers/assemble_speed.py <base> <out> '[[s, e, speed, whole], ...]'`: talking intro speed 1 (normal silence cutter); overhead parts where she speaks speed 1 and whole (her pauses while pouring stay); wordless parts 3x to 5x, long repeated frying or cutting dropped; closing tasting speed 1 and whole. Whole segments keep their energy regions and write every gap to `keep_pauses.json` for the config: ONE region per segment makes `snap()` stretch the words over the whole segment (captions up to 10 s late). Use `"clean_regions": false`. Note times are in the assembled timeline (map them).
- Move a segment edge 0.3 to 0.5 s when her last word ends just past it: `assemble` keeps a word only when its midpoint is inside ("pečenje.", "sitno." were lost).
- Notes only over overhead shots: the Note line (y 470) crosses her face in the wide talking shots.
- The recipe document often comes after the clips (Jure asks mom): render the talking videos first, the recipe when the numbers are there. Notes come from her document; what she says herself needs no note.
- Put the food shot before her closing sentence when the closing sentence can play over a shot with table at the bottom (pašteta: bowl, then spreading on crackers, then back to the bowl for "Namažite..."), so the booking card never hides the food.
- A recipe where she explains every step lands at 2:30 to 2:50; that is fine. Shorten b-roll, never her words.

## Delivery to Jure's computer
- File names: Windows forbids "/", so "1/4" becomes "1 od 4" (e.g. "2) 1 od 4 drugi mozak.mp4").
- device_commit_files with stagedPath fails (HTTP 400) for files around 28 MB and up: SendUserFile them first and commit with the fileUuid. Keep files under 29 MB (re-encode the card pass with higher crf if needed).
- Batches: besides each video's own folder, Jure wants all finished videos of a batch together in a `gotovo` folder inside the batch folder (commit the same fileUuid twice).
- When Jure asks for the steps, keep a log while working (`~/mama/WORKLOG_<date>.md`: every step, what and why, mistakes). His pipeline repo `jurecerkez-code/mama-video-pipeline` (Hermes agent) carries the same editor (`server/editor/mama_video.py`) and Hermes' skill (`skills/mama-video-auto/`); new style rules go there as numbered editor changes (E13 name tag and booking card, E14 hflip) under its AGENTS.md rules, on a branch with a PR, with the log in `docs/worklogs/`.

## Versions and choices
- One version by default (mom finds variants identical). If Jure asks for several, make them differ in substance (length, opening hook, order), not cosmetics. When he drops one ("nemoj punu verziju"), just do not deliver it.
- When Jure wants mom or family to choose between options (hooks, cover looks), put ALL options in ONE numbered image he can forward on WhatsApp: grid with big number badges and the header "Koja naslovnica ti se najviše sviđa?" / "Odgovori samo brojem od 1 do N". The chosen option then becomes the video's intro and banner.

## config.json
```json
{
 "src": "src.mov",
 "start": 0.0, "end": 53.10,
 "title": "NISU SVE KALORIJE ISTE",
 "subtitle": "200 kcal čipsa vs 200 kcal krumpira",
 "intro": {
  "title": "NISU SVE KALORIJE ISTE",
  "sub": "200 kcal čipsa vs 200 kcal krumpira",
  "y": 870,
  "until_word": "iste?",
  "tags": [
   {"text": "37 g ČIPSA", "x": 893, "y": 1330, "color": "orange", "note": "200 kcal"},
   {"text": "230 g KRUMPIRA", "x": 395, "y": 1450, "color": "green", "note": "200 kcal"}
  ]
 },
 "fixes": [
  {"from": ["tanjir,"], "to": ["tanjur,"]},
  {"from": ["ulju"], "to": ["ulju."]},
  {"from": ["samo"], "to": ["salo"], "after": 65}
 ],
 "keep_pauses": [[0.34, 0.76], [3.09, 3.60]],
 "card_from_word": "Sljedeći",
 "zoom": "punch",
 "out": "nisu_sve_kalorije_iste.mp4"
}
```
- `start`/`end`: source seconds; start on her smile (0.3 to 0.8 s before the first word), end about 1.2 s after the last word and before she moves to the phone.
- `intro`: `y` = top of the hook in output pixels (put it over her shirt, below the chin); `until_word` = exact token (with punctuation) that ends her first sentence; `tags` x/y in output pixels 1080x1920 = source pixel times the cover scale max(1080/w, 1920/h) (478x850 gives 2.26). Optional `size` (hook font, default 116) and `dur` (seconds, if no until_word).
- `fixes`: exact whisper tokens (with punctuation) to replace; `after` limits to tokens after that second. Add missing sentence punctuation too ("ulju" to "ulju."), captions split on it.
- `keep_pauses`: [end of previous speech, start of next] in seconds of `src` (from the analyze pauses list or the regions).
- Name tag and booking card are on by default. `name_tag`: list of lines (first = name), `false` to leave it out; `book_card`: [line, button, site]; `card_style: "text"` brings back the old plain green site card (text from `card`); `overlays`: extra PNG layers `[{"png", "t0": seconds | "intro" | "card", "dur"}]`.
- Optional: `series` (small label above the banner), `title_size` (banner title font, default 58), `card`, `zoom: "calm"`, `music_lufs` (default -24.5), `music_file` (only when Jure sends another track; default is ~/mama/music/leva-eternity.mp3), `voice_advance` (seconds, default 0.05, see `sync`), `mix_only` (true: re-run only the final mix after a music or level change, about 4 min instead of 15), `pre`/`post` (0.08/0.15), `notes` (recipe boxes: `[{"t": <src s>, "dur": <output s>, "text": "250 g ZELENE HELJDE"}]`, `\\N` for a second line). `thumb_times`/`thumbs`/`candidates` only if Jure explicitly asks for separate cover images (candidates also helps to find a smiling start frame).

## Pitfalls
- Never `pkill -f <pattern>` where the pattern is in your own command: it kills the Bash tool. Kill by PID from `pgrep`.
- faster-whisper must get a numpy array, not a path (PyAV incompatibility); the script does this.
- Preinstalled OpenCV 5 lacks what we need; the script installs opencv 4.10 into ~/.cache/cv4 and fetches the YuNet face model into ~/.cache/yunet.
- Haar smile detection fires on talking mouths; never trust it. Smiles are chosen by looking at frames.
- Do not embed the cover as an MP4 attached picture: phones ignore it and it bloats the file.
- Mom's feedback arrives as WhatsApp screenshots: every line is a required change. When she corrects the same spot twice ("ne lišće već sjemenke", then "rekla sam: vratimo u istu posudu"), the caption follows her actual words.
- Captions and notes keep her exact words and person, also when the script or grammar differs ("ide u pećnicu", never "idemo u pećnicu"; "puno kolagen" stays as she said it): list such spots for Jure to check with mom.
- Mom may send one folder per video ("1", "2") with one long clip and a docx script; read the docx (zipfile, word/document.xml). Layout wishes in the docx (name tag text, timing) are instructions too. Render several videos one after another, never in parallel.
- Long sources: many trims of ONE input in a filter graph buffer every frame in RAM and get OOM killed (silently, no error). The script's `assemble` uses one seeked input per segment and `render` cuts video with a single select filter.
- whisper with a long `initial_prompt` on 2 CPUs can be OOM killed; keep candidate prompts short and few.
- Invented phrases in near silence and over kitchen noise, never real: "Hvala što pratite kanal", "Pogledajte naš kanal", "Uvijek će se uvijek učiniti", "ću ću ću". Drop them.
- Whisper can skip a whole stretch without an error (first 30 s of a 1:50 clip missing): check that every speech region has words; a region without words is a hole to transcribe again.
- Uncertain words: re-transcribe from raw audio (no loudnorm) and compare candidate sentences by `avg_logprob` (`prompt_test.py`). If the winner is nonsense for the topic ("na krvni život"), write the word that fits ("na krvne žile") and tell Jure. "na druće ulje" = "Na vruće ulje".
- Her words beat the script and grammar: "puno kolagen", "Idemo na pečenje" (she said it; in the pizza video she said "ide u pećnicu" and corrected "idemo"), "jedna žličica soli". List such spots for Jure.
- keep_pauses pairs must be exactly [END of the previous region, START of the next]; one wide pair over several small regions (a swallow sound in the pause) is ignored. Check `Edit(cfg).iv`.
- A false start ("Smanjenje..." then 5 s silence and the sentence again) is a 1 to 1.5 s wordless region that `clean_regions` keeps (it drops only < 1 s): cut it out with `assemble`.
- The cloud environment can restart in the middle of a render (Dec 2026) and every background job dies. A work/zoomed.mkv from a killed run is incomplete: delete it and render again without `mix_only`.
- If Jure interrupts a tool call, background renders started with setsid can die too. Check with ps; when work/zoomed.mkv, voice.wav, music.wav and subs.ass exist, redo only the final mix.

## Script: write verbatim to ~/mama/mama_video.py
```python
#!/usr/bin/env python3
"""nutricentarzg video editor: silence cuts, karaoke captions, title banner, address card, music, smooth zoom.
Usage:  python3 mama_video.py analyze <video>      -> transcript, pauses, start/end hints, contact sheets
        python3 mama_video.py plan    <config.json> -> words per speech region, cuts, duration, preview.png
        python3 mama_video.py candidates <config.json> -> work/candidates.png face grid; pick smiling frames
        python3 mama_video.py thumbs  <config.json> -> work/thumb_1..3.png covers from cfg thumb_times
        python3 mama_video.py render  <config.json> -> out.mp4 (about 10 min; run in background)
        python3 mama_video.py assemble <base_dir> <out_dir> '[[s,e],...]' -> reorder / pick takes without re-transcribing
        python3 mama_video.py join <out.mp4> <clip1> <clip2> ... -> several phone clips into one source, audio locked to video per clip
"""
import json, re, subprocess, sys, os
import numpy as np

W, H, FPS = 1080, 1920, 30
GREEN = "&H0057D97E&"              # current word highlight
BOX = "&H00418E3E&"                # banner / card green
# standard on every video (mom's wish, Dec 2026): name tag after the intro, booking card at the end
NAME_TAG = ["Ružica Čerkez", "mag. ing. prehrambene tehnologije", "nutricionistica, fitoterapeutkinja"]
BOOK_CARD = ["Konzultacije o prehrani", "NARUČI SE", "nutricentarzg.com"]
MUSIC = os.path.expanduser("~/mama/music/leva-eternity.mp3")   # default music (Leva, Eternity), copied from the skill's assets


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    return r.stderr


def pcm(src, ss=None, t=None, af=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + ["-i", src]
    cmd += (["-af", af] if af else []) + ["-ar", "16000", "-ac", "1", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)


def envelope(src):
    a = pcm(src); hop = 160; n = len(a) // hop
    return 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))


def regions(db, th):
    sp = db > th; segs, i, n = [], 0, len(db)
    while i < n:
        if sp[i]:
            j = i
            while j < n and sp[j]: j += 1
            segs.append([i * 0.01, j * 0.01]); i = j
        else: i += 1
    m = []
    for s in segs:
        if m and s[0] - m[-1][1] < 0.2: m[-1][1] = s[1]
        else: m.append(s)
    return [s for s in m if s[1] - s[0] > 0.1]


# ---------------------------------------------------------------- analyze
def analyze(src):
    from faster_whisper import WhisperModel   # pip install --break-system-packages faster-whisper
    os.makedirs("work", exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    db = envelope(src); p10 = float(np.percentile(db, 10)); th = round(p10 + 11)
    reg = regions(db, th)
    json.dump({"threshold": th, "noise_floor": p10, "regions": reg, "duration": dur}, open("work/regions.json", "w"))
    m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=2)
    # feed a numpy array: passing a path breaks on this PyAV version
    segs, _ = m.transcribe(pcm(src, af="loudnorm"), language="hr", word_timestamps=True, beam_size=5,
                           condition_on_previous_text=False,
                           initial_prompt="Inzulinska rezistencija, prehrana, salo, šećer, nutricentarzg.com")
    out = []
    for s in segs:
        out.append({"text": s.text, "words": [{"w": w.word.strip(), "s": w.start, "e": w.end, "p": w.probability} for w in s.words]})
        print(f"[{s.start:6.2f}-{s.end:6.2f}]" + " ".join(f"{w.word.strip()}" + (f"(?{w.probability:.2f})" if w.probability < 0.8 else "") for w in s.words))
    json.dump(out, open("work/tr.json", "w"), ensure_ascii=False, indent=1)
    gaps = [(round(reg[k][1], 2), round(reg[k + 1][0], 2)) for k in range(len(reg) - 1) if reg[k + 1][0] - reg[k][1] > 0.3]
    print(f"\nduration {dur:.2f}s  noise floor {p10:.1f} dB  threshold {th} dB")
    print(f"speech from {reg[0][0]:.2f} to {reg[-1][1]:.2f}  (check clicks: a lone short region before speech is not a word)")
    print("pauses > 0.3 s:", gaps)
    for name, ss, t in [("start", 0, 4), ("end", max(0, dur - 5), 5)]:
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(t), "-i", src, "-vf",
             "fps=5,scale=120:-1,drawtext=text='%{pts\\:hms}':x=3:y=3:fontsize=13:fontcolor=yellow:box=1:boxcolor=black,tile=10x2",
             "-frames:v", "1", f"work/sheet_{name}.png"])
    print("contact sheets: work/sheet_start.png work/sheet_end.png (pts relative to sheet start)")


# ---------------------------------------------------------------- timeline
class Edit:
    def __init__(self, cfg):
        self.c = cfg
        r = json.load(open("work/regions.json"))
        S, E = cfg["start"], cfg["end"]
        self.REG = [x for x in r["regions"] if x[1] > S and x[0] < E]
        self.words = self.fixed_words()
        if cfg.get("clean_regions", True): self.clean_regions()
        self.timed = self.snap()
        pre, post = cfg.get("pre", 0.08), cfg.get("post", 0.15)
        iv = []
        for s, e in self.REG:
            s2, e2 = max(S, s - pre), min(E, e + post)
            keep = iv and any(iv[-1][1] <= a + post + 0.01 and s2 >= b - pre - 0.01 for a, b in cfg.get("keep_pauses", []))
            if iv and (s2 - iv[-1][1] < 0.12 or keep): iv[-1][1] = e2
            else: iv.append([s2, e2])
        iv[0][0] = S; iv[-1][1] = E
        # snap every cut to the frame grid so video and audio are cut at exactly the same instants (no drift)
        iv = [[round(s * FPS) / FPS, round(e * FPS) / FPS] for s, e in iv]
        self.iv = iv
        self.DUR = sum(e - s for s, e in iv)
        self.TW = [(w, self.remap(s), self.remap(e)) for w, s, e in self.timed]
        zs, z, last = [], False, 0.0       # punch-in toggles only at real pauses, at most every 1.8 s
        for i, (s, e) in enumerate(iv):
            if i > 0 and s - iv[i - 1][1] >= 0.30 and self.remap(s) - last >= 1.8: z = not z; last = self.remap(s)
            zs.append(z)
        self.zs = zs

    def fixed_words(self):
        raw = [[w["w"].strip(), w["s"], w["e"]] for s in json.load(open("work/tr.json")) for w in s["words"]]
        for fx in self.c.get("fixes", []):
            src, dst, after = fx["from"], fx["to"], fx.get("after", -1)
            i = 0
            while i <= len(raw) - len(src):
                if [x[0] for x in raw[i:i + len(src)]] == src and raw[i][1] >= after:
                    s, e = raw[i][1], raw[i + len(src) - 1][2]
                    L = np.array([len(t) + 1.0 for t in dst]); cum = np.concatenate([[0], np.cumsum(L)]) / L.sum()
                    raw[i:i + len(src)] = [[t, s + cum[k] * (e - s), s + cum[k + 1] * (e - s)] for k, t in enumerate(dst)]
                    i += len(dst)
                else: i += 1
        return raw

    def clean_regions(self):
        """Camera handling (reaching for the phone, stopping or starting a clip) is quiet noise that the analyze
        threshold counts as speech. Drop short regions that get no word, and trim a region's tail that runs more than
        0.5 s past its last word when that tail is 22 dB below her speech level."""
        db = envelope(self.c["src"]); m = np.zeros(len(db), bool)
        for a, b in self.REG: m[int(a * 100):int(b * 100)] = True
        L = float(np.percentile(db[m], 95)); self.snap(); out = []; self.reg_log = []
        for r, (rs, re_) in enumerate(self.REG):
            idx = self.groups.get(r)
            if not idx:
                if re_ - rs < 1.0: self.reg_log.append(f"dropped wordless {rs:.2f}-{re_:.2f}"); continue
                out.append([rs, re_]); continue
            we = max(self.words[k][2] for k in idx)
            if re_ > we + 0.5:
                seg = db[int(we * 100):int(re_ * 100)]; loud = np.where(seg > L - 22)[0]
                end = min(re_, max(we + 0.1, we + (loud[-1] + 1) * 0.01 + 0.05 if len(loud) else we + 0.1))
                if end < re_ - 0.2: self.reg_log.append(f"trimmed tail {rs:.2f}-{re_:.2f} to {end:.2f}"); re_ = end
            out.append([rs, re_])
        self.REG = out

    def snap(self):
        """Whisper word starts run early; assign each word to an energy region and keep relative timing inside it."""
        R, W_ = self.REG, self.words; groups = {}
        for k, (w, s, e) in enumerate(W_):
            mid = (s + e) / 2 + 0.15
            best = min(range(len(R)), key=lambda r: 0 if R[r][0] <= mid <= R[r][1] else min(abs(mid - R[r][0]), abs(mid - R[r][1])))
            groups.setdefault(best, []).append(k)
        self.groups = groups; out = [None] * len(W_)
        for r, idx in groups.items():
            rs, re_ = R[r]; ws, we = W_[idx[0]][1], W_[idx[-1]][2]
            for k in idx:
                f0 = (W_[k][1] - ws) / max(1e-3, we - ws); f1 = (W_[k][2] - ws) / max(1e-3, we - ws)
                out[k] = (W_[k][0], rs + f0 * (re_ - rs), rs + f1 * (re_ - rs))
        return out

    def remap(self, t):
        acc = 0.0
        for s, e in self.iv:
            if t < s: return acc
            if t <= e: return acc + t - s
            acc += e - s
        return acc

    # ---------------- subtitles
    def subs(self):
        def ts(t):
            cs = int(round(max(0, t) * 100)); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

        def clean(w): return re.sub(r"[.,:;?!]+$", "", w.replace("„", "").replace("“", "")).upper()

        TW, DUR = self.TW, self.DUR
        ch, cur = [], []
        for i, (w, s, e) in enumerate(TW):
            if cur and (len(cur) == 3 or len(" ".join(clean(TW[j][0]) for j in cur + [i])) > 17 or s - TW[cur[-1]][2] > 0.45):
                ch.append(cur); cur = []
            cur.append(i)
            if re.search(r"[.,:;?!]“?$", w): ch.append(cur); cur = []
        if cur: ch.append(cur)
        head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,2,90,90,600,1
Style: Title,Inter ExtraBold,58,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,1,0,3,20,0,8,70,70,230,1
Style: Sub,Inter SemiBold,42,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,0,0,3,14,0,8,70,70,322,1
Style: Series,Inter Black,34,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,4,0,3,12,0,8,70,70,150,1
Style: Note,Inter Black,50,&H00FFFFFF,&H00FFFFFF,&H001E68E2,&H001E68E2,0,0,0,0,100,100,0,0,3,16,0,8,90,90,470,1
Style: End,Inter ExtraBold,66,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,0,0,3,20,0,2,80,80,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        # intro: the first seconds carry the cover look (big hook + tags), so the platform's default cover
        # (first frame) IS the cover. Banner and captions start when the intro overlay leaves.
        intro = self.c.get("intro"); T = 0.0
        if intro:
            uw = intro.get("until_word")
            hit = next((t for t in TW if t[0] == uw), None) if uw else None
            T = hit[2] + 0.25 if hit else intro.get("dur", 2.5)
        self.intro_T = T
        b0 = max(0, T - 0.15) if intro else 0
        ev = []
        if self.c.get("series"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Series,,0,0,0,,{{\\fad(250,0)}}{self.c['series']}")
        tfs = f"\\fs{self.c['title_size']}" if self.c.get("title_size") else ""
        if self.c.get("title"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Title,,0,0,0,,{{\\fad(250,0){tfs}}}{self.c['title']}")
        if self.c.get("subtitle"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Sub,,0,0,0,,{{\\fad(250,0)}}{self.c['subtitle']}")
        if intro: ch = [idx for idx in ch if TW[idx[0]][1] >= T - 0.05]
        for ci, idx in enumerate(ch):
            cs = TW[idx[0]][1] - 0.04
            nxt = TW[ch[ci + 1][0]][1] - 0.04 if ci + 1 < len(ch) else DUR
            ce = nxt if nxt - TW[idx[-1]][2] < 0.6 else TW[idx[-1]][2] + 0.3
            for k, i in enumerate(idx):
                s = cs if k == 0 else TW[i][1]; e = TW[idx[k + 1]][1] if k + 1 < len(idx) else ce
                parts = [(f"{{\\c{GREEN}}}" + clean(TW[j][0]) + "{\\c&H00FFFFFF&}") if j == i else clean(TW[j][0]) for j in idx]
                pop = "{\\fscx112\\fscy112\\t(0,110,\\fscx100\\fscy100)}" if k == 0 else ""
                ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
        cw = self.c.get("card_from_word")
        card = next((t[1] for t in TW if t[0].strip("„“.,:;?!") == cw), max(0, DUR - 4)) - 0.05 if cw else max(0, DUR - 4)
        if self.c.get("card_style", "book") == "text":   # old plain site card; default is the booking card PNG
            ev.append(f"Dialogue: 2,{ts(card)},{ts(DUR)},End,,0,0,0,,{{\\fscx88\\fscy88\\t(0,160,\\fscx100\\fscy100)\\fad(150,0)}}{self.c.get('card', 'nutricentarzg.com')}")
        self.card_t = card
        # recipe notes: small orange boxes under the banner; t = src seconds, dur = output seconds, \N = line break
        for nt in self.c.get("notes", []):
            s = self.remap(nt["t"]); e = min(DUR - 0.3, s + nt.get("dur", 4.0))
            ev.append(f"Dialogue: 2,{ts(s)},{ts(e)},Note,,0,0,0,,{{\\fscx85\\fscy85\\t(0,160,\\fscx100\\fscy100)\\fad(150,200)}}{nt['text']}")
        open("work/subs.ass", "w").write(head + "\n".join(ev) + "\n")
        return card

    # ---------------- zoom: punch at pauses + slow drift inside shots (never flickers)
    def zoom_curve(self):
        punch = self.c.get("zoom", "punch") == "punch"
        starts = [self.remap(s) for s, e in self.iv]; shots, cur = [], 0
        for i in range(1, len(self.iv)):
            if self.zs[i] != self.zs[i - 1]: shots.append((starts[cur], starts[i], self.zs[cur])); cur = i
        shots.append((starts[cur], self.DUR, self.zs[cur]))
        z = np.ones(int(round(self.DUR * FPS)) + 2)
        for k, (a, b, close) in enumerate(shots):
            i0, i1 = int(round(a * FPS)), int(round(b * FPS))
            p = np.linspace(0, 1, max(1, i1 - i0)); ease = p * p * (3 - 2 * p)
            if punch:
                z0, d = (1.12 if close else 1.0), (0.05 if b - a > 2.5 else 0.025)
                z[i0:i1] = z0 - d * ease if close else z0 + d * ease
            else:
                z[i0:i1] = 1.0 + 0.08 * ease if k % 2 == 0 else 1.08 - 0.08 * ease
        return z


# ---------------------------------------------------------------- music (original, synthesized, royalty free)
def make_music(path, dur):
    from scipy.signal import lfilter, fftconvolve, butter, sosfilt
    from scipy.io import wavfile
    SR = 44100; N = int(SR * dur); rng = np.random.default_rng(7)
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)

    def place(b, s, t):
        i = int(t * SR)
        if i < len(b): j = min(len(b), i + len(s)); b[i:j] += s[:j - i]

    def pluck(m, d=1.0, v=0.3):
        p = int(SR / hz(m)); n = int(d * SR); x = np.zeros(n); x[:p] = lfilter([.5, .5], [1], rng.uniform(-1, 1, p))
        a = np.zeros(p + 2); a[0] = 1; a[p] = a[p + 1] = -0.996 / 2
        y = lfilter([1], a, x); y[-1300:] *= np.linspace(1, 0, 1300); return y * v

    def kick(v=.45):
        t = np.arange(int(.35 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(45 + 75 * np.exp(-t * 30)) / SR) * np.exp(-t * 9) * v

    def shaker(v):
        t = np.arange(int(.07 * SR)) / SR
        return sosfilt(butter(4, 6000, 'hp', fs=SR, output='sos'), rng.uniform(-1, 1, len(t))) * np.exp(-t * 60) * np.minimum(1, t / .008) * v

    def bass(m, d, v):
        t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * hz(m) * t) + .2 * np.sin(4 * np.pi * hz(m) * t)) * np.minimum(1, t / .02) * np.exp(-t * 1.5) * v

    def pad(notes, d, v=.06):
        t = np.arange(int((d + 1.5) * SR)) / SR; s = np.zeros(len(t))
        for m in notes:
            for c in (-5, 0, 5): s += np.sin(2 * np.pi * hz(m) * 2 ** (c / 1200) * t + rng.uniform(0, 6))
        return s * np.minimum(1, t / 1.2) * np.where(t < d, 1, np.exp(-(t - d) / .5)) * v / len(notes)

    beat = 60 / 100; bar = 4 * beat
    chords = [(41, [65, 69, 72]), (36, [64, 67, 72]), (38, [62, 65, 69]), (34, [62, 65, 70])]
    pl, dr, bs, pd = (np.zeros(N) for _ in range(4)); t = 0.0; i = 0
    while t < dur:
        root, ch = chords[i % 4]
        for k, m in enumerate([ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[2]]):
            place(pl, pluck(m, 1.0, .30 if k % 4 == 0 else .22), t + k * beat / 2)
        for b in range(4):
            if b in (0, 2): place(dr, kick(), t + b * beat)
            place(dr, shaker(.05), t + b * beat + beat / 2); place(dr, shaker(.025), t + b * beat + beat * .75)
        place(bs, bass(root, beat * 1.8, .22), t); place(bs, bass(root, beat * 1.8, .18), t + 2 * beat)
        place(pd, pad(ch, bar), t); t += bar; i += 1
    pl = sosfilt(butter(2, 4500, 'lp', fs=SR, output='sos'), pl)
    st = lambda x, p=0: np.stack([x * (1 - p) ** .5 * .9, x * (1 + p) ** .5 * .9], 1)
    x = st(pl, .25) + st(dr) + st(bs) + st(pd, -.2)
    tt = np.arange(int(1.6 * SR)) / SR; out = []
    for c in range(2):
        ir = sosfilt(butter(2, 5000, 'lp', fs=SR, output='sos'), rng.normal(0, 1, len(tt))) * np.exp(-tt / .35); ir /= np.sqrt((ir ** 2).sum())
        out.append(x[:, c] * .8 + fftconvolve(x[:, c], ir)[:N] * .44)
    x = sosfilt(butter(2, 60, 'hp', fs=SR, output='sos'), np.stack(out, 1), axis=0); x = x / np.abs(x).max() * .89
    wavfile.write(path, SR, (x * 32767).astype(np.int16))


# ---------------------------------------------------------------- intro overlay (= the cover)
def intro_png(cfg, path):
    """Transparent 1080x1920 overlay for the first seconds: soft dark band, big hook, green sub pill, food tags.
    cfg intro: {"title", "sub", "y" (top of hook, default 860), "until_word", "tags": [{"text","x","y","color","note"}]}"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    it = cfg["intro"]; F = lambda st, sz: ImageFont.truetype(font(st), sz)
    COL = {"green": (62, 142, 65, 255), "orange": (226, 104, 30, 255), "black": (0, 0, 0, 255)}
    y0 = it.get("y", 860)
    band = Image.new("L", (W, H), 0); ImageDraw.Draw(band).rectangle((0, y0 - 40, W, y0 + 340), fill=150)
    band = band.filter(ImageFilter.GaussianBlur(45))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(band)
    d = ImageDraw.Draw(im)
    size = it.get("size", 116)
    while True:
        f = F("Black", size); lines, cur = [], ""
        for w in it["title"].split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= 980 or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        if (len(lines) <= 2 and max(d.textlength(l, font=f) for l in lines) <= 980) or size <= 70: break
        size -= 6
    y = y0
    for l in lines:
        d.text((W / 2, y), l, font=f, fill="white", anchor="mt", stroke_width=max(6, size // 15), stroke_fill="black"); y += size * 1.06

    def pill(cx, y, text, f, fill):
        tw = d.textlength(text, font=f)
        d.rounded_rectangle((cx - tw / 2 - 24, y, cx + tw / 2 + 24, y + f.size + 26), 18, fill=fill)
        d.text((cx, y + 13), text, font=f, fill="white", anchor="mt"); return y + f.size + 26
    if it.get("sub"):
        fs = F("ExtraBold", 48)
        while d.textlength(it["sub"], font=fs) > 900: fs = F("ExtraBold", fs.size - 2)
        pill(W / 2, y + 14, it["sub"], fs, COL["green"])
    for tg in it.get("tags", []):
        yy = pill(tg["x"], tg["y"], tg["text"], F("Black", tg.get("size", 46)), COL.get(tg.get("color", "green")))
        if tg.get("note"):
            d.text((tg["x"], yy + 8), tg["note"], font=F("Black", 38), fill="white", anchor="mt", stroke_width=4, stroke_fill="black")
    im.save(path)


# ---------------------------------------------------------------- name tag + booking card (PNG layers)
def _shadow(im, box, r):
    from PIL import Image, ImageDraw, ImageFilter
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle(box, r, fill=(0, 0, 0, 110))
    return Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))


def name_tag_png(cfg, path, x=50, bottom=1600):
    """Mom's name (green box) and titles (dark box) lower left, below the captions. cfg name_tag: [name, line, ...] or false."""
    from PIL import Image, ImageDraw, ImageFont
    name, *lines = cfg.get("name_tag", NAME_TAG)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fn, fl = ImageFont.truetype(font("ExtraBold"), 54), ImageFont.truetype(font("SemiBold"), 36)
    nw = d.textlength(name, font=fn); lw = max(d.textlength(l, font=fl) for l in lines)
    y1 = bottom - (44 + 48 * len(lines)); y0 = y1 - 88
    im = _shadow(im, (x, y0, x + max(nw, lw) + 56, bottom), 20); d = ImageDraw.Draw(im)
    d.rounded_rectangle((x, y1 - 6, x + lw + 56, bottom), 18, fill=(0, 0, 0, 190))
    d.rounded_rectangle((x, y0, x + nw + 56, y1 + 6), 18, fill=(62, 142, 65, 255))
    d.text((x + 28, y0 + 15), name, font=fn, fill="white")
    for i, l in enumerate(lines): d.text((x + 28, y1 + 18 + i * 48), l, font=fl, fill="white")
    im.save(path)


def book_card_png(cfg, path, top=None):
    """Booking card at the bottom (y 1355 to 1611, below the captions): line, green NARUČI SE button, site.
    cfg card_top moves it (450 = under the banner, for recipe endings with the food at the bottom and no face in the frame).
    cfg book_card: [line, button, site]. The button cannot be clicked; the real link goes in the post or profile."""
    from PIL import Image, ImageDraw, ImageFont
    top = cfg.get("card_top", 1355) if top is None else top
    t1, tb, ts = cfg.get("book_card", BOOK_CARD); F = lambda st, sz: ImageFont.truetype(font(st), sz)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f1, fb, fs = F("SemiBold", 40), F("Black", 68), F("ExtraBold", 40)
    pw = 700; px0 = (W - pw) / 2; bw = d.textlength(tb, font=fb) + 120; bh = 104; yb = top + 70; bottom = yb + bh + 82
    im = _shadow(im, (px0, top, px0 + pw, bottom), 28); d = ImageDraw.Draw(im)
    d.rounded_rectangle((px0, top, px0 + pw, bottom), 28, fill=(0, 0, 0, 190))
    d.text((W / 2, top + 16), t1, font=f1, fill="white", anchor="mt")
    d.rounded_rectangle(((W - bw) / 2, yb, (W + bw) / 2, yb + bh), bh / 2, fill=(62, 142, 65, 255), outline="white", width=4)
    d.text((W / 2, yb + bh / 2 + 2), tb, font=fb, fill="white", anchor="mm")
    d.text((W / 2, yb + bh + 18), ts, font=fs, fill="white", anchor="mt")
    im.save(path)


# ---------------------------------------------------------------- render
def render(cfg):
    from PIL import Image
    ed = Edit(cfg); src = cfg["src"]; iv, DUR = ed.iv, ed.DUR
    ed.subs()
    print(f"{len(iv)} cuts, {DUR:.2f}s", flush=True)
    if cfg.get("mix_only") and all(os.path.exists(f) for f in ("work/voice.wav", "work/zoomed.mkv")): return mix(cfg, ed)
    # voice: clean + two pass loudnorm (-14 LUFS: a bit louder, she records quietly)
    fc = [f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={e - s - 0.02:.3f}:d=0.02[a{i}]" for i, (s, e) in enumerate(iv)]
    fc.append("".join(f"[a{i}]" for i in range(len(iv))) + f"concat=n={len(iv)}:v=0:a=1[ca]")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", ";".join(fc), "-map", "[ca]", "-c:a", "pcm_s16le", "-ar", "48000", "work/voice_raw.wav"])
    nf = round(json.load(open("work/regions.json"))["noise_floor"])
    pre = f"highpass=f=80,afftdn=nf={max(-80, nf)}:nr=10,acompressor=threshold=-26dB:ratio=2.5:attack=8:release=150:makeup=1"
    m = run(["ffmpeg", "-hide_banner", "-i", "work/voice_raw.wav", "-af", pre + ",loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"])
    j = json.loads(m[m.rindex("{"):])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", "work/voice_raw.wav", "-af", pre + "," + ln + ",aresample=48000", "-ac", "2", "work/voice.wav"])
    print("voice done", flush=True)
    # video: native cut, then per-frame sub-pixel zoom (cover 9:16 at 1080x1920)
    # one select filter instead of N trims + concat: trims on one input buffer frames in RAM and get OOM killed on long sources
    sel = "+".join(f"between(t,{s - 0.25 / FPS:.4f},{e - 0.75 / FPS:.4f})" for s, e in iv)   # frames s*FPS .. e*FPS-1
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"fps={FPS},select='{sel}',setpts=N/{FPS}/TB", "-an", "-c:v", "ffv1", "work/native.mkv"])
    SW, SH = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                       "work/native.mkv"], capture_output=True, text=True).stdout.strip().split(","))
    z = ed.zoom_curve(); fy = 0.30; cover = max(W / SW, H / SH)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "work/native.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", "work/zoomed.mkv"], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = dec.stdout.read(SW * SH * 3)
        if len(buf) < SW * SH * 3: break
        k = 1 / (cover * z[min(i, len(z) - 1)])
        img = Image.frombytes("RGB", (SW, SH), buf).transform((W, H), Image.AFFINE,
              (k, 0, SW / 2 - W / 2 * k, 0, k, SH * fy - H * fy * k), resample=Image.BICUBIC)
        enc.stdin.write(img.tobytes()); i += 1
    enc.stdin.close(); enc.wait()
    print("zoom done", flush=True)
    mix(cfg, ed)


def mix(cfg, ed):
    """Final mix only: reuses work/voice.wav and work/zoomed.mkv (cfg mix_only re-runs just this, about 4 min)."""
    DUR = ed.DUR
    # music + final mix
    mf = cfg.get("music_file") or (MUSIC if os.path.exists(MUSIC) else None)   # default: Jure's chosen track
    if mf: run(["ffmpeg", "-v", "error", "-y", "-i", mf, "-af", "silenceremove=start_periods=1:start_threshold=-50dB", "-ar", "44100", "-ac", "2", "work/music.wav"])
    elif not os.path.exists("work/music.wav") or cfg.get("remake_music"): make_music("work/music.wav", DUR + 5)   # last resort only
    mm = run(["ffmpeg", "-hide_banner", "-i", "work/music.wav", "-af", "ebur128", "-f", "null", "-"])
    va = cfg.get("voice_advance", 0.05)   # the voice chain (atrim + afftdn) lands about 50 ms late; check with `sync`
    gain = cfg.get("music_lufs", -24.5) - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", mm)[-1])
    fo = DUR - 0.3
    fc = (f"[2:a]aresample=48000,atrim=0:{DUR:.3f},volume={gain:.2f}dB,afade=t=in:d=0.4,afade=t=out:st={DUR - 1.5:.3f}:d=1.5[mus];"
          f"[1:a]atrim=start={va:.3f},asetpts=PTS-STARTPTS,apad=whole_dur={DUR:.3f},asplit[vo][sc];[mus][sc]sidechaincompress=threshold=0.04:ratio=3:attack=40:release=450[duck];"
          f"[vo][duck]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false,afade=t=out:st={fo:.3f}:d=0.3[aout];"
          f"[0:v]unsharp=5:5:0.45:5:5:0,ass=work/subs.ass,fade=t=out:st={fo:.3f}:d=0.3,format=yuv420p[vout]")
    extra = []
    if cfg.get("intro"):
        T = ed.intro_T; intro_png(cfg, "work/intro.png")
        fc = fc.replace(f"ass=work/subs.ass,fade=t=out", f"ass=work/subs.ass[vs];[3:v]format=rgba,fade=t=out:st={T - 0.35:.3f}:d=0.35:alpha=1[ov];"
                        f"[vs][ov]overlay=0:0:enable='lte(t,{T:.3f})',fade=t=out")
        extra = ["-loop", "1", "-t", f"{DUR:.3f}", "-i", "work/intro.png"]
    # PNG layers: name tag for 5 s when the intro leaves (3 s without intro), booking card from card_from_word to the end,
    # plus cfg overlays [{"png", "t0": seconds | "intro" | "card", "dur" (optional, else to the end)}]
    lay = list(cfg.get("overlays", []))
    if cfg.get("name_tag", NAME_TAG):
        name_tag_png(cfg, "work/name_tag.png"); lay.insert(0, {"png": "work/name_tag.png", "t0": "intro", "dur": 5.0})
    if cfg.get("card_style", "book") == "book":
        book_card_png(cfg, "work/book_card.png"); lay.append({"png": "work/book_card.png", "t0": "card"})
    ni = 3 + (1 if cfg.get("intro") else 0)
    for k, o in enumerate(lay):
        t0 = {"card": ed.card_t, "intro": ed.intro_T if cfg.get("intro") else 3.0}[o["t0"]] if isinstance(o["t0"], str) else o["t0"]
        t1 = min(DUR, t0 + o["dur"]) if o.get("dur") else DUR
        fx = f"fade=t=in:st={t0:.3f}:d=0.3:alpha=1" + (f",fade=t=out:st={t1 - 0.35:.3f}:d=0.35:alpha=1" if t1 < DUR else "")
        tail = f",fade=t=out:st={fo:.3f}:d=0.3,format=yuv420p[vout]"
        fc = fc.replace(tail, f"[pv{k}];[{ni + k}:v]format=rgba,{fx}[po{k}];[pv{k}][po{k}]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'" + tail)
        extra += ["-loop", "1", "-t", f"{DUR:.3f}", "-i", o["png"]]
        print(f"layer {o['png']} {t0:.2f}-{t1:.2f}", flush=True)
    out = cfg.get("out", "out.mp4")
    # two pass at a bitrate that lands under 28.5 MB (SendUserFile limit 30 MB; crf retries on long videos took 3 slow passes)
    vk = int(min(6000, 28.5e6 * 8 / DUR / 1000 - 160))
    base = ["ffmpeg", "-y", "-v", "error", "-i", "work/zoomed.mkv", "-i", "work/voice.wav", "-i", "work/music.wav"] + extra + ["-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-b:v", f"{vk}k", "-maxrate", f"{int(vk * 1.9)}k", "-bufsize", f"{vk * 3}k",
            "-preset", "medium", "-profile:v", "high", "-r", str(FPS), "-passlogfile", "work/p2", "-t", f"{DUR:.3f}"]
    run(base + ["-pass", "1", "-an", "-f", "null", "/dev/null"]); print("pass 1 done", flush=True)
    run(base + ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out])
    print(f"DONE {out} {DUR:.2f}s {os.path.getsize(out) / 1e6:.1f} MB", flush=True)


def get_cv2():
    """Haar face/eye cascades: the preinstalled OpenCV 5 lacks them, so use a private 4.x copy."""
    import importlib
    try:
        import cv2
        if hasattr(cv2, "CascadeClassifier"): return cv2
    except ImportError: pass
    tgt = os.path.expanduser("~/.cache/cv4")
    if not os.path.isdir(os.path.join(tgt, "cv2")):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", tgt, "--no-deps", "opencv-python-headless==4.10.0.84"], check=True)
    for m in [m for m in sys.modules if m == "cv2" or m.startswith("cv2.")]: del sys.modules[m]
    sys.path.insert(0, tgt); importlib.invalidate_caches()
    import cv2
    return cv2


def font(style):
    return subprocess.run(["fc-match", f"Inter:style={style}", "-f", "%{file}"], capture_output=True, text=True).stdout


def yunet(cv2):
    """YuNet face detector with 5 landmarks (eyes, nose, mouth corners); model fetched once from opencv_zoo."""
    p = os.path.expanduser("~/.cache/yunet/yunet.onnx")
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        subprocess.run(["curl", "-sSL", "-o", p, "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
                        "face_detection_yunet/face_detection_yunet_2023mar.onnx"], check=True)
    return cv2.FaceDetectorYN.create(p, "", (320, 320), 0.8)


def frame(src, t):
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                          capture_output=True).stdout


def face_scan(cfg, step=0.25):
    """Every kept moment: face box + smile proxy (mouth corner width / eye distance; wider = bigger smile)."""
    cv2 = get_cv2(); det = yunet(cv2); ed = Edit(cfg); out = []
    for s, e in ed.iv:
        for t in np.arange(s, e, step):
            png = frame(cfg["src"], t)
            if not png: continue
            img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
            det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
            if f is None: continue
            f = f[0]; ratio = np.linalg.norm(f[12:14] - f[10:12]) / np.linalg.norm(f[6:8] - f[4:6])
            out.append((float(ratio), float(t), png, tuple(int(v) for v in f[:4])))
    return out


def candidates(cfg):
    """work/candidates.png: 24 face crops (widest mouth first, plus the moments after her last word), labelled with
    source seconds. LOOK at it and put 3 frames where she clearly SMILES (eyes too) into cfg thumb_times."""
    from PIL import Image, ImageDraw, ImageFont
    import io
    scan = face_scan(cfg); last = json.load(open("work/regions.json"))["regions"]
    last_word = max(e for s, e in last if e <= cfg["end"])
    tail = [r for r in scan if r[1] > last_word + 0.1][:4]
    picks = list(tail)
    for r in sorted(scan, key=lambda r: -r[0]):
        if len(picks) >= 24: break
        if all(abs(r[1] - p[1]) >= 0.75 for p in picks): picks.append(r)
    fnt = ImageFont.truetype(font("Bold"), 22); G = Image.new("RGB", (220 * 6, 240 * 4))
    for i, (ratio, t, png, (x, y, w, h)) in enumerate(picks):
        im = Image.open(io.BytesIO(png)).convert("RGB"); p = int(w * 0.35)
        im = im.crop((max(0, x - p), max(0, y - p), x + w + p, y + h + p // 2)).resize((220, 240))
        ImageDraw.Draw(im).text((6, 4), f"{t:.2f}", font=fnt, fill="yellow", stroke_width=2, stroke_fill="black")
        G.paste(im, ((i % 6) * 220, (i // 6) * 240))
    G.save("work/candidates.png"); print("work/candidates.png  (first 4 tiles = after her last word)")


def thumbs(cfg, n=3):
    """Catchy 9:16 covers from frames where she SMILES: cfg thumb_times (chosen by looking at candidates.png);
    fallback = widest mouth frames. Face in the upper third, hook text BELOW the chin (never over the mouth),
    everything inside the centre 4:5 area so profile grids do not crop it. Writes work/thumb_1..n.png."""
    import io
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
    cv2 = get_cv2(); det = yunet(cv2); src = cfg["src"]
    times = cfg.get("thumb_times") or [r[1] for r in sorted(face_scan(cfg), key=lambda r: -r[0])]
    picks = []
    for t in times:
        if any(abs(t - p[0]) < 1.0 for p in picks): continue
        png = frame(src, t); img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
        if f is None: continue
        picks.append((t, png, tuple(int(v) for v in f[0][:4])))
        if len(picks) == n: break
    title = cfg.get("thumb_title", cfg.get("title", "")); sub = cfg.get("thumb_sub", cfg.get("subtitle", ""))
    for k, (t, png, (fx, fy_, fw, fh)) in enumerate(picks, 1):
        im = Image.open(io.BytesIO(png)).convert("RGB"); SW, SH = im.size
        c = max(W / SW, H / SH, 0.20 * H / fh)              # face about 20% of the height, never smaller than cover
        im = im.resize((int(SW * c), int(SH * c)), Image.LANCZOS)
        cx, cy = (fx + fw / 2) * c, (fy_ + fh / 2) * c        # face centre -> x middle, y at 27%
        x0 = int(min(max(0, cx - W / 2), im.width - W)); y0 = int(min(max(0, cy - 0.27 * H), im.height - H))
        im = im.crop((x0, y0, x0 + W, y0 + H))
        chin = (fy_ + fh) * c - y0
        im = ImageEnhance.Contrast(im).enhance(1.08); im = ImageEnhance.Color(im).enhance(1.12)
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        top = int(max(chin + 70, 760))
        if cfg.get("thumb_image"):
            # topic photo (e.g. measuring tape around a waist) as background, her smiling face in a ringed circle
            r = int(0.85 * max(fw, fh) * c); fcy = int(cy - y0)
            face = im.crop((W // 2 - r, fcy - r, W // 2 + r, fcy + r)).resize((340, 340), Image.LANCZOS)
            bg = Image.open(cfg["thumb_image"]).convert("RGB"); BW, BH = bg.size; cb = max(W / BW, H / BH)
            bg = bg.resize((int(BW * cb), int(BH * cb)), Image.LANCZOS)
            foc = cfg.get("thumb_image_focus", 0.5)              # vertical position of the subject in the photo, 0..1
            bx = (bg.width - W) // 2; by = int(min(max(0, foc * bg.height - 0.45 * H), bg.height - H))
            im = ImageEnhance.Color(bg.crop((bx, by, bx + W, by + H))).enhance(1.1)
            m = Image.new("L", (340, 340), 0); ImageDraw.Draw(m).ellipse((0, 0, 339, 339), fill=255)
            ImageDraw.Draw(im).ellipse((W // 2 - 182, 300 - 12, W // 2 + 182, 300 + 352), fill="white")
            im.paste(face, (W // 2 - 170, 300), m)
            top = 1080
        grad = np.clip((np.arange(H) - (top - 120)) / 300, 0, 1) * 175
        mask = Image.fromarray(np.repeat(grad[:, None], W, 1).astype(np.uint8))
        im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, mask)
        d = ImageDraw.Draw(im)
        words_ = title.split(); size = 150
        while True:
            f = ImageFont.truetype(font("Black"), size); lines, cur = [], ""
            for w in words_:
                test = (cur + " " + w).strip()
                if d.textlength(test, font=f) <= 960 or not cur: cur = test
                else: lines.append(cur); cur = w
            lines.append(cur)
            if (len(lines) <= 2 and max(d.textlength(l, font=f) for l in lines) <= 960) or size <= 80: break
            size -= 6
        y = top
        for l in lines:
            d.text((W / 2, y), l, font=f, fill="white", anchor="mt", stroke_width=max(6, size // 16), stroke_fill="black"); y += size * 1.08
        if sub:
            fs = ImageFont.truetype(font("ExtraBold"), 52)
            while d.textlength(sub, font=fs) > 900: fs = ImageFont.truetype(font("ExtraBold"), fs.size - 2)
            tw = d.textlength(sub, font=fs); y += 26
            d.rounded_rectangle((W / 2 - tw / 2 - 28, y, W / 2 + tw / 2 + 28, y + fs.size + 34), 22, fill=(62, 142, 65))
            d.text((W / 2, y + 17), sub, font=fs, fill="white", anchor="mt"); y += fs.size + 34
        fb = ImageFont.truetype(font("ExtraBold"), 40)
        d.text((W / 2, min(1580, y + 50)), cfg.get("card", "nutricentarzg.com"), font=fb, fill="white", anchor="mt", stroke_width=3, stroke_fill="black")
        im.save(f"work/thumb_{k}.png"); print(f"work/thumb_{k}.png  frame {t:.2f}s  text block ends y={int(y)} (keep < 1635)")


def sync(cfg):
    """Lip sync check of the finished video: per kept interval, the offset of the output audio against the source audio
    (5 ms envelope). Video frames are exact by construction (cuts on the frame grid). The median must be within 15 ms."""
    ed = Edit(cfg); out = cfg.get("out", "out.mp4")

    def env(src, af):
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af", af, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                         capture_output=True).stdout, np.float32)
        n = len(a) // 80; return np.log10(np.sqrt((a[:n * 80].reshape(n, 80) ** 2).mean(1)) + 1e-6)
    O = env(out, "highpass=f=200"); S = env(cfg["src"], "aresample=async=1:first_pts=0,highpass=f=200"); res = []
    for s, e in ed.iv:
        if e - s < 2: continue
        o0 = ed.remap(s) + 0.1; n = int((e - s - 0.2) * 200); o = O[int(o0 * 200):int(o0 * 200) + n]; b = int((s + 0.1) * 200)
        res.append(max(range(-30, 31), key=lambda L: np.corrcoef(o, S[b + L:b + L + n])[0, 1]) * 5)
    med = float(np.median(res))
    print(f"voice vs lips per interval (ms, negative = voice late): {res}\nmedian {med:.0f} ms" + ("  OK" if abs(med) <= 15 else
          f"  -> set voice_advance {cfg.get('voice_advance', 0.05) - med / 1000:.3f} and re-run render with mix_only"))


def plan(cfg):
    ed = Edit(cfg); card = ed.subs()
    for l in getattr(ed, "reg_log", []): print("camera noise:", l)
    for r, idx in sorted(ed.groups.items()):
        print(f"{ed.REG[r][0]:6.2f}-{ed.REG[r][1]:6.2f}", " ".join(ed.words[k][0] for k in idx))
    toggles = sum(1 for a, b in zip(ed.zs, ed.zs[1:]) if a != b)
    print(f"\n{len(ed.iv)} cuts, {ed.DUR:.2f}s, card from {card:.2f}s, zoom toggles {toggles}")
    # preview: a source frame near the card time with all overlays
    t_src = next((s + (card - ed.remap(s)) for s, e in ed.iv if ed.remap(s) <= card <= ed.remap(e)), cfg["start"])
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_src + 0.5:.2f}", "-i", cfg["src"], "-frames:v", "1", "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setpts=PTS-STARTPTS+{card + 0.5:.2f}/TB,ass=work/subs.ass,scale=360:-1", "work/preview.png"])
    if cfg.get("card_style", "book") == "book":    # booking card on the preview
        from PIL import Image
        book_card_png(cfg, "work/book_card.png"); im = Image.open("work/preview.png").convert("RGBA")
        im.alpha_composite(Image.open("work/book_card.png").resize(im.size)); im.save("work/preview.png")
    print("preview: work/preview.png")
    if cfg.get("name_tag", NAME_TAG):              # name tag on a frame just after the intro (approximate source time)
        name_tag_png(cfg, "work/name_tag.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cfg['start'] + ed.intro_T + 1:.2f}", "-i", cfg["src"], "-i", "work/name_tag.png", "-frames:v", "1",
             "-filter_complex", f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[b];[b][1:v]overlay=0:0,scale=540:-1",
             "work/name_tag_preview.png"])
        print("name tag: work/name_tag_preview.png (must sit below the captions and clear of her face)")
    if cfg.get("intro"):   # first frame = what platforms show as the cover
        intro_png(cfg, "work/intro.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cfg['start']:.2f}", "-i", cfg["src"], "-i", "work/intro.png", "-frames:v", "1", "-filter_complex",
             f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[b];[b][1:v]overlay=0:0,scale=540:-1", "work/first_frame.png"])
        print(f"intro until {ed.intro_T:.2f}s; first frame (= cover): work/first_frame.png")


def assemble(base, out, segs):
    """Several clips / reordered parts: base has src.mp4 + work/ from analyze (clips joined first). Builds out/src.mov
    from source segments [[s,e],...] in play order and shifts the transcript and regions (no re-transcription)."""
    os.makedirs(f"{out}/work", exist_ok=True); fc = []; ins = []
    # one seeked input per segment: trimming one input out of order buffers every frame in RAM (OOM)
    for i, (s, e) in enumerate(segs):
        ins += ["-ss", f"{s}", "-t", f"{e - s}", "-i", f"{base}/src.mp4"]
        fc.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}];[{i}:a]asetpts=PTS-STARTPTS[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-r", "30", "-c:a", "pcm_s16le", f"{out}/src.mov"])
    tr = json.load(open(f"{base}/work/tr.json")); rg = json.load(open(f"{base}/work/regions.json"))
    words, regs, off = [], [], 0.0
    for s, e in segs:
        for seg in tr:
            for w in seg["words"]:
                if s <= (w["s"] + w["e"]) / 2 <= e: words.append({**w, "s": max(0, w["s"] - s) + off, "e": min(e, w["e"]) - s + off})
        for a, b in rg["regions"]:
            a2, b2 = max(a, s), min(b, e)
            if b2 - a2 > 0.1: regs.append([a2 - s + off, b2 - s + off])
        off += e - s
    json.dump([{"text": "", "words": words}], open(f"{out}/work/tr.json", "w"), ensure_ascii=False, indent=1)
    json.dump({**rg, "regions": regs, "duration": off}, open(f"{out}/work/regions.json", "w"))
    print(f"{out}: {off:.2f}s, {len(words)} words; use src.mov, start 0, end {off:.2f}")


def join(out, clips, hflip=False):
    """Phone clips in play order -> one 1080x1920 30 fps source. Each clip's video is trimmed to whole frames and its audio
    delayed by its start_time, then trimmed or padded to exactly that length, so audio never drifts ahead of the lips.
    hflip mirrors every clip back (the camera recorded mirrored: the NutricentarZg shirt logo reads backwards)."""
    ins, fc, t = [], [], 0.0
    for i, f in enumerate(clips):
        n = int(re.findall(r"frame=\s*(\d+)", subprocess.run(["ffmpeg", "-i", f, "-vf", f"fps={FPS}", "-an", "-f", "null", "-"],
                                                              capture_output=True, text=True).stderr)[-1])
        st = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time", "-of", "csv=p=0", f],
                            capture_output=True, text=True).stdout.strip().split(",")[0] or "0"
        d = n / FPS; ms = round(float(st) * 1000); ins += ["-i", f]
        fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,{'hflip,' if hflip else ''}fps={FPS},"
                  f"trim=end_frame={n},setpts=PTS-STARTPTS[v{i}];[{i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                  f"adelay={ms}:all=1,atrim=end={d:.6f},apad=whole_dur={d:.6f},asetpts=PTS-STARTPTS[a{i}]")
        print(f"{t:8.2f}  {os.path.basename(f)}  ({d:.2f}s)"); t += d
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=1[v][a]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16",
         "-preset", "veryfast", "-c:a", "aac", "-b:a", "256k", out])
    print(f"{out}: {t:.2f}s (clip start times above)")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "analyze": analyze(arg)
    elif cmd == "join":   # optional --hflip anywhere after the command
        a = [x for x in sys.argv[2:] if x != "--hflip"]; join(a[0], a[1:], "--hflip" in sys.argv)
    elif cmd == "assemble": assemble(arg, sys.argv[3], json.loads(sys.argv[4]))
    else:
        cfg = json.load(open(arg))
        {"plan": plan, "render": render, "thumbs": thumbs, "candidates": candidates, "sync": sync}[cmd](cfg)
```