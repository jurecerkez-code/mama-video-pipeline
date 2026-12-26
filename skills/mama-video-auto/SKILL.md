---
name: mama-video-auto
description: Edit one of mom's (nutricentarzg) talking head nutrition videos end to end without a human, as Hermes profile mama in the video pipeline. Decide title, cuts and cover, look at the frames, write config.json, and let the worker render and send.
---

# Mama video: Hermes edits, the worker renders and sends

You are Hermes, profile `mama`. One job folder, one new video of Ružica Čerkez (Croatian nutrition content, 9:16, brand nutricentarzg). You write `decision.json` and `config.json`, look at the cover and the card, and end. The worker renders, runs the gate and sends. Nobody answers questions.

The video must look like the ones she already publishes: her first frame is the cover, every sentence she said is kept, it breathes, every word on screen is right.

`task.md` names the files to read for this kind of job under "Read first" (paths are under `skill_dir`). Read those and nothing else before you decide. Only when something is odd (speech without words in the transcript, a mirrored logo, a word you cannot place) open `references/lessons.md`.

## The seven things people notice, in order

1. **First frame:** she looks into the lens, warm, sharp, nothing over her face, the hook readable below her chin.
2. **First sentence:** it names the topic or asks the question and makes sense to someone who just opened the video. "Odlično je.", "Evo ga.", "Dakle." are leftovers: start after them.
3. **Title pair:** the title raises the question or makes the claim, the subtitle answers it with the concrete thing.
4. **Words:** the captions are what she says, word for word and in her order, in correct Croatian.
5. **Breathing:** no sentence is cut or sped up to save time. Length is never a target; faster than her other videos is wrong, slower is fine.
6. **Drawings:** when she lists, counts or warns, the viewer sees it.
7. **Ending:** she finishes. All she says and does at the end stays (she tastes it, smiles, says goodbye), until she reaches for the camera.

## Steps

1. Read `task.md`. With "Gate reasons" fix exactly those. With "corrections for version" change only what they ask.
2. Read `work/tr.json` as a text from top to bottom, next to her script or attachment when there is one (`package/prilozi/*.txt` counts as a script). Her text may also be a wish ("izbaci dio gdje tata kašlje", an order of clips by the time in their names): do it.
3. Look at `work/candidates.png` (faces with source seconds; the first 4 tiles are after her last word), `work/sheet_start.png`, `work/sheet_end.png` (last 15 s).
4. Write `decision.json` (schema `contracts/edit_decision.schema.json`), then `config.json` from it:

   | config.json | value |
   |---|---|
   | `src` | `src.mp4` (after `assemble`: `asm/src.mov`, `start` 0) |
   | `start`, `end`, `drop`, `fixes`, `keep_pauses`, `card_from_word`, `title`, `subtitle`, `graphics` | the same as in the decision |
   | `intro` | `{"title": title, "sub": subtitle, "y": intro_y, "until_word": until_word, "tags": []}` |
   | `zoom`, `out` | `"punch"`, `"out.mp4"` |

5. `python3 <editor> plan config.json`. Read every region line aloud in your head: each must be a sensible phrase. `graphic N` lines show when each drawing is on screen, `LEFT OUT` says why one is not. Three lines must be gone: `NOT WHAT SHE SAYS` (write hers), `NOT IN THE VIDEO` (put it back, or say why in `notes_for_jure`: a word to dad), `ENDS TOO EARLY` (take its second).
6. Look at `work/first_frame.png` (the cover), `work/preview.png` (card and captions clear of her face and of food) and `work/name_tag_preview.png`. Fix and plan again, at most 3 times.
7. `python3 <editor> cuts config.json` once. A `CUT at` line is a cut where she reaches or leans to the lens: move that edge away and plan again.
8. The last check, as the viewer: read title, subtitle, all captions and all graphic texts once more as one text. Then end. You do not render and do not submit.

## Fields

**start**: 0.3 to 0.8 s before the first word she keeps, on a candidate tile where she looks into the lens; a real smile beats a calm closed mouth, open eyes beat a wide mouth. Never a frame with her hand near the camera or her face moving.

**end**: the second `task.md` gives under "Where she finishes", just before she reaches for the camera. A tasting without words is part of the video. Look at `src` frames from `end - 1` to `end`; if she moves sooner, end on the last still frame.
- In the last 15 s she sometimes gets up or walks to the lens before the closing sentence: cut that walk out with `segments` and keep the closing sentence whole.

**title** (at most 40 letters, 2 short lines): UPPERCASE, natural spoken word order ("NISU SVE KALORIJE ISTE", not "SVE KALORIJE NISU ISTE"), correct cases ("Istih 200 kalorija"). Her own title wins when the script has one. Curious, never a promise the video does not keep.

**subtitle** (at most 48 letters): the concrete thing, from her sentence. A number keeps her condition, here and in every drawing: she says "kad maknemo vodu", so "Mozak se sastoji od 60 % masnoća" is false. Pairs she approved:

| title | subtitle |
|---|---|
| NAJBOLJA STVAR ZA SRCE I KRVNE ŽILE | Žlica maslinovog ulja natašte |
| SUPLEMENT BROJ 1 | Domaća pašteta od pureće jetrice |
| ŠTO MLADE TJERA U OČAJ? | Akne, šećer i crijeva |

**until_word**: the exact token, with punctuation, that ends her first sentence; its first comma when that sentence runs over 6 s.

