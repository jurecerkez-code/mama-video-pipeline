# How things move in mom's videos

The rules behind the six templates in `gfx.py`. Read this before changing a template. The ideas come from
[LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) (MIT) and the official
[greensock/gsap-skills](https://github.com/greensock/gsap-skills) (MIT), cut down to what a talking head needs.

1. **She is the video.** A graphic explains the sentence she is saying, or it is not there. At most 3 per video.
2. **It arrives with the caption of her word**, the editor takes the same corrected word times, never earlier: the viewer must not read ahead of her.
3. **One entrance for everything:** the card grows out of its own place (0.55 to full size in 0.5 s, `power4.out`, no
   bounce) and its drawing settles 0.07 s later. It is solid from the third frame on: a half transparent card over her
   shirt looks like a fault. A drawing is always complete; an outline that came after its colour looked broken (Jure, 16 Dec).
4. **It leaves faster than it came:** 0.27 s, all parts together, and it fades only in the last 0.1 s.
5. **Things that belong together come one by one**, each with the caption of its own word, and what is there always stands
   in the middle: the row glides to make room for the next one, so there is never a lonely card in a corner.
5b. **Steps come one at a time** (`steps`, 21 Dec): one card, the step she is saying with its number big and KORAK 2/3
   above it; the old step leaves upward in 0.22 s and the new one rises 0.2 s after her word, so two sentences are
   never readable at once.
6. **Time to read:** complete for at least 1.2 s, and 0.38 s per word plus 0.9 s in all.
7. **One place:** y 1335 to 1635, under the captions, above the buttons of Instagram and TikTok, never on her face. The
   name tag and the booking card use the same band, so a graphic waits until they are gone.
8. **The last frame of every movement stands still and is complete.** Check a template with
   `python gfx.py demo <folder>` and look at the middle and the end of each clip.

To change a look: change the template, raise `VERSION` in `gfx.py`, run `python gfx.py demo`, show Jure. Hermes never draws.
HyperFrames is pinned in `package.json`; an update is a commit of its own with a demo before and after.
