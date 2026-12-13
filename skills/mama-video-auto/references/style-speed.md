# Style: speed

Measured on the approved acne video (talking head, one take, 147.15 s raw, 118.40 s finished, 12 Dec 2026).

## Rules

| Footage | Speed | Applied on acne |
|---|---|---|
| She talks into the camera (talking head) | 1.0x, always, including every pause | all 118.40 s |
| Silence between her sentences in a talking head | not sped up: shortened by the silence cutter (`style-breathing.md`) | 43 pauses, 0.22 to 2.15 s in the source |
| Wordless work in a recipe (hands mixing, slicing, taking out of the mould) | 3x to 5x, muted to volume 0.2 to 0.6, one region per sped segment | none in this job |
| Long repeated work (frying, cutting the same thing) | drop after the first 3 to 5 s at speed | none in this job |
| Walking in or out of frame, reaching for the camera | cut, not sped | 0.00 to 2.00 and 143.80 to 147.15 |
| Eating or tasting at the end of a recipe | 1.0x, whole | none in this job |

## Not sped up although silent

| Source span | Length | Why it stayed 1.0x |
|---|---|---|
| 2.00 to 2.66 | 0.66 s | cover frame and lead in before her first word (`style-cover.md`) |
| 4.59 to 5.22 | 0.63 s | pause before the punchline "Akne.", kept whole by `keep_pauses` |
| 142.79 to 143.80 | 1.01 s | air after her last word, she smiles at the lens; the 0.3 s fade sits inside it |
| every other pause | 0.20 to 0.33 s left | the cutter keeps 0.08 s before and 0.15 s after speech; a talking head pause is shortened, never sped |

Speeding up a talking head changes her voice pitch and lip motion; the silence cutter is the only tool for its pauses.
