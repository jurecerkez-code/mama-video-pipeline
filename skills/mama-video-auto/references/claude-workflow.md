# How Claude edits mom's videos (workflow and the reasons)

This is the procedure Claude follows in the chat with Jure when he sends a folder of mom's clips, written down so Hermes can do the same work on the server. It is the long form of the rules in `SKILL.md`; the editor commands are the same (`server/editor/mama_video.py`). A full real example with every step, time and mistake: [`docs/worklogs/2026-12-10_claude_three_videos.md`](../../../docs/arhiva/worklogs/2026-12-10_claude_three_videos.md).

The difference to Hermes: in the chat Jure answers questions, on the server nobody does. Wherever this file says "ask Jure", Hermes decides with the rule given and writes the choice into `notes_for_jure`, or holds when the rule says so.

## 0. The goal, in one line
One finished 9:16 video per topic, whose first frame is a catchy cover (she smiles, hook below her chin), with captions that are exactly her words, her name tag after the intro and the booking card at the end, that mom only has to upload.

## 1. Look at everything before touching anything
1. List the folder. One subfolder = one video. Note file sizes and durations (`ffprobe`). Files named `x (1).mp4` with the same size as `x.mp4` are duplicates.
2. Read every script or recipe (`.docx`: `zipfile`, `word/document.xml`, text of every `w:t`). Layout wishes inside it (name tag text, timing, cover text, "gumb") are instructions.
3. Make a contact sheet of EVERY clip, one frame per 2 s (1 per s for short clips), tiled 15x5, with the clip time printed on each tile. Why: one picture shows what the clip is (talking head, overhead cooking, eating), where she starts and stops the camera, and the order of the steps.
4. Mirror check: crop the shirt logo in every clip. "NutricentarZg" backwards means the camera recorded mirrored: join with `--hflip` (E14).
5. Decide the play order per video: talking intro first (it carries the smiling cover frame, even when it was recorded last), the steps in recording order, the closing (tasting, "evo ovako izgleda") last.

Why first and why everything: Jure's rule. Edits that start before the whole material is understood get redone (a missing clip, a script line she did not record, a mirrored camera found after the render).

## 2. Join and transcribe
- `join` (with `--hflip` when mirrored) in play order into one `src.mp4`. Never a plain ffmpeg concat: every phone clip's audio is about 20 ms shorter than its video and the drift adds up clip by clip.
- `analyze` gives `work/tr.json`, `work/regions.json` and the start and end contact sheets.
- Long sources: whisper large-v3 on CPU is OOM killed somewhere above about 4 min of audio on an 8 GB machine, even in windows inside one process (memory grows window by window). Transcribe in windows of at most 70 s cut in the middle of silences, one process per window, and keep finished windows so a rerun skips them. Windows over continuous kitchen noise (frying) can still be killed: retry those in 20 s windows.
- Then check coverage: every speech region should hold words. A region without words is a hole (whisper skipped the first 30 s of a 1:50 clip once, with no error). Transcribe the hole again.

## 3. Make the words right
For every word with low probability, every sentence that is not proper Croatian, and every step of a recipe:
1. Transcribe 8 to 25 s around it again, from the raw audio WITHOUT loudnorm (loudnorm lifts the noise floor and whisper then invents text), first with no prompt.
2. If still unsure, run the same window with each candidate sentence as `initial_prompt` and compare `avg_logprob`; higher wins. Keep prompts short (long prompts get OOM killed on 2 CPUs).
3. If the winner is nonsense for the topic, write the word that fits the meaning and put it on the list for Jure.

Rules for what ends up on screen:
- Her words, not the script and not perfect grammar: "puno kolagen", "Idemo na pečenje", "jedna žličica soli" stay as spoken. Mom checks captions against her voice and corrects anything that differs.
- Standard spelling for dialect sounds: ujutru > ujutro, hemeroide > hemoroide, antijoksidans > antioksidans, krompir > krumpir, tanjir > tanjur. Tell Jure which ones.
- Add punctuation where a sentence ends; captions break on it.
- Delete invented YouTube phrases ("Hvala što pratite kanal", "Pogledajte naš kanal", "Uvijek će se uvijek učiniti", "ću ću ću").

## 4. Report, then ask once (chat only)
One message per batch: per video the clips and order, what she says, the fixes, the problems (mirroring, missing steps, missing numbers, files too big). Then ONE question card with only the open points: title per video (recommended option first, describing what the video shows), and anything only Jure or mom can answer (oven temperature, an unclear word). Reread the message before sending: "usporim" (slow down) was once written for "ubrzam" (speed up).

On the server: pick the recommended option yourself, and hold only for the cases in `SKILL.md`.

