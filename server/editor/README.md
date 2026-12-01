# Editor: mama_video.py

Source: copied verbatim from Jure's `mama-video` skill (version of 2026-11-30). This is the style mom and Jure already approved. The worker (prepare, analyze, candidates) and Hermes (assemble, plan, render) call it as a command line tool; nothing imports it.

## Commands used by the pipeline
| Stage | Command |
|---|---|
| prepare | `python3 mama_video.py join src.mp4 clip1.MP4 clip2.MP4 ...` |
| analyze | `python3 mama_video.py analyze src.mp4` |
| candidates | `python3 mama_video.py candidates config.json` |
| assemble (only if decision has segments) | `python3 mama_video.py assemble <job> <job>/asm '[[s,e],...]'` |
| plan | `python3 mama_video.py plan config.json` |
| render | `python3 mama_video.py render config.json` |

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
| E1 | `max_mb` config key, default 28.5; pipeline passes `MAX_MAIL_MB` (17) | `render`: `vk = int(min(6000, 28.5e6 * 8 / DUR / 1000 - 160))` |
| E2 | Whisper model, threads and glossary from env `WHISPER_MODEL` (a model name or a folder with a converted CTranslate2 model; default the D12 winner `5roop/whisper-large-v3-ParlaSpeech-HR`, converted to int8 with the large-v3 tokenizer, fallback `large-v3`), with `vad_filter=True`, `condition_on_previous_text=False` and `hallucination_silence_threshold` against invented words in silence, `WHISPER_THREADS` (default 2) and `WHISPER_GLOSSARY` (file with her recurring terms, passed as `initial_prompt` instead of the hard coded line) | `analyze`: `WhisperModel("large-v3", ..., cpu_threads=2)`, `initial_prompt=` |
| E3 | `intro.credentials`: small white line under the green subtitle pill on the cover; nothing drawn when empty | `intro_png` |
| E4 | `plan` also writes `work/plan.json` (duration, cut count, card time, intro end, camera noise log) so the worker reads facts instead of parsing stdout | `plan` |
| E5 | `prefetch` command that downloads all models once; when `WHISPER_MODEL` is a Transformers model (the D12 winner), it converts it to CTranslate2 int8 with `ct2-transformers-converter` (transformers 4.50 or newer) and copies the standard `openai/whisper-large-v3` tokenizer into the folder (FACTS A7); it needs about 16 GB RAM, so a host with less gets the converted folder copied from the build machine instead (HANDOVER, After the prompt) | new |
| E7 | `font()` loads Inter from `server/editor/fonts/` by path, and the captions pass `fontsdir` to ffmpeg's subtitles filter, so no font install and no `fc-match` | `font`, captions |
| E6 | Pocket 3 sources: confirm `join` handles native 1080x1920 HEVC or H.264 without rotation metadata; adjust only if the first real test shows a problem | `join` |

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

