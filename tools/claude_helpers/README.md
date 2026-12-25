# Claude's helper scripts (reference)

Small scripts Claude wrote in its own workspace while editing mom's videos in the chat with Jure (Dec 2026). They import the editor as `~/mama/mama_video.py` (Claude copies `server/editor/` and these scripts to `~/mama` at the start of every chat), so they are not wired into the pipeline. Why each one exists: `skills/mama-video-auto/references/claude-workflow.md`.

| Script | What | Why |
|---|---|---|
| `analyze_chunked.py <src> [max window s]` | `analyze` with whisper in windows of at most 70 s cut in silences, one process per window, resumable (`work/win_i.json`) | large-v3 on the whole file is OOM killed above about 4 min of audio on 8 GB, even window by window inside one process |
| `whisper_win.py <a> <b> <out.json> [audio.f32] [prompt]` | one window in its own process; `work/raw.f32` = audio without loudnorm for re-checks | memory is freed after each window; loudnorm makes whisper invent text in b-roll |
| `prompt_test.py <audio.f32> <a> <b> "<sentence>" ...` | prints `avg_logprob` and the decode for no prompt and for each candidate sentence | the higher log probability decides an uncertain word |
| `assemble_speed.py <base> <out> '[[s, e, speed, whole], ...]'` | `assemble` with a speed per segment (b-roll 3x to 5x, quiet audio) and whole segments; writes `keep_pauses.json` | recipe videos keep every word at 1x and the visible steps sped up; whole segments keep their energy regions so captions do not stretch |

The joins with mirroring became editor change E14 (`join --hflip`), the name tag and booking card E13.
