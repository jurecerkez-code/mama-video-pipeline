# The finished videos ARE the target, not an inspiration

Jure's rule: the videos in `Documents/CODE university/PROJEKTI/suplementi PALO` (the `gotovo` and `gotovi videi`
folders) are what the agent must reproduce. Claude made them, they are the versions that people watch and that
convert, so an edit is judged by one question only: **is this the same video as the reference?** Same sentences
kept, same sentences cut, same length, same opening hook, same speedups, same cover. Not "close", the same.

This file is not a style guide. It is the measuring tape you use to see that you diverged.

## Measuring tape

For a job whose reference exists, compare after `plan`, before the render:

1. **Length.** The reference length is a fact, not a band. Deviating by more than 2 seconds means the cut
differs. Measured pairs, so you can see what a divergence looks like:
   | Job | Raw | Reference | A cut of mine that kept | verdict |
   |---|---|---|---|---|
   | Pizza | 445 s | 199 s | 186 s, 215 s, 239 s | the 186 and 239 kept the wrong sentences |
   | Pašteta od jetrica | 374 s | 148 s | | |
   | Kruh bez glutena i kvasca | 288 s | 170 s | 165.7 s | close, the cover was wrong |
   | Srce i krvne žile | 135 s | 103 s | 96 s | all 19 sentences kept, 186 of 187 words: the 7 s is pacing, not content |
   | Akne | 147 s | 118 s | | |
2. **Sentences.** Transcribe the reference and your `out.mp4` and diff the words. Anything in the reference
   that is not in yours is a sentence you cut, anything extra is a sentence the reference cut. Both are errors.
3. **The opening.** The reference starts on the frame she smiles into the lens, with the hook in her words.
   Take frame zero of the reference and of yours and compare the face and the line.
4. **The middle.** In a recipe the reference shows the hands working while she talks; if yours has a static
   shot where the reference moves, you left the work at 1x.

How much of a recording a reference keeps is a *consequence* of the sentences it kept, never a target:
pizza 45 %, jetrica 39 %, kruh 59 %, srce 76 %, akne 80 %. If your version keeps far more than the reference,
you left pauses or work in; if far less, you cut her sentences. The reference decides, the percentage only
says you are off.

## What the folder also teaches about the job

- The raw clips of gluten, probava, heljda, laktoza, leća, cips, POST and šuškavci are gone; only finals are
  left. Finals are the archive, so they must be kept and named; a render layer is not an archive.
- She records inserts separately: `VID_20261211_105108` is 18 s of hands, a bottle and a spoon, no speech at
  all. Her recipes use them, and the pipeline today cannot place an insert into a talking head video.
- Her Word script exists for about eight topics and she approved videos without one (burnout). The script is
  good for coverage and for amount boxes, not a precondition.
- The camera writes `VID_YYYYMMDD_HHMMSS` and she renames the finished file by the topic. That mapping, not
  the file name, is the title.
