# Building a sped-up source outside the editor

Use when a recipe (or any video) has to lose one to two minutes while every word she says stays
in the video, and the editor's `speedups` field does nothing. The result is one new file in the job
folder (`work/src_fast.mov`) that becomes `config.json`'s `src` with `segments: []`. Everything else
stays the approved style: same cover, banner, notes, card, zoom, music.

Work in the job folder and keep the intermediates there; nothing outside it changes.

## 1. Measure her real speaking time

```
ffmpeg -i src.mp4 -vn -ac 1 -ar 48000 work/src_voice.wav
```

10 ms RMS frames, smooth over 5 frames, `L = percentile(db, 95)` = her loud level. Speech is
`db > L - 16`. On a cooking take 55 to 65 % of the source is silence, and whisper's word spans sum
to far more than the real speech, so energy is the only honest measure of how long the cut can be.

Hysteresis keeps it from fragmenting: fold gaps shorter than 0.22 s into speech, drop speech bursts
shorter than 0.16 s, then merge neighbours of the same kind. Speech runs become 1x pieces.

## 2. Protect every word, not just loud ones

For each word in `work/tr_src.json` whose onset (first 3 frames above `L - 22` inside `[s-0.1, s+0.7]`)
is not already inside a 1x piece, add `[onset-0.06, min(onset+0.5, e+0.06)]` to the 1x list.
Without this her quieter words fall under the threshold, the audio drops them, and the caption still
shows them (19 words in one 7-minute take). One take needs about 19 such islands for roughly 8 s.

Words whose audio is nowhere near whisper's span get pulled to the next 1x piece when you remap
(`assemble.md`). Never delete a word from the middle of a sentence: the caption stops reading as Croatian.

## 3. Gap policy (the part that decides the runtime)

Gaps shorter than 5 s are cut. Gaps of 5 s and longer play at 7x, muted, output capped at 1.8 s each.
That gave 11 process blocks, 15 s of visible action, and 2:57 from 7:24 of source with 157 s of
speech. Faster or looser policies move the total by seconds, not minutes: speech dominates.

Keep the intro at 1x down to her first sentence end (the cover frame lives there) and keep 1.2 s
after her last word at 1x. Set `MIN_PAUSE`/`SPEED`/`CAP` as parameters and print the projected total
before rendering anything; aim for 176 to 179 s so the fade and the last frame stay inside 3:00.

## 4. Assemble frame exact

One ffmpeg with one seeked input per piece is the reliable shape; per-piece files plus a concat
demuxer drift because every AAC file pads its own samples.

```
for each piece i: -ss a -t (b-a) -i src.mp4
  1x:  [i:v]fps=30,trim=end_frame=N,setpts=PTS-STARTPTS[vI]
  Nx:  [i:v]setpts=(PTS-STARTPTS)/N,fps=30,trim=end_frame=N,setpts=PTS-STARTPTS[vI]
[v0][v1]...concat=n=K:v=1:a=0[v]   -c:v libx264 -crf 12 -preset veryfast -pix_fmt yuv420p -r 30
```

`N = round((b-a)/speed*30)` per piece, so both the picture and the plan know the exact duration.
Snap every piece boundary to the quietest envelope point within 60 ms, or the joins click.

## 5. Build the audio in numpy, not in the filter graph

Sped blocks are muted (a 7x kitchen ambience is a hiss), so the audio is just the 1x pieces copied
verbatim and zeros between them:

- extract stereo `work/src_st.wav` (48 kHz, pcm_s16le)
- per piece take `samples[a*48000 : a*48000 + N*1600]`, or `zeros(N*1600)` for a sped block
- write the WAV, then `ffmpeg -i fast_v.mp4 -i fast_a.wav -map 0:v -map 1:a -c:v copy -c:a pcm_s16le -shortest`

Frame count and sample count then match exactly (`1600 = 48000/30`), so captions never drift.

## 6. Remap the timeline yourself

`map_t(t)` walks the piece list: inside a piece return `out_start + (t-a)/speed`, before it the
previous `out_start`. For each word take its onset-corrected start (shift by the measured onset,
clamped to -0.25/+0.85 s), clamp `e` to `s+0.9`, and force monotonic order across the whole film.
Drop only the junk takes (broken call to action, trailing "Mmmmm").

Then the two files the editor actually reads:

- `work/regions.json`: regions must be spans the words fill, because `snap()` rescales the words of
a region linearly onto it. Group words closer than 0.6 s and use `[first.s-0.02, last.e+0.02]`.
One region for the whole video would stretch every caption across the film.
- `config.json`: `segments: []`, `keep_pauses` = `[[region[i].end, region[i+1].start], ...]` for every
pair so the sped gaps are not cut again, `clean_regions: false`, `src: work/src_fast.mov`.
- `notes`: `t` is now in the new source timeline. Map the old estimate through, then anchor each box
to the first word after it and cascade: `t >= previous t + previous dur + 0.25`, with `dur` clamped
between 2.4 s and the room before the next box. Two amounts mentioned 1.5 s apart otherwise overlap.
- `decision.json`: `speedups` = `[[start, end, factor], ...]` for the blocks you created, for the record.

`plan` prints one cut and `zoom toggles 0`; with everything merged into one interval the zoom is a
single slow drift. That is expected and acceptable: the visible process is the point of the job.

## 7. Verify before the expensive pass

- `plan` region lines sentence by sentence: every sentence must read as Croatian and no word may sit
  on the wrong step.
- `work/first_frame.png` and `work/preview.png` by eye, plus the gate's own cover question on the new
  source (`scripts/gate_probe.py cover <job> --src work/src_fast.mov --from 0.8 --to 2.0`).
- One ffmpeg pass over the new source checking that no word's audio landed inside a muted block
  (print the offenders): a word in a muted block is a caption over silence.
