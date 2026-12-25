# Work log: three videos from folder 10.12 (2026-12-10)

Claude in the chat with Jure, cloud workspace (2 CPUs, 8 GB). Paths like `~/mama/...` are Claude's workspace; the helper scripts are in [`tools/claude_helpers/`](../../../tools/claude_helpers/README.md), the reasoning in [`claude-workflow.md`](../../../skills/mama-video-auto/references/claude-workflow.md).

Every step, what was done and why. Written while working, for the Hermes agent and the pipeline repo.

## 0. Before this batch (2026-12-07 to 2026-12-10)
- Mom asked (WhatsApp + docx) for her name and titles on screen and a "naruči se" button. Jure chose the texts.
- Built both into mama_video.py as defaults: name tag PNG (lower left, 5 s after the intro) and booking card PNG (bottom, from the closing sentence). Why: Jure wants every future video to have them without asking again.
- Tested on a 25 s render before changing the skill. Why: a skill change that breaks render costs a whole 13 min render later.
- Skill updated and saved by Jure; local ~/mama/mama_video.py checked byte for byte against the script in the skill.

## 1. Look at the folder (12:29)
- device_list_dir on `10.12`: three subfolders = three videos.
  - kruh od zobenog brasna: VID_20261209_125121 (237 s, 604 MB), VID_20261209_144712 (30 s), VID_20261209_144907 (1) (21 s)
  - najbolja stvar za srce i krvne zile: VID_20261209_154732 (135 s)
  - pureća jetrica: VID_20261204_104513 (302 s, 768 MB), VID_20261204_121259 (18 s), VID_20261209_143754 (54 s)
- No docx script and no WhatsApp screenshot this time. Why it matters: titles and recipe amounts must come from what she says, or from Jure.

