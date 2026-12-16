# Style: the approved acne video, as rules

> **Pauses: superseded by E19 (15 Dec 2026).** This video was cut when every pause over 0.35 s became 0.23 s. The pause,
> length and words per second numbers below describe that cut; they are no longer targets. The editor sets the
> pauses now. Sentences, order, cover, inserts, speeds and kept actions below still hold.

Raw clip `VID_20261212_152323.mp4` (147.15 s, one take, talking head, no props, no script).
Finished "Akne sto mlade tjera u ocaj.mp4" (118.40 s), edited 12 Dec 2026 by Claude, approved by Jure.
Source seconds are raw clip time; output seconds are finished video time. Every number below was measured on that
cut, not estimated. The finished video is a reference to measure against, never an asset: do not copy it, cut it,
or take a frame from it.

## 1. Why 80 % of the raw clip stays

This cut keeps 118.40 of 147.15 s (80.5 %), the least cut of all of Jure's videos. A session that starts from
"cut about half" will cut her sentences. Nothing of her speech was cut: everything removed is listed here.

| Removed | Source span | Seconds | Rule that removed it |
|---|---|---|---|
| Head | 0.00 to 2.00 | 2.00 | camera handling: her hand from tapping record is in the frame at 0.00; the video starts on the cover frame (section 5) |
| Tail | 143.80 to 147.15 | 3.35 | camera handling: she leans to the phone at about 145.5; the video ends 1.01 s after her last speech region (section 4) |
| Pauses | 43 gaps between speech regions | 23.40 (33.97 in the source, 10.57 left) | silence cutter, section 4 |
| Sentences | none | 0 | no rule in section 2 fired |
| Total | | 28.75 | |

Threshold: in a single take talking head, a sentence is cut only when a rule in section 2 fires. When none fires,
every sentence stays and the length follows from the pauses alone. Measured: 76 % kept (srce), 80.5 % (acne),
never about 50 % (`golden-set.md`).

## 2. Sentences

### Cut rules, and how often each fired on this video

| Rule | Test on the transcript | Action | Fired |
|---|---|---|---|
| Retake | the same sentence starts twice within 15 s, or a sentence breaks off and is said again | keep the last complete take, cut the earlier ones whole | 0 |
| Repetition | a sentence restates a point already made, same key nouns, no new fact | cut it | 0 |
| Off topic | speech to someone off camera, pets, "is it recording" | cut it | 0 |
| Weak start | a fragment of 1 to 3 words before the first full sentence, or a false start followed by more than 2 s of silence | cut it | 0 |
| Whisper phantom | words in near silence after her last word or over noise ("Hvala što pratite kanal", "Pogledajte naš kanal") | fix with `"to": []` | 1: source 146.00 to 146.76, "Hvala što pratite kanal." |
| None of the above | a complete sentence, on topic, said once | keep, in recorded order | 24 of 24 |

