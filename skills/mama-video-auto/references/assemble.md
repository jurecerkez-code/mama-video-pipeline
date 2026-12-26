# Assemble: when `segments` is not empty

Write the pieces into `decision.json` (`segments`, seconds of `src.mp4`, in play order), then run `python3 <editor> assemble . asm decision.json`. Use `asm/src.mov` as `src`, `start` 0 and `end` the length it prints. The transcript, the regions and the pauses follow by themselves; never edit `work/*.json` by hand. Running it again with other pieces is safe: it always starts from the untouched transcript.

| piece | plays |
|---|---|
| `[s, e]` | her talking: the editor shortens the pauses as usual |
| `{"talk": [s, e], "whole": true}` | as recorded, no pause taken out: she pours, stirs or shows while she speaks |
| `{"talk": [s, e], "speed": 4}` | 4 times faster, its sound quiet: work without words. Where she speaks in it the editor goes back to her own pace and says so |
| any of these with `"mute": true` | without its sound (somebody coughs over a shot of the plate); the music goes on |
| `{"talk": [s, e], "insert": {"src": "<absolute path>", "from": 9.0, "to": 13.9}}` | her sound, the picture of another clip (E18). Both spans equally long. `"hflip": false` when that clip is the right way round |

- After it, `t` values (graphics, `keep_pauses`, `drop`) are seconds of `asm/src.mov`: take them from the new `work/tr.json`. Only `notes` may keep seconds of `src.mp4`, as `src_t`.
- A word on the edge of a piece: move the edge 0.3 to 0.5 s when her last word ends just past it, then read the `plan` lines again.
- Look at 1 s of frames before every piece ends: her hand going to the phone hides there. The last piece ends where `task.md` says she finishes.