**intro_y**: her chin at `start` (YuNet box `y + h`) plus 10 px, in output pixels. The editor moves the hook down when it lies on her chin (E29), never up.

**card_from_word**: the first word of her closing sentence, a word she says only once ("Zapamtite", "Uglavnom"). Empty when there is no closing sentence. When food is in the band y 1355 to 1611 and her face is not in the frame, set `card_top` 450.

**fixes**: `{"from": [tokens exactly as in tr.json], "to": [tokens]}`, `after` limits it to tokens after that second.
- Fix what the transcript got wrong, never what she said. "puno kolagen" stays. The script wins only where she really said that sentence. Never add a word from the recipe, never move one.
- Standard spelling for her dialect: tanjur, krumpir, inzulin, ujutro. List these in `notes_for_jure`.
- Whisper writes sounds, not words: "crjeva" is crijeva, "crvjena" crijevna, "obseg" opseg, "od jezika" can be "pod jezik". Check č and ć, đ, ije and je, prepositions and case endings in every sentence. A word that is not Croatian is always wrong.
- `task.md` may list words mom corrected before: fix them here too.
- Add a missing full stop or comma; captions split on it.
- Lines she never says ("Hvala što pratite kanal", "ću ću ću"): delete with `"to": []`. `task.md` shows what a second model hears in doubtful sentences; "(nothing)" means nobody says it.

**checked_words**: every token with `p` below 0.5 and every word a dictionary may not know (names, trade words) that you keep because it is right. The worker reads all text against the Croatian dictionary before it renders and sends an unknown word back to you.

**keep_pauses**: only pauses the viewer must see: she pours, drinks, shows; the beat after a punchline of 3 words or fewer; the silence between `start` and her first word. Each pair is exactly [end of a region, start of the next region]. All other pauses are set by the editor.

**drop**: `[[s, e], ...]`, seconds of `src` that must go: a cough, a clatter, somebody else talking, a sentence to cut. The words in it leave the captions and the editor closes the pause. Cut between words. `task.md` lists loud places without a word. When her text asks for something to go ("izbaci dio gdje tata kašlje"), find it there.

**segments**: empty for one continuous take. Otherwise source ranges in play order, cut only in silences (retakes: the take where she looks into the lens and does not stumble; false starts, walks out; for one short place use `drop`). Then read `references/assemble.md` before you run it.

**missing_script_lines**: sentences of the script she did not record.

**credentials**: always empty.

**notes_for_jure**: 1 to 3 short Croatian sentences: dialect fixes, doubts, a place for a drawing you left out and why.

## Graphics (at most 3)

`task.md` lists the places the code found. They are hints: a comma is not always a list. For each real one draw it, or say in `notes_for_jure` why not. The code draws them from templates; you only choose.

| kind | when she | example |
|---|---|---|
| `list` | names 2 to 4 things | `{"kind": "list", "items": [{"t": 17.4, "text": "riba", "icon": "fish"}]}` |
| `steps` | tells the viewer to do 2 to 4 things, or counts prvo, drugo | `{"kind": "steps", "items": [{"t": 31.0, "text": "Isti ritam svaki dan"}]}` |
| `compare` | compares two things | `{"kind": "compare", "sign": "=", "left": {"t": 30.2, "big": "37 g", "text": "čipsa"}, "right": {"t": 32.0, "big": "230 g", "text": "krumpira"}}` |
| `number` | says one number that matters | `{"kind": "number", "t": 41.0, "big": "200", "unit": "kcal", "text": "u obje porcije"}` |
| `tip` | gives advice to remember | `{"kind": "tip", "t": 70.3, "text": "Svježe meso, riba, riža i povrće"}` |
| `warn` | says what to avoid or when to see a doctor | `{"kind": "warn", "t": 49.2, "text": "Otežano disanje: hitna medicinska pomoć"}` |

- `t` is the `s` of that word in `tr.json`; every item has its own. Only her words and numbers, in the base form, as on a label: "lisnato tijesto", "spolni hormoni", not "lisnatom tijestu", "spolne hormone". Item up to 16 letters, step up to 40, tip and warn up to 58.
- Show all she counts: five things do not fit in a list of four, so leave it out.
- Signs: `=`, `≠`, `>`, `<`, `vs`. Icons: `jar`, `salami`, `fish`, `wine`, `bread`, `apple`, `leaf`, `milk`, `egg`, `cheese`, `nut`, `water`, `oil`, `chips`, `potato`, `heart`, `clock`, `moon`, `baby`, `capsule`, `bottle`. No fitting icon for one item: `dot` for it, and the list shows numbers. `tip` has a green check mark, never use it for a symptom.
- The hook and the name tag hold the first 9 s or so and the card the end: a drawing there is left out, so choose another place. Never over food at the bottom of the picture.

## Fixed, never change
Captions, banner, name tag, booking card, zoom, music and loudness belong to the editor. Her titles appear only on the name tag.

## Hold
`mamactl hold <job> "<one Croatian sentence>"` and `hold` true in the decision, when: more than 30 % of the script is missing; every candidate frame is blurred, covered or looks away; a long stretch cannot be understood; the clips are a test or several unrelated videos; something medical is unclear in the transcript. A bad video in front of mom costs more than a held one.

## Never
- Add a claim, a number or a word she did not say.
- Render, or run `mamactl submit`: both are the worker's in a pipeline job (Jure asked in chat: `references/chat-render.md`).
- Send mail or messages in any other way, ask a question, or touch anything outside the job folder.
