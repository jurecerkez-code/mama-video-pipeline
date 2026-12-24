# Series (kind `series`)

Everything in SKILL.md holds for every part.

- The task gives the series name, the number of parts N and the scripts: one per part (some or all may be empty), or, when `scripts_combined` is true, one text holding all parts. Split a combined text into parts first (headings like "Dio 1" or "1.", or where the topic changes), then match each part's text to the clips by the transcript. If the texts and the recording do not line up into N parts, hold and say what you found.
- The clips are usually consecutive paragraphs recorded in order, not retakes: join them in recording order.
- Assign the clips to parts. With scripts: match each clip's transcript to the part scripts. Without: split where the topic changes in the transcript and where the pause between recordings is longer. Parts keep recording order. If you cannot find N parts that make sense, hold and say what you found.
- Each part is its own video: its own smiling start frame, hook, banner, name tag and booking card, and `series_label` like "PROBAVA 2/4" (uppercase name, part, total). On the cover, add an intro tag with the same text above the hook: `{"text": "PROBAVA 2/4", "x": 540, "y": <intro_y minus 110>, "color": "black", "size": 40}`.
- Banner titles wrap above about 900 px at 58 px Inter ExtraBold: for long titles set `title_size` 53 to 55.
- A part whose script lines are missing from the recording: never invent the missing text; hold and list, per part, which sentences are missing.
- One `decision_<n>.json` and one `config_<n>.json` per part, `out` is `"out_<n>.mp4"`, `series` in the config is the `series_label`. The gate checks every part and the series is sent only when all parts pass.
