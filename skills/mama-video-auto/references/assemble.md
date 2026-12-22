# Assemble: when `segments` is not empty

Run `python3 <editor> assemble . asm '<segments>'`, then use `asm/src.mov` with `start` 0.
- `assemble` writes the shifted transcript to `asm/work/*.json`, but every later command reads `work/*.json` in the job folder. Copy `asm/work/tr.json` and `asm/work/regions.json` over `work/` (keep the analyse output as `work/tr_src.json` first) or the cuts land 10 to 15 s off.
- Never run `assemble` twice without restoring the untouched transcript: the second run shifts an already shifted transcript and every word slides again.
- The editor's own shift keeps a word only when its midpoint falls inside a segment, so phrase-opening words vanish and words from dropped clips come back through the nearest segment. Rebuild `work/tr.json` yourself: assign every word to the segment that contains its midpoint, else the nearest one, keep its real offset inside that segment (`base + w.s - seg.s`) and do not clamp it to the segment edges, because clamping collapses the spacing and the captions stop following her voice. Skip the words of clips you dropped and skip noise segments shorter than 0.8 s. Then check the `plan` region lines sentence by sentence.
- A pre-cut source (segments made only of speech) makes `clean_regions` divide by an empty array; set `"clean_regions": false` in `config.json` when the segments already dropped the silences.
- A word near an edge: extend the edge 0.3 to 0.5 s when her last word ends just past it, then read the plan lines again.
- Look at 1 s of frames before every segment end: her hand going to the phone hides there.

**Insert (E18).** A cut piece may take its picture from another clip while her sound keeps playing: `{"talk": [10.80, 15.70], "insert": {"src": "<absolute path to the b-roll>", "from": 9.00, "to": 13.90}}`. The two spans must be the same length, the b-roll is mirrored by default (the camera records mirrored), and the transcript follows the talk. The approved srce video does exactly this.
