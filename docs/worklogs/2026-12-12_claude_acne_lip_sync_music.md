# Work log: acne video, lip sync fix and music (2026-12-12)

Claude in the chat with Jure, cloud workspace (2 CPUs, 8 GB). One clip, `VID_20261212_152323.mp4` (147 s, 1920x1080 with rotation 90, one talking shot, no props). Result: "Akne: Što mlade tjera u očaj?", 1:58.

Every step, what was done and why.

## 1. Analyze
- 1 fps contact sheet of the whole clip: one take, she leans in around 2:11, reaches for the phone at 2:25. No shirt logo, so the mirror check had nothing to read.
- `analyze` (large-v3): the transcript started at 28.6 s. Whisper had skipped the first 28 s with no error, the same failure as on 10 Dec. Re-transcribed 2.0 to 31.3 s in three windows of 8 to 11 s without loudnorm and merged them into `work/tr.json`.
- Uncertain words: compared candidate phrasings as `initial_prompt` by `avg_logprob` on raw windows of 8 s or more. Clear wins: "lojnih žlijezda", "ne mogu van", "lučenje inzulina i inzulinu sličnog hormona rasta" (-0.026 against -0.084 unprompted), "od akni". Ties (listed for mom): "tjera (u) očaj", "stvara se akne/akna", "završaju/završe". Unprompted won for "toksicirati", so it stays as she said it.
- Cover: face crops at 0.8, 1.2, 1.6, 2.0, 2.3 and 2.55 s; 2.0 s has eyes on the camera and a smile. Kept the pause before the punchline "Akne." (`keep_pauses` [4.59, 5.22]).
- Jure picked the hook "ŠTO MLADE TJERA U OČAJ?" and the card from "Prije spavanja".

## 2. First render and Jure's feedback: "njen glas malo bježi s usana"
- A lip sync check at the start only (first interval) said 30 ms, so the first delivery went out. That check could not see drift.
- Measured every kept interval: the audio offset against the source was a constant -80 to -90 ms in the decoded PCM (that includes the source's audio `start_time` of 0.036 s), but the video drifted: computed from the select bounds, the picture was 0 ms ahead at the start and 560 ms ahead at the end.
- Cause 1, the video: `select=between(t,s,e-0.5/FPS)` on a 30 fps grid keeps `floor((e-0.5/FPS)*FPS) - ceil(s*FPS) + 1` frames, about one frame fewer than `(e-s)*FPS` for every cut, while `atrim` keeps the exact audio. 37 cuts lost 17 frames (117.9 s of video, 118.46 s of audio).
- Fix (editor E15): snap every interval of `Edit.iv` to the frame grid; select frames `s*FPS .. e*FPS-1` with bounds `s - 0.25/FPS` and `e - 0.75/FPS`. Frames and audio now have the same length by construction (118.40 s both).
- Cause 2, the voice: measured with the source padded to its own timestamps (`aresample=async=1:first_pts=0`) and a 5 ms envelope, the output voice was 50 ms late in every interval; `work/voice.wav` alone already was 45 ms late, so it comes from the voice chain (atrim + afftdn), not from the AAC encode.
- Fix: the final mix trims `voice_advance` (0.05 s) off the start of the voice. Measured after: every interval within -5 to +5 ms, median 0 ms. Video frames checked with a motion energy correlation against the source mapping: offset 0 frames (one window 1, at the noise level of that method).
- New command `sync` prints these per interval offsets and the median, so the check covers the whole video.

## 3. Music: four rounds
- Jure wanted music that is "more CTA, still elegant, soft and kind". Round 1, a new synthesized bed (electric piano, bells, long reverb): "mutavo, dreamy, previše goofy". Round 2, clear piano ostinato, strings, claps, short room: "previše AI".
- Conclusion: synthesized music will keep sounding synthetic. Asked Jure for a real track; he sent "Leva, Eternity" by lemonmusicstudio (Pixabay track 149473, 145 s, longer than the video, so no loop needed).
- Level: the old -30.5 LUFS for the bed was too quiet ("glazba se slabo čuje, ne smije overpowerati ali se mora čuti"). Set -24.5 (about 10 dB under the -14 LUFS voice before ducking). Total stays -14.3 LUFS.
- Jure: use this track every time, he will not send it again. Claude's skill now bundles it (`assets/leva-eternity.mp3`) and the editor uses it by default (E16). In this public repo the file is not committed (Pixabay license allows use in videos, not redistribution of the file); the pipeline gets its path from `MAMA_MUSIC`.

## 4. Workspace restart
- The cloud environment restarted during a render and every background job died; `work/zoomed.mkv` was half written. Deleted it and rendered again. For music and level changes after that, only the final mix was re-run (`mix_only`, about 4 min instead of about 15).

## Mistakes and lessons
- A lip sync check on the first interval only is not a check: drift grows with every cut. Measure every interval (`sync`).
- Do not iterate on synthesized music with Jure: ask for a real track at once.
- Keep the music audible: -24.5 LUFS for the bed.