## 2. Getting big files into the workspace
- device_stage_files refuses files over 400 MB ("exceeds the 400MB per-file limit").
- Fix: on Jure's computer (device_bash, ffmpeg exists there) split the two big clips with stream copy, no re-encode: `ffmpeg -i in.mp4 -map 0 -c copy -f segment -segment_time 120 -reset_timestamps 1 out_%d.mp4` into `10.12/_privremeno/`. Why stream copy: fast (seconds), no quality loss. Why a folder inside 10.12: staging only works from connected folders, not from the device scratch space.
- Checked that the parts keep the phone rotation (displaymatrix rotation 90), so they still play upright.
- Staged in batches under 500 MB per call (the per call limit).
- Plan for the parts: treat them as separate clips and put them back together with `mama_video.py join`, not a plain concat. Why: join locks each clip's audio to its own video, a plain concat lets audio drift at every boundary.
- `_privremeno` must be removed at the end (deleting needs Jure's approval on his computer).

## 3. Contact sheets of every clip (before any editing)
- One frame every 2 s (1 per s for short clips), tiled 15x5. Why: shows in one picture what each clip is (talking, overhead cooking, eating), where she starts and stops the camera, and the order.
- Found:
  - Kruh: 144712 = talking intro at the kitchen table; 125121 = overhead, whole process (grinding seeds, flour, salt, oil, water, mixing, covering, mould, smoothing, seeds on top); 144907 (1) = closing with sliced bread, she tastes it.
  - Srce: one talking clip, she shows a bottle and a spoon in the first 30 s.
  - Jetrica: 143754 (Dec 9) = talking intro recorded LAST; 104513 (Dec 4) = overhead: oil, onion, cutting livers, frying, spices, water, stick mixer, then the bowl with a mint leaf held at the table; 121259 = spreading the pate on crackers.
- Order per video = intro first (carries the smiling cover frame), process in recording order, closing last. Same rule as earlier recipe videos.

## 4. Mirror check
- Zoomed into the shirt logo in every clip: "NutricentarZg" reads backwards in ALL clips (talking and overhead). The camera records mirrored.
- Decision: flip every clip horizontally (hflip) while joining. Why: the brand logo must read correctly; the earlier lentil video was flipped the same way and Jure approved. Flipping does not change audio or timing, so the transcript stays valid if Jure says no and we join again without the flip.
- Tool: ~/mama/join_flip.py = mama_video.join plus hflip (same audio lock per clip).

## 5. Join + analyze, one video after another in one background script
- srce (1 clip), kruh (4 parts), jetrica (5 parts). Why sequential: 2 CPUs, whisper and ffmpeg together get OOM killed.
- srce: joined (flipped) and transcribed fine (135 s).
- kruh: whisper on the whole 288 s file was OOM killed (8 GB box; 135 to 151 s files were fine before).
  Fix: ~/mama/analyze_chunked.py = same outputs as `analyze`, but whisper runs on windows of at most 70 s cut in the middle of
  silences, then word times are shifted back. Why cut in silences: a window edge inside a word loses or doubles that word.
  Rule for the skill: sources longer than about 4 min must use chunked analyze.
- jetrica (374 s): the chunked analyze was ALSO OOM killed after about 170 s of audio, i.e. whisper memory grows from window to
  window inside one process. Fix: every window runs in its own process (~/mama/whisper_win.py), the whole file is loudnormed once
  to work/norm.f32 and each window reads its slice; finished windows are saved as work/win_i.json so a rerun skips them.
  Also no_repeat_ngram_size=4 against loops like "ću ću ću ću".
- Whisper on overhead b-roll hallucinates YouTube phrases in near silence: "Hvala što pratite kanal", "Pogledajte naš kanal".
  These are never real; each must be checked against the audio and dropped.
- New tool for recipe videos: ~/mama/assemble_speed.py = assemble with per segment speed (b-roll 2x or 3x, quiet audio) and
  "whole" segments (one region, so the silence cutter keeps footage that was chosen on purpose).

## 6. Report to Jure and questions (one message + one AskUserQuestion)
- Report per video: clips, order, what she says, fixes, problems (mirroring, big files, missing baking numbers).
- Answers: Srce = "NAJBOLJA STVAR ZA SRCE I KRVNE ŽILE" / "Žlica maslinovog ulja natašte"; Kruh = "KRUH BEZ GLUTENA I KVASCA" /
  "Od zobenog brašna i sjemenki"; Jetrica = "SUPLEMENT BROJ 1" / "Domaća pašteta od pureće jetrice".
- Kruh baking temperature and time: Jure asks mom. So: render srce and jetrica first, kruh last.
- Mistake made: typed "usporim" (slow down) instead of "ubrzam" (speed up) in the report; corrected in the question title.
  Lesson: reread the report before sending.

## 7. Srce: check uncertain words
- Whisper in a window run showed an extra word missing from the full transcript: at 61.9 s she says "Smanjenje..." then stops for
  5.5 s and restarts the sentence (a false start). Cut it out with `assemble` [[0.2, 61.6], [68.3, 132.85]] (cuts in silence).
  Why not leave it to the silence cutter: a 1.15 s wordless region is kept by clean_regions (it only drops < 1 s).
- "On loše djeluje na krvni život": compared prompts by avg_logprob: "krvni život" -0.140, "krvni sustav" -0.139, "krvne žile"
  -0.146, "krvožilni sustav" -0.178. Nonsense as heard, so the caption says "krvne žile" and Jure gets it on the check list.
- Fixes: antijoksidans > antioksidans, krni > krvni, "Vitamine je recimo" > "Vitamin E je, recimo,", ujutru > ujutro (standard
  spelling), hemeroide > hemoroide, plus commas so captions break at the right place.
- keep_pauses: the drinking of the oil spoon (14.24 to 23.13, two entries because a swallow sound in the middle is its own region)
  and the beat after "Pecka u grlu." Lesson: a keep_pauses entry must start at the END of the previous kept region and end at the
  START of the next one; one big span over several small regions does not work (checked with Edit(cfg).iv).
- First frame: hook at y 1000 touched her chin, moved to 1060. Long banner title wraps to two lines; still clear of the subtitle.
- Render started 13:55.

## 8. Kruh: recipe docx arrived from Jure (mom's recipe)
- Amounts: 250 g zobenog brašna, 100 g mljevenih sjemenki suncokreta, 2 žlice mljevenog lana, 2 žlice psiliuma, pola žličice
  sode bikarbone + 1 žlica jabučnog octa, 1 ravna žličica soli, 250 ml mlake vode, 2 žlice maslinovog ulja; 180 °C, 40 do 45 min;
  cool at least 1 h before slicing.
- Use: orange notes for amounts she does not say, and the baking note at "Idemo na pečenje".
- Srce rendered (1:45, 28.2 MB). Verified: frame 0 = cover (smile, hook under chin), name tag at 5.5 s, drink kept, card from
  "Uglavnom", last frame smiling before she reaches for the camera, assemble cut at 51 s output is a clean jump cut,
  loudness -14.2 LUFS, lip sync -30 ms inside the first uncut interval (one frame is 33 ms).

## 9. Jetrica: recipe docx arrived
- 300 do 400 g pureće jetrice (organski uzgoj), 1 luk, 2 do 3 češnjaka, 2 žlice maslinova ulja, začini: sol, crvena dimljena
  paprika, kurkuma, papar. Amounts she does not say become orange notes at the matching step.
- Srce delivered (SendUserFile, then device_commit_files with the fileUuid into its folder).

## 10. Re-transcribe the recipe narration (kruh, jetrica)
- Overhead narration is quiet and far from the mic; the full transcript has many low confidence words and invented phrases.
- Re-run whisper on 15 to 25 s windows WITHOUT loudnorm (work/raw.f32), each window its own process (whisper_win.py with an
  audio file argument and an empty prompt). Why without loudnorm: loudnorm lifts the noise floor of b-roll and whisper then
  invents text; why no prompt first: a prompt pushes words toward the prompt.
- Start frames chosen from face crops: kruh 3.1 s (soft smile, eyes open), jetrica 2.2 s.
- Prompt tests (~/mama/prompt_test.py: same window, several candidate sentences, compare avg_logprob):
  - kruh water: no sentence wins clearly ("1 žlicu vode" / "šalicu vode"); best decode "Jednu žlicu jabučnog octa i vodu." So the
    caption says "i vodu" and the recipe amount "250 ml mlake vode" goes in an orange note.
  - kruh "Idemo na pečenje." confirmed (-0.34 unprompted vs -0.42 for "I ide na pečenje."). Note: mom corrected "idemo" in the pizza
    video, but here she really says "Idemo"; captions follow her words.
  - kruh 238 s and jetrica 154 s "Uvijek će se uvijek učiniti" = invented from spoon or knife noise; dropped (those parts are sped).
  - jetrica "na druće ulje" = "Na vruće ulje dodamo luk" (meaning from the picture: hot oil); spices: "Zatim dodajemo naše začine,
    crvena paprika, dimljena paprika," and "malo kurkume, papra,"; "od jezik" = "pod jezik"; "purače" = "pureće".
- Jure (14:17): put all 3 finished videos into one folder 'gotovo' at the end.

## 11. Kruh and jetrica edit (assemble_speed)
- Segment lists in ~/mama/d10/segs.py (source seconds, speed, whole). Logic per segment:
  - talking intro: speed 1, energy regions (pauses get cut as usual);
  - overhead parts where she speaks: speed 1, whole (keep the natural pauses while she pours or adds things, mom's wish);
  - overhead parts without words: 3x to 5x (5x for long frying or cutting), long repetitive stretches dropped;
  - closing: speed 1, whole (eating is the payoff, no cuts).
- Jetrica order changed at the end: "Evo ga, gotova je..." (bowl) > spreading on crackers (2x) > "Namažite na svoj neki kruh..."
  (bowl). Why: the booking card sits at the bottom; over the cracker plate it would hide the food, over the bowl shot it covers
  only the table.
- Kruh closing: plate is at waist height, so the card starts late, at "Probat" (while she eats).
- Notes (orange, under the banner) from mom's recipe docx, only for amounts she does not say and only over overhead shots
  (in the wide talking shots the note line would cross her face).
- Bug found in plan output: with one region per whole segment, snap() stretched the words over the whole segment (captions up
  to 10 s late in the closing). Fix in assemble_speed: whole segments keep their energy regions and write every gap inside them
  to keep_pauses.json. Also moved four segment ends by 0.4 to 0.5 s where a last word ("pečenje.", "tako.", "sitno.",
  "miksanje.") fell just past the boundary and was lost; and re-timed "Dobro sve izmiješati i" (whisper had stretched it).
- Jetrica: the booking card at the bottom hid the bowl in the last shot, so for this video the card is drawn at y 450 (under the
  banner, over her shirt; no face in that shot). Generated with book_card_png(top=450) and added as an overlay layer
  (card_style "none"); later built into the editor as config `card_top`.
- Jetrica rendered (2:31, 28.3 MB). Verified: cover, name tag, the four notes sit on their steps (oil, onion, garlic, liver),
  spreading shot, card at the top over the bowl shot, -14.2 LUFS, lip sync -30 ms.
- Repo work started while renders ran (see section 12).
- Kruh rendered (2:50, 28.2 MB). Verified: cover, name tag, the five notes on their steps (flour and sunflower seeds, flax,
  psyllium, water, baking 180 °C 40 to 45 min + cool 1 h), "Idemo na pečenje", tasting, card from "Probat" over the plate while
  she eats, -14.5 LUFS, lip sync checked inside the first uncut interval.

## 12. Delivery
- Each video: SendUserFile, then device_commit_files by fileUuid into its own subfolder AND into `10.12/gotovo` (Jure asked
  at 14:17 for all three in one folder). File names from the titles: "Najbolja stvar za srce i krvne žile.mp4",
  "Suplement broj 1 pašteta od pureće jetrice.mp4", "Kruh bez glutena i kvasca.mp4".
- Left on Jure's computer: `10.12/_privremeno` (the split parts of the two big clips, about 1.3 GB). Deleting needs his
  approval on the computer.

## 13. Repo update (jurecerkez-code/mama-video-pipeline), what and why
- Rules first: AGENTS.md says the editor changes only through listed editor changes (E-numbers) with a golden render as proof,
  the Hermes skill lives in `skills/mama-video-auto/` (never edit the profile copy), no dashes in docs, tests must pass.
- Decision D6 closed: name tag after the intro + booking card at the end on every video (single, series part, recipe),
  nothing on the cover. README, PRD, ROADMAP, IMPLEMENTATION_PLAN and the look scenario in features/04_edit.feature follow it.
- Editor E13 (name tag + booking card + `card_top` + `overlays`) and E14 (`join --hflip`) built in `server/editor/mama_video.py`
  with the same code that rendered today's videos; unit test `tests/unit/test_editor_overlays.py` checks the layers' places.
  The golden render before and after is left for the build machine (no golden footage in the cloud workspace).
- Hermes skill: the two layers, card placement over food, and a "Lessons from Claude's edits" section (mirroring, transcript
  holes, invented phrases, uncertain words by log probability, her words over grammar, exact keep_pauses, false starts,
  segment edges, notes only without her face, recipe documents arriving late, recipe length).
- New: `skills/mama-video-auto/references/claude-workflow.md` (Claude's whole workflow and the reasons),
  `docs/worklogs/2026-12-10_claude_three_videos.md` (this log), `docs/claude/mama-video-SKILL.md` (Claude's skill as saved),
  `tools/claude_helpers/` (the helper scripts of this batch).

## 14. Mom's feedback on "Suplement broj 1" (WhatsApp, 16:47)
1. "Vidi se gdje gasim kameru, taj dio ranije izrezati." Checked every segment end at 2 to 10 fps: the intro end, the start
   of the overhead clip and the final bowl shot are clean; at the end of the cracker spreading clip she puts the cracker down
   and reaches for the camera (from about 370.6 s, and at 2x it reads as a quick grab). Spreading now ends at 368.9 s, while she
   holds the cracker up.
2. "Prebacimo u duboku posudu... tu odmah rezati da se ne vidi tava koju ispraznim do kraja." Dropped the sped pan emptying
   (295.9 to 306.3) and the next step starts on the empty jug (305.6) right before "Dodamo malo vode".
   Checked the word end by decoding the window cut at 295.45 / 295.75 / 296.3 s: only 296.3 gives the full "miksanje.", so the
   segment ends at 296.25. (The first version ended at 295.9 and clipped the end of the word.)
- Lesson: camera handling also hides at the END of the last clip of a sequence and inside a sped part (2x makes a reach look
  like a grab); check every segment end, not only clip joins in talking videos.
- Re-rendered (2:28, 28.3 MB, -14.2 LUFS); verified the jump from 'miksanje.' to the empty jug and the new end of the spreading shot; replaced the file in 'pureća jetrica' and 'gotovo'.
