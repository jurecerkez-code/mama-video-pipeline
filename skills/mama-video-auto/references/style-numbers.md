# Style: numbers of the approved acne video

Raw clip `VID_20261212_152323.mp4`, finished "Akne: Što mlade tjera u očaj?", edited 12 Dec 2026, approved by Jure. Use these as the target when the same clip comes in, and as the measuring tape for any talking head.

## Length

| Measure | Value |
|---|---|
| Raw clip | 147.15 s |
| Finished video | 118.40 s (3552 frames at 30 fps) |
| Kept | 80.5 % |
| Kept intervals / cuts | 37 / 36 |
| Removed | 28.75 s: 2.00 head, 3.35 tail, 23.40 from 43 pauses |
| Speech regions (source) | 106.16 s |

## Words

| Count | Words | How it was counted |
|---|---|---|
| Reference (the finished video), Whisper large-v3 on the mp4 | 255 (256 tokens with `%`) | three raw windows 0 to 43.15, 43.15 to 79.12, 79.12 to 118.40 s, no prompt, no loudnorm: what you get when you transcribe the reference yourself |
| Raw clip, Whisper, before fixes, phantom removed | 255 | `work/tr.json` after the opening repair |
| Captions of the finished video, after fixes | 259 (260 tokens) | 4 more: "u" in "tjera u očaj", "i inzulinu sličnog" for "Izulin sličan", "od akni" for "odakri", "poslat ću" for "poslaću" |
| Sentences | 24 kept, 0 cut | `style-sentences.md` |

When you compare your out.mp4 with this reference by transcript, compare Whisper with Whisper (255): the 259 includes fixes Whisper does not hear.

## Pace

| Measure | Value |
|---|---|
| Words per second, whole video | 2.19 (259 / 118.40) |
| Words per second, Whisper count | 2.15 (255 / 118.40) |
| Words per second, speech regions only | 2.44 |
| Silence left | 12.24 s, 10.3 % of the video |
| Pauses in the video | 42 of 43 between 0.20 and 0.33 s; one of 0.63 s before "Akne." |

## Timeline of the overlays (output seconds)

| Element | From | To | Length |
|---|---|---|---|
| Intro (hook on the cover) | 0.00 | 3.96 | 3.96 s |
| Banner and captions | 3.81 | 118.40 | to the end |
| Name tag | 3.96 | 8.96 | 5.00 s |
| Booking card | 105.09 | 118.40 | 13.31 s |
| Fade out | 118.10 | 118.40 | 0.30 s |

## Audio

| Measure | Value |
|---|---|
| Voice | -14 LUFS target, two pass loudnorm; finished file measures -14.3 LUFS integrated |
| Music | Leva, Eternity (`MAMA_MUSIC`, E16), `music_lufs` -24.5, ducked under the voice |
| Lip sync | `sync` median 0 ms, every interval within 5 ms (E15) |