Content that looks cuttable and is not: the call to action inside the talk ("Ako vas zanima ... poslat ću vam
popis.", sentence 21), the transition "I još jedna stvar." (22), and the one word punchline "Akne." (2).

### The 24 sentences, all kept

| # | Source start | Source end | Output start | Words | Sentence (after fixes) |
|---|---|---|---|---|---|
| 1 | 2.66 | 4.68 | 0.66 | 6 | Što mlade ljude tjera u očaj? |
| 2 | 5.30 | 5.72 | 3.22 | 1 | Akne. |
| 3 | 7.34 | 12.92 | 3.96 | 12 | Akne nastanu kada se upali folikula dlake zbog pojačanog lučenja lojnih žlijezda. |
| 4 | 13.20 | 19.96 | 9.32 | 14 | Stvara se sebum, kožna mast, pore se zatvore, pa oljuštene stanice ne mogu van. |
| 5 | 21.00 | 24.88 | 15.39 | 6 | Nastaje upala, crvenilo, stvara se akna. |
| 6 | 26.48 | 29.52 | 19.25 | 7 | Što utječe na pojačano djelovanje lojnih žlijezda? |
| 7 | 29.60 | 35.36 | 22.24 | 12 | Ima više faktora, a najčešći su hormonske promjene u pubertetu i prehrana. |
| 8 | 35.52 | 38.04 | 27.75 | 6 | I sad zamislite to dvoje zajedno. |
| 9 | 38.72 | 40.92 | 30.30 | 4 | Imamo tinejdžera punog akni. |
| 10 | 41.90 | 53.76 | 32.60 | 20 | Ako jedemo puno slatkiša, peciva, hranimo se često iz pekare, pijemo zaslađene sokove, alkohol, šećer u krvi se jako poveća. |
| 11 | 54.06 | 58.52 | 43.25 | 11 | Pa se poveća i lučenje inzulina i inzulinu sličnog hormona rasta. |
| 12 | 60.00 | 62.32 | 47.55 | 5 | Sve to pojačava lučenje sebuma. |
| 13 | 62.46 | 70.32 | 50.10 | 14 | Stvara se upala, tu su bakterije i onda se propisuju antibiotici ili blokatori sebuma. |
| 14 | 70.86 | 76.52 | 56.74 | 15 | Međutim, to sve ima svoju cijenu i nuspojave, pa osobe ponekad završavaju i na psihijatriji. |
| 15 | 76.58 | 80.00 | 62.29 | 7 | A sve je krenulo bezazleno, od akni. |
| 16 | 80.78 | 87.94 | 65.17 | 17 | Toliko su crijeva tih osoba oštećena da su toksini vrlo lako mogli doći do mozga i toksicirati. |
| 17 | 88.52 | 94.76 | 71.95 | 16 | Znamo da su crijeva naš drugi mozak i da se 90 % serotonina proizvodi u crijevima. |
| 18 | 95.72 | 97.60 | 77.69 | 4 | Kako to sve izbjeći? |
| 19 | 98.08 | 109.40 | 79.24 | 18 | Provesti protokol za oporavak crijeva, testirati se na parazite, a iz prehrane izbaciti zaslađene napitke i rafinirane žitarice. |
| 20 | 109.98 | 115.76 | 89.00 | 14 | Sve je to hrana koja ima visok glikemijski indeks i utječe na povećanje inzulina. |
| 21 | 115.76 | 123.70 | 94.68 | 17 | Ako vas zanima koja je to hrana, pišite u komentarima glikemijski indeks i poslat ću vam popis. |
| 22 | 124.40 | 125.62 | 101.40 | 4 | I još jedna stvar. |
| 23 | 125.94 | 129.02 | 102.50 | 8 | Kako si na prirodan način pomoći kod akne? |
| 24 | 129.80 | 142.48 | 105.14 | 22 | Prije spavanja na izlazeću aknu kapnuti kap lugolove otopine, ponoviti drugu noć još koliko treba i za par dana akni više nema. |

Source times are Whisper word times; sentence 1 is given by its energy region (2.66), Whisper put it at 2.00.

### Transcript repair this clip needed before any decision

| Problem | Check that finds it | Repair |
|---|---|---|
| Whisper large-v3 on the whole clip returned nothing from 0.00 to 28.58, no error | the first speech region starts at 2.66 but the first word at 28.58: a region without words is a hole | transcribe 2.0 to 13.2, 13.2 to 21.0 and 21.0 to 31.3 again without loudnorm and put those words into `work/tr.json` in place of the old first tokens ("Akne" at 28.58, "više faktora,") |

## 3. Speed

| Footage | Speed | On this video |
|---|---|---|
| She talks into the camera | 1.0x | all 118.40 s |
| Silence between her sentences in a talking head | 1.0x, shortened by the cutter, never sped up | 43 pauses |
| Wordless work in a recipe (hands, mixing, slicing) | 3x to 5x, muted to volume 0.2 to 0.6 (`speedup-source.md`) | none |
| Walking in or out, reaching for the camera | cut, not sped | head and tail |

Silent and still at 1.0x, on purpose:

| Source span | Seconds | Why |
|---|---|---|
| 2.00 to 2.66 | 0.66 | cover frame before her first word |
| 4.59 to 5.22 | 0.63 | pause before the punchline "Akne.", kept by `keep_pauses` |
| 142.79 to 143.80 | 1.01 | air after her last word; the 0.30 s fade sits inside it |

## 4. Air

Editor values: `pre` 0.08, `post` 0.15, merge gap 0.12, cuts on the 30 fps grid (E15).

| Gap in the source | Left in the video | How |
|---|---|---|
| 0.35 s or shorter between two speech regions | the whole gap | regions merge (0.08 + 0.15 + 0.12 = 0.35) |
| longer than 0.35 s | 0.23 s (0.20 to 0.25 after frame snapping) | silence cutter |
| before a one word answer to her own question | the whole pause (0.63 s) | `keep_pauses` [4.59, 5.22] |
| first frame to her first word | 0.66 s | `start` 2.00 |
| last speech region end to the last frame | 1.01 s, the last 0.30 s fading | `end` 143.80 |

| Pauses | Count | Source median | Source max | Video median | Video min to max |
|---|---|---|---|---|---|
| Between sentences | 22 | 0.99 s | 2.15 s | 0.23 s | 0.21 to 0.63 s |
| Inside a sentence | 21 | 0.43 s | 1.09 s | 0.23 s | 0.20 to 0.33 s |

| Pace of the finished video | Value |
|---|---|
| Words | 259 (captions after fixes; Whisper on the finished mp4 counts 255) |
| Words per second, whole video | 2.19 |
| Words per second, Whisper count | 2.15 |
| Words per second, speech regions only (106.16 s) | 2.44 |
| Silence left | 12.24 s, 10.3 % of the video |

## 5. Cover

`start` = source **2.00** s (frame 60). Her first word follows at 2.66. Face crops every 0.2 to 0.4 s:

| Source s | Eyes | Mouth | Head | Verdict |
|---|---|---|---|---|
| 0.00 | open | closed | | her hand in the frame: reject |
| 0.40 | on the lens | closed, slight smile | tilted | reject: no teeth, framing still settling |
| 0.80 | slightly off the lens | closed smile | tilted | reject |
| 1.20 | up and to the side | open smile | tilted | reject |
| 1.60 | on the lens | teeth smile | straight | acceptable |
| 1.80 | on the lens | teeth smile | straight | acceptable |
| **2.00** | **on the lens** | **teeth smile** | **straight** | **chosen: as good as 1.6 to 2.2, and the shortest wait to her first word** |
| 2.20 | on the lens | slightly smaller smile | straight | acceptable |
| 2.40 | closing (blink) | smile | straight | reject |
| 2.60 | on the lens | lips round for the first word | straight | reject |

Rule: from the first frame without her hand to 0.1 s before her first word, reject frames with eyes off the lens, a
blink within 0.2 s, a closed mouth, a mouth forming a word, or a head tilted more than the rest; of the frames left,
take the latest one that leaves 0.5 to 0.8 s before her first word.

Hook placement: `intro.y` 1110 (her chin is at about y 1080 of the 1080x1920 output at `start`).

## 6. Text

| Field | Value | Rule |
|---|---|---|
| Hook (`intro.title`) and banner `title` | ŠTO MLADE TJERA U OČAJ? | her first sentence, when it is a question the video answers, uppercase; hook and title always the same text |
| `intro.sub` and banner `subtitle` | Akne, šećer i crijeva | the topic and the two causes she names, 3 to 4 words; sub and subtitle always the same text |
| `until_word` | Akne. | the punchline after her opening question; the intro ends at output 3.96 s |
| Name tag (E13) | output 3.96 to 8.96 s | automatic, 5 s from the intro end |
| `card_from_word` | Prije | first word of her last sentence, said once; booking card from output 105.09 s to the end (13.31 s) |
| Cover tags | none | no props |

Word fixes (they match the tokens of this transcript; match your own tokens, not these):

| Source s | Whisper wrote | Shown | Kind | Decided by |
|---|---|---|---|---|
| 4.3 | tjera očaj? | tjera u očaj? | missing word | prompt test tied (-0.130 against -0.134); the grammar needs "u" |
| 12.4 | lolijih žljezda. | lojnih žlijezda. | Whisper error | the only real word |
| 19.5 | vaniti. | van. | Whisper error | prompt test -0.121 against -0.156 unprompted |
| 24.4 | se akne. | se akna. | grammar choice | prompt test -0.152 against -0.160 |
| 29.1 | žljeza? | žlijezda? | spelling | ije |
| 34.8 | prehranu. | prehrana. | grammar choice | subject of "najčešći su" |
| 40.6 | akre. | akni. | Whisper error | the only real word |
| 55.3 | učenje izulina. | lučenje inzulina | Whisper error | prompt test -0.026 against -0.084 unprompted; no period, the sentence goes on |
| 56.5 | Izulin sličan hormona rasta. | i inzulinu sličnog hormona rasta. | Whisper error | same test |
| 75.1 | završaju | završavaju | dialect to standard | prompt test tied (-0.118 against -0.117) |
| 79.2 | odakri. | od akni. | Whisper error | prompt test -0.118 against -0.134 unprompted |
| 81.8, 89.7, 94.2, 100.2 | crjeva, crjeva, crjevima., crjeva, | crijeva, crijeva, crijevima., crijeva, | spelling | ije |
| 122.4 | poslaću | poslat ću | standard spelling | same sound |
| 127.1 | priroda | prirodan | Whisper error | the unprompted window heard "prirodan" |
| 146.0 | Hvala što pratite kanal. | deleted | phantom | `"to": []`, section 2 |

Kept as she said it: "upali folikula dlake", "toksicirati" (unprompted -0.076 beat "intoksicirati" -0.111), "kod akne".
Prompt test: the same raw window of 8 s or more, no loudnorm, each candidate sentence as `initial_prompt`; higher
`avg_logprob` wins; a difference under 0.01 is a tie and the grammar decides.

## 7. The config that made it

```json
{"src": "src.mp4", "start": 2.0, "end": 143.8,
 "title": "ŠTO MLADE TJERA U OČAJ?", "subtitle": "Akne, šećer i crijeva",
 "intro": {"title": "ŠTO MLADE TJERA U OČAJ?", "sub": "Akne, šećer i crijeva", "y": 1110, "until_word": "Akne."},
 "keep_pauses": [[4.59, 5.22]], "card_from_word": "Prije", "zoom": "punch", "max_mb": 25, "out": "out.mp4",
 "fixes": "the 17 rows of section 6"}
```

Music, voice and sync come from the editor defaults: `MAMA_MUSIC` (Leva, Eternity) at -24.5 LUFS (E16), voice -14
LUFS (the file measures -14.3), `voice_advance` 0.05 with `sync` median 0 ms (E15). 37 kept intervals, 36 cuts,
3552 frames.

## 8. Targets for a new cut of this clip

| Measure | Target | Tolerance |
|---|---|---|
| Length | 118.40 s before E19 | never shorter; longer is the pauses |
| Sentences | the 24 of section 2, in that order | none missing, none added |
| Words (Whisper on your out.mp4) | 255 | diff the words: a missing or extra sentence is an error |
| Words per second | 2.15 (Whisper) before E19 | never faster |
| First frame | source 1.6 to 2.2 s, teeth smile, eyes on the lens | |
| Longest pause in the video | 0.63 s before "Akne." | since E19 the editor sets the others, up to 0.90 s |
