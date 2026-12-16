# Editor: mama_video.py

Source: copied verbatim from Jure's `mama-video` skill (version of 2026-11-30). This is the style mom and Jure already approved. The worker (prepare, analyze, candidates, render) and Hermes (assemble, plan) call it as a command line tool; nothing imports it. Decision D3: in a pipeline job Hermes writes `decision.json` and `config.json` and ends, the worker renders, runs the gate and mails; Hermes renders only in a chat run Jure asked for.

## Commands used by the pipeline
| Stage | Command |
|---|---|
| prepare | `python3 mama_video.py join src.mp4 clip1.MP4 clip2.MP4 ...` (add `--hflip` when the recording is mirrored, E14) |
| analyze | `python3 mama_video.py analyze src.mp4` |
| candidates | `python3 mama_video.py candidates config.json` |
| assemble (only if decision has segments) | `python3 mama_video.py assemble <job> <job>/asm '[[s,e],...]'` |
| plan | `python3 mama_video.py plan config.json` |
| render (worker, `stages.render`) | `python3 mama_video.py render config.json` |
| verify (E15) | `python3 mama_video.py sync config.json`: voice against lips over the whole video, median within 15 ms. Run by hand after a chat render; the worker does not run it yet |

All commands run with the job folder as working directory (the editor writes to `./work/`).

`candidates` needs a config with `src`, `start` and `end`: before Hermes starts, the worker writes a provisional `config.json` with `start` 0 and `end` = source duration; Hermes overwrites it with its own.

## Dependencies
- ffmpeg with libx264, libass, ebur128
- Inter fonts (Black, ExtraBold, SemiBold, Bold) shipped in `server/editor/fonts/` (SIL Open Font License, so they may live in the repo); after E7 nothing has to be installed on Windows or Linux
- Python: `numpy scipy pillow faster-whisper`
- Downloaded on first use (pre-fetch at setup so the first job does not wait): Whisper model, OpenCV 4.10 into `~/.cache/cv4`, YuNet face model into `~/.cache/yunet`

## Planned editor changes
Keep output identical except for the change itself. Prove it by rendering golden video 1 before and after.

