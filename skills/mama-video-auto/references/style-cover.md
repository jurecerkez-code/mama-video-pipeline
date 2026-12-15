# Style: cover (first frame)

Measured on the approved acne video (`VID_20261212_152323.mp4`, 12 Dec 2026). The first frame is the cover; there is no separate cover image.

## Chosen frame

Source second **2.00** (frame 60 at 30 fps). Her first word starts at 2.66, so the cover holds 0.66 s before she speaks. Hook overlay top at y 1110 (her chin is at about y 1080 in the 1080x1920 output).

## Neighbours, by looking at face crops

| Source s | Eyes | Mouth | Head | Verdict |
|---|---|---|---|---|
| 0.00 | open | closed | | her hand from tapping record is in the frame: reject |
| 0.40 | toward the lens | closed, slight smile | tilted | reject: no teeth smile, framing still settling |
| 0.80 | slightly off the lens | closed smile | tilted | reject |
| 1.20 | up and to the side | open, smile | tilted | reject: eyes off the lens |
| 1.60 | on the lens | teeth smile | straight | acceptable |
| 1.80 | on the lens | teeth smile | straight | acceptable |
| **2.00** | **on the lens** | **teeth smile** | **straight** | **chosen: as good as 1.6 to 2.2 and the shortest wait to her first word** |
| 2.20 | on the lens | smile, slightly smaller | straight | acceptable |
| 2.40 | closing (blink) | smile | straight | reject: blink |
| 2.60 | on the lens | lips rounding for speech | straight | reject: mouth already forms the first word (2.66) |
| 3.00 | on the lens | talking | straight | reject |

## Rule

| Step | Threshold |
|---|---|
| Window | from the first frame without her hand or arm to 0.1 s before her first word |
| Candidates | frames every 0.2 s in the window; crop the face |
| Reject | eyes not on the lens, a blink within 0.2 s, mouth closed (no teeth), mouth forming a word, head tilted more than the rest of the window |
| Pick | among the accepted frames, the latest one that leaves 0.5 to 0.8 s before the first word (acne: 0.66 s) |
| Keep the lead in | `start` = that second; the gap to the first word is not cut because `iv[0]` starts at `start` |
