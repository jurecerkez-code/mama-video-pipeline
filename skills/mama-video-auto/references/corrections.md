# Corrections (a new version)

When `task.md` has a section "Jure's corrections for version vN", someone watched the previous version on the review page and pinned comments to its timeline (decision D16): Jure, or mom through the link at the end of every video mail. This is a repair, not a new edit:
1. Start from the current `config.json` and `decision.json`: they made the previous version, and a copy of both is in `versions/v<N-1>/`. Keep title, cover, cuts and ending exactly as they are unless a correction asks to change them.
2. Every line gives the second in the previous version's output, the source second (seconds of the config's `src`, already worked out from `work/plan.json`) and the words she says there. Find the place by the source second and the words in `work/tr.json`, never by the output second alone.
3. What a correction usually means:
   - "makni ovaj dio", a slip, a repeated sentence: drop that span with `segments` (then `references/assemble.md`) or move `start` or `end` when it is at an edge
   - a pause that is too long or a cut that is too hard: `keep_pauses`, or widen the segment edge by a few tenths of a second
   - a caption word that is wrong: `fixes`
   - the title, subtitle or a recipe note: those fields, then check the cover again (step 6)
   - the ending or the cover: `end` or `start`, then the checks of steps 6 to 8
4. In `notes_for_jure` write one short Croatian sentence per correction: what you changed. When the footage cannot do what a correction asks (the word she should say is not in it), say so there and do the rest.
5. Then plan and look as usual and end. Do not render and do not submit: the worker renders the new config, runs the gate and mails it as the next version, with the same link. The previous version stays in `versions/`, so nothing is lost when this one is worse.