| Id | Change | Where (current code) |
|---|---|---|
| E1 | `max_mb` config key, default 28.5; pipeline passes `MAX_MAIL_MB` (25 since 7 Dec, before 17) | `render`: `vk = int(min(6000, 28.5e6 * 8 / DUR / 1000 - 160))` |
| E2 | Whisper model, threads and glossary from env `WHISPER_MODEL` (a model name or a folder with a converted CTranslate2 model; default the D12 winner `5roop/whisper-large-v3-ParlaSpeech-HR`, converted to int8 with the large-v3 tokenizer, fallback `large-v3`), with `vad_filter=True`, `condition_on_previous_text=False` and `hallucination_silence_threshold` against invented words in silence, `WHISPER_THREADS` (default 2) and `WHISPER_GLOSSARY` (file with her recurring terms, passed as `initial_prompt` instead of the hard coded line) | `analyze`: `WhisperModel("large-v3", ..., cpu_threads=2)`, `initial_prompt=` |
| E3 | Dropped 7 Dec 2026 (decision D6): mom's titles go in the E13 name tag, never on the cover | |
| E4 | (files written since 5 Dec 2026 for the review page, D16; the gate's use of them is still open) `plan` also writes `work/plan.json` (duration, cut count, card time, intro end, camera noise log) so the worker reads facts instead of parsing stdout, and `work/captions.json` (every caption word as the viewer sees it after the fixes, with its output time), so the gate checks exactly what is on screen and compares the render's duration with the plan within 0.3 s | `plan` |
| E5 | `prefetch` command that downloads all models once; when `WHISPER_MODEL` is a Transformers model (the D12 winner), it converts it to CTranslate2 int8 with `ct2-transformers-converter` (transformers 4.50 or newer) and copies the standard `openai/whisper-large-v3` tokenizer into the folder (FACTS A7); it needs about 16 GB RAM, so a host with less gets the converted folder copied from the build machine instead (HANDOVER, After the prompt) | new |
| E7 | `font()` loads Inter from `server/editor/fonts/` by path, and the captions pass `fontsdir` to ffmpeg's subtitles filter, so no font install and no `fc-match` | `font`, captions |
| E6 | Pocket 3 sources: confirm `join` handles native 1080x1920 HEVC or H.264 without rotation metadata; adjust only if the first real test shows a problem | `join` |
| E8 | Not needed, nothing to build (checked 13 Dec 2026). A fix with an empty `to` already deletes the matched tokens: numpy prints `invalid value encountered in divide` and the empty list comprehension removes them, `plan` does not stop. The acne cut deleted "Hvala što pratite kanal." this way. The skill's workaround (editing `tr.json` by hand) is removed | `Edit.fixed_words` |
| E9 | `assemble` keeps every word: a word goes to the segment that holds its midpoint, else the nearest one, and keeps its real offset inside it (no clamping). The shifted `tr.json` and `regions.json` go straight into the job's `work/`, always shifted from `work/tr_src.json` and `work/regions_src.json`, so running it twice is safe. `clean_regions` handles a source that is already cut to speech instead of failing on an empty array | `assemble`, `Edit.clean_regions` |
| E10 | Built 13 Dec 2026. `speedups` are real: an `assemble` piece is `[s, e]`, `{"talk": [s, e], "speed": 2.5}` or the same with an `insert`. A sped piece plays faster with its sound time-stretched and dropped to 0.4 (measured: -24.1 dB at 1x against -32.1 dB at 2x), its length snaps to whole frames so the concat never drifts, and its words and regions are divided by the factor so the captions follow. The approved jetrica video uses nine pieces at 2x to 5x (`skills/mama-video-auto/references/style-jetrica.md`). Proven by `tests/unit/test_editor_assemble.py` | `assemble` |
| E11 | Built 16 Dec 2026. The zoom pass uses OpenCV (`zoom_frame`), with PIL as the fallback. Measured on a 1080x1920 frame on the cloud workspace: 9.2 ms against 17.7 ms, the same picture (mean difference 0.5 of 255, 99 % of pixels within 2). The final encode stays on `medium` (D21) | `render` |
| E12 | `sheets <video>` writes the start and end contact sheets for any video, so the gate builds them from `out.mp4` instead of judging the raw source | new |
| E13 | Built 10 Dec 2026 (decision D6). Name tag (`NAME_TAG`, lower left, 5 s from the intro end) and booking card (`BOOK_CARD`, from `card_from_word` to the end) drawn as transparent PNG layers and overlaid in the final mix; `plan` puts the card on `preview.png` and writes `work/name_tag_preview.png`. Config: `name_tag` (lines or `false`), `book_card` ([line, button, site]), `card_top` (default 1355; 450 = under the banner, for recipe endings with food at the bottom), `card_style` (`"book"` default, `"text"` = the old ASS site card, anything else = no card), `overlays` (extra PNG layers with `t0` seconds, `"intro"` or `"card"`). Same code renders Jure's videos from 7 Dec on. Golden video 1 before and after: still to render on the build machine; the expected difference is exactly the two layers | `subs`, `render`, `plan`, new `name_tag_png`, `book_card_png` |
| E14 | Built 10 Dec 2026. `join --hflip`: mirrors every clip while joining. The camera recorded all clips of 9 Dec mirrored (the NutricentarZg shirt logo read backwards, talking and overhead alike); audio and timing do not change, so a transcript stays valid | `join` |
| E15 | Built 12 Dec 2026. Lip sync. Jure saw the voice "run away from the lips" on the acne video: `select=between(t,s,e-0.5/FPS)` dropped about one frame per cut while the audio kept its exact length, so the picture ran 0.56 s ahead after 37 cuts; and the voice chain (atrim + afftdn) landed about 50 ms late. Now every cut snaps to the frame grid (`Edit.iv`), the select keeps frames `s*FPS .. e*FPS-1` exactly, and the final mix advances the voice by `voice_advance` (default 0.05 s). New command `sync` measures the finished video per interval against the source (measured on the acne video: from -50 to +560 ms before, -5 to +5 ms after). Golden video 1 before and after: still to render on the build machine; the expected difference is the timing only (no frame drift, voice 50 ms earlier) | `Edit.__init__`, `render`, new `sync` |
| E16 | Built 12 Dec 2026 (Jure). The music bed is a real track he chose, Leva, Eternity by lemonmusicstudio (Pixabay track 149473), at `music_lufs` -24.5 by default (about 10 dB under the voice before ducking; -30.5 was too quiet). He rejected the synthesized groove as muffled, dreamy, goofy and too AI. The file is not in git (public repo, Pixabay license): the pipeline passes its path as `MAMA_MUSIC` from the `.env`, cfg `music_file` overrides it, the synth stays only as the fallback when neither exists. `mix_only: true` re-runs only the final mix from `work/voice.wav` and `work/zoomed.mkv` (about 4 min instead of the full pass) after a music or level change. Golden video 1: the voice and the frames are unchanged by E16, the music bed changes on purpose | `render` (new `mix`), `MUSIC_LUFS` |
| E17 | Built 13 Dec 2026. Whisper holes: after the first pass, every speech region of at least a second that holds almost no words (under 35 % covered) is transcribed again on its own slice, up to 60 s at a time, and the new words are spliced in by their source seconds. The acne clip lost its first 28 s to Whisper, and a job that trusts the transcript then cuts her speech as if it were silence. `holes()` is covered by `tests/unit/test_editor_assemble.py` | `analyze` |
| E18 | Built 13 Dec 2026. Insert clip: a piece takes its picture from another clip (mom's b-roll, mirrored like the talk by default) while the sound keeps playing from the talk, with the transcript and regions of the talk unchanged. A `segs` entry is either `[s, e]` or `{"talk": [s, e], "insert": {"src", "from", "to", "hflip"}}`; the insert span and the talk span must be the same length, and a mismatch is refused with the seconds. Used by the approved srce video: b-roll `VID_20261211_105108` 9.00 to 13.90 over the talk's 10.80 to 15.70 (`skills/mama-video-auto/references/style-srce.md`). Proven by `tests/unit/test_editor_assemble.py`, which plays a red silent insert over a blue talking clip and checks the colour and the volume of each span | `assemble` |
| E19 | Built 15 Dec 2026 (Jure: the videos are too fast and cut things that should stay). A pause keeps the length its place in the sentence asks for: up to 0.70 s after a sentence (`pause_sentence`), 0.90 after a question or a line of 3 words or fewer (`pause_beat`), 0.45 after a comma (`pause_comma`), 0.40 inside a sentence (`pause_inside`). No cut that saves under 0.30 s (`min_cut`). `keep_pauses` still wins. The zoom changes only between sentences, at most every 4 s. Golden video 1: 18 cuts and 87.2 s before, 3 cuts and 93.7 s after. `"pace": "tight"` is the old cut. Proven by `tests/unit/test_editor_pace.py` | `Edit.natural_iv` |
| E20 | Built 15 Dec 2026. A caption does not end on a word that leans on the next one (u, i, na, koja): the word moves to the next caption | `subs` |
| E21 | Built 16 Dec 2026. Mirror check: `mirror.py` reads text in six frames as it is and flipped; `stages.prepare` joins again with `--hflip` only on a clear answer. 4 of 4 right on the raw recordings of golden 1 and 4 and their flipped copies, about 30 s per video | new |
| E22 | Built 16 Dec 2026. Graphics: `graphics` in `config.json`, drawn by `server/graphics/gfx.py` (HyperFrames) as transparent clips and laid over the picture in `mix`; `plan` prints where each one lands or why it is left out | `mix`, `plan` |
| E23 | Not built. Measure her face box before and after every cut, so a reach for the lens inside the video is found in code (was called E19 in Block 2.2) | open |

## Windows (found on the build machine, all fixed)

The approved editor came from a Mac. Four things broke on Windows and each one is a rule now:

| Symptom | Cause | Rule |
|---|---|---|
| `fc-match` not found, no text on the cover | fonts were looked up through fontconfig | `font()` loads `fonts/Inter-<style>.ttf` by path; captions pass `fontsdir` to libass |
| `Unable to parse filterchain` around `fontsdir=C:/...` | a drive colon is both a path and an option separator | escape it twice: `C\\:/path` (two backslashes), see `fontsdir()` |
| `ffmpeg` crashes with no message when drawing timestamps | `os.path.join` put a backslash into `drawtext=fontfile=` | filter paths get forward slashes only, see `work/label.ttf` |
| `Extra data: line 13` while parsing loudnorm | ffmpeg prints stats after the JSON block | `last_json()` takes the last balanced object, never `rindex("{")` |
| pass 1 writes a file called `dev/null` | `/dev/null` is a path on Windows | `os.devnull` |

Also: `PYTHONPATH` on a machine that runs Hermes points at Hermes' own site-packages, which shadow this venv. Run tests with `PYTHONPATH=` (or rely on `tests/conftest.py`), and child processes from `stages.py` get a cleaned environment.