## 5. Build the edit
Talking video:
- `start` on a frame where she smiles with eyes open toward the camera: crop the face at 3 or 4 times between 0.3 and 0.8 s before her first word and look; the widest mouth is not always the best (3.3 s looked down, 2.8 s was the warm smile).
- `end` just before she reaches for the camera (`task.md`, end contact sheet), not a second after her last word: she may still taste it or say goodbye.
- Cut false starts with `assemble` segments (a 1 to 1.5 s fragment survives the cleaner).
- `keep_pauses`: the silence before her first word, an action she shows (pouring and drinking the spoon of oil), a beat after a punchline ("Pecka u grlu."). One pair per gap, exactly [end of previous region, start of next region]; check `Edit(cfg).iv`. Thinking pauses with a still face are left to the editor (E19; they went to 0.23 s before 15 Dec 2026). The srce edit with every second: `style-srce.md`.
- Inserts: when mom sends b-roll for a spot (bottle and spoon over the pour, 12 Dec), the insert's picture replaces that stretch and her voice from the talk plays on under it. Built by hand in the chat on 12 Dec; since E18 the editor does it as an `assemble` insert piece (shape in `assemble.md`).

Talking head in one take: no sentence is cut unless a rule of `style-akne.md` section 2 fires; the acne cut kept all 24 sentences and 80 % of the clip.

Recipe video (the cut is built by hand, segment by segment, in source seconds):
- Talking intro: speed 1, the normal silence cutter.
- Overhead parts where she names a step: speed 1 and kept whole (her pauses while she pours stay, mom asks for that). Whole does not mean one region: keep the energy regions so the captions snap to her real speech, and keep every gap inside with `keep_pauses`. One region per segment stretched the captions over the whole segment, up to 10 s late.
- Wordless parts: 3x to 5x with quiet sound; drop long repeats (minutes of frying or cutting).
- Closing (tasting): speed 1, whole; eating is the payoff.
- Move a segment edge 0.3 to 0.5 s when her last word would fall just outside it.
- Notes (orange boxes) for amounts and oven numbers she does not say, from her recipe document, only over overhead shots (in the wide talking shot the note crosses her face), at the moment that step is on screen. Times are in the assembled timeline.
- Where the closing food is at the bottom of the frame, place the booking card so it does not hide it: reorder so her closing sentence plays over a shot with table at the bottom, or `card_top` 450 when no face is in the frame, or a later `card_from_word`.

Both: title = the hook on the cover and the banner, same text, natural spoken word order, grammar checked; the title raises the question and the subtitle answers it with the concrete thing (srce, jetrica); `until_word` = end of her first sentence, or its first comma when the sentence is longer than about 6 s. The jetrica edit with every segment and speed: `style-jetrica.md`.

## 6. Check before the expensive render
`plan`, then read every region line as a sentence, and look at:
- `work/first_frame.png`: the cover. She smiles, the hook starts below her chin (her framing changes between recordings: 830 in a wide shot, 1060 and 1110 (acne) in close ones), nothing over her mouth.
- `work/preview.png`: booking card at the bottom, captions clear of it and of her face, the food visible.
- `work/name_tag_preview.png`: name tag lower left under the captions.
Fix and plan again. Text is burned in by the render, so every word must be final now.

## 7. Render, one at a time (chat only)
In a pipeline job the session stops after section 6: it writes `decision.json` and `config.json` and ends, and the worker renders, runs the gate and mails the video with a link to the review page (decision D3). In the chat: `render` in the background, poll for `DONE`. Never two renders or a render and whisper at the same time on 2 CPUs (OOM kills ffmpeg without an error). About 10 to 13 min per 2 min video in the cloud workspace.

## 8. Verify the file
- Frames: 0 (cover), just after the intro (banner, captions, name tag), the card, the last second (smiling, no hand to the camera), and 2 s around every join and every kept pause longer than 0.6 s (5 fps strip).
- Loudness `ebur128`: about -14 LUFS (acne: -14.3), with Jure's track from `MAMA_MUSIC` at -24.5 (E16).
- Lip sync: `python3 <editor> sync config.json` (E15) measures voice against source in every kept interval; the median must be within 15 ms. A check on the first interval only is not enough: before E15 the picture lost one frame per cut and the acne video drifted to 560 ms by its end while its first interval looked fine.

## 9. Deliver
- File name from the title in normal Croatian ("Najbolja stvar za srce i krvne žile.mp4"); no `/` (Windows), "1/4" becomes "1 od 4".
- Under 29 MB. In the chat: send the file first, then write it to Jure's folder by its file id (files over about 28 MB fail when written by path). Jure wants all finished videos of a batch also together in one folder (`gotovo`).
- Final message: what was done, which words to check, what was not possible.
- Mom's corrections: in the chat they come as WhatsApp screenshots, every line a required change. In the pipeline she pins them herself on the review page (link in the mail), and the next session reads them in source seconds from `task.md` (`corrections.md`).

## 10. Tools Claude used (Claude's workspace, not the pipeline)
`tools/claude_helpers/` holds the small scripts behind the steps above, kept for reference: chunked analyze (one whisper process per window), `whisper_win.py`, `prompt_test.py` (compare candidate sentences), `assemble_speed.py` (segments with speed and whole parts). The last one is history: the editor's own `assemble` does it (E9, E10) and never speeds up what she says (E49).
