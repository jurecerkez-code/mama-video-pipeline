# How things move in mom's videos

The rules behind the five templates in `gfx.py`. Read this before changing a template. The ideas come from
[LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) (MIT) and the official
[greensock/gsap-skills](https://github.com/greensock/gsap-skills) (MIT), cut down to what a talking head needs.

1. **She is the video.** A graphic explains the sentence she is saying, or it is not there. At most 3 per video.
2. **It arrives with her word**, 0.15 s before it, never earlier: the viewer must not read ahead of her.
3. **One entrance for everything:** it rises 60 px and settles with a small overshoot in 0.45 s (`back.out(1.5)`), then the
   drawing is drawn in 0.6 s. Calm and warm, no spins, no bounces, no flying in from far.
4. **It leaves faster than it came:** 0.3 s, all parts together.
5. **Things that belong together come one by one**, each with its own word, never all at once.
6. **Time to read:** complete for at least 1.2 s, and 0.38 s per word plus 0.9 s in all.
7. **One place:** y 1335 to 1635, under the captions, above the buttons of Instagram and TikTok, never on her face. The
   name tag and the booking card use the same band, so a graphic waits until they are gone.
8. **The last frame of every movement stands still and is complete.** Check a template with
   `python gfx.py demo <folder>` and look at the middle and the end of each clip.

To change a look: change the template, raise `VERSION` in `gfx.py`, run `python gfx.py demo`, show Jure. Hermes never draws.
HyperFrames is pinned in `package.json`; an update is a commit of its own with a demo before and after.
