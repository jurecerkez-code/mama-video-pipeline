# Style: breathing

Measured on the approved acne video (147.15 s raw, 118.40 s finished, 12 Dec 2026). Editor settings that produced it: `pre` 0.08, `post` 0.15, merge gap 0.12, cuts snapped to the 30 fps frame grid (E15).

## Rules

| Gap in the source | Left in the video | Rule |
|---|---|---|
| between two speech regions, 0.35 s or shorter | the whole gap | regions merge when the padded gap is under 0.12 s (0.35 = 0.08 + 0.15 + 0.12) |
| between two speech regions, longer than 0.35 s | 0.23 s (0.08 after her last sound + 0.15 before the next); 0.20 to 0.25 s after frame snapping | silence cutter |
| pause before a punchline (a one word answer to her own question) | the whole pause | `keep_pauses` [end of previous region, start of next] |
| from the first frame to her first word | 0.66 s | cover frame lead in (`style-cover.md`) |
| after her last word | 1.01 s, of which the last 0.30 s fade out | end before she moves to the phone |
| after her last word, if she reaches for the phone sooner | end 0.30 s before the reach begins | never show the reach |

## The 43 pauses of the acne cut

| Kind | Count | Source mean | Source median | Source max | Video mean | Video median | Video min to max |
|---|---|---|---|---|---|---|---|
| Between sentences | 22 | 1.06 s | 0.99 s | 2.15 s | 0.25 s | 0.23 s | 0.21 to 0.63 s |
| Inside a sentence (breath, comma) | 21 | 0.50 s | 0.43 s | 1.09 s | 0.24 s | 0.23 s | 0.20 to 0.33 s |

The one long pause in the video is 0.63 s at output 2.59, before "Akne." (source 4.59 to 5.22). Every other pause is 0.20 to 0.33 s.

| Measure | Value |
|---|---|
| Speech regions total (source) | 106.16 s |
| Silence left in the video | 12.24 s (10.3 % of 118.40 s), including the 0.66 s lead in and 1.01 s tail |
| Silence removed | 28.75 s (2.00 head, 3.35 tail, 23.40 from pauses) |
| Words in the video | 259 |
| Words per second, whole video | 2.19 (259 / 118.40) |
| Words per second, speech regions only | 2.44 (259 / 106.16) |

Compare with `golden-set.md`: the srce reference runs at 1.81 words per second, this one at 2.19; both are approved talking heads. With a reference of the same topic, match its words per second within 5 percent; without one, stay inside 1.81 to 2.19, the two measured values.
