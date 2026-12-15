# Style: which sentences stay

Measured on the approved acne video (`VID_20261212_152323.mp4`, raw 147.15 s, finished 118.40 s, edited 12 Dec 2026).
Source seconds are raw clip time; output seconds are finished video time.

## Rules

| Rule | Test on the transcript | Action | Fired on acne |
|---|---|---|---|
| Retake | the same sentence starts twice within 15 s, or a sentence breaks off and is said again | keep the last complete take, cut the earlier ones whole | 0 times (one take) |
| Repetition | a sentence repeats a point already made, same key nouns, no new fact | cut it | 0 times |
| Off topic | speech to someone off camera, pets, "is it recording" | cut it | 0 times |
| Weak start | a fragment of 1 to 3 words before the first full sentence, or a false start followed by more than 2 s of silence | cut it; the video starts on the cover frame before her first real sentence | 0 times |
| Whisper phantom | text in near silence after her last word or over noise: "Hvala što pratite kanal", "Pogledajte naš kanal" | delete with a fix whose `to` is `[]` | 1 time, 146.00 to 146.76, "Hvala što pratite kanal." |
| Everything else | a complete sentence, on topic, said once | keep, in recorded order | 24 of 24 sentences |

A call to action inside the talk ("pišite u komentarima ... poslat ću vam popis") and a transition ("I još jedna stvar.") are content: keep.
A one word punchline sentence ("Akne.") is content: keep, with its pause (see `style-breathing.md`).

## What was cut that is not a sentence

| Source span | Length | What | Rule |
|---|---|---|---|
| 0.00 to 2.00 | 2.00 s | her hand from tapping record is in frame at 0.00, then she settles and smiles | start on the cover frame (`style-cover.md`) |
| 143.80 to 147.15 | 3.35 s | she smiles at the lens, then leans to the phone at about 145.5 | end 1.01 s after the last speech region (`style-breathing.md`) |
| 43 pauses between speech regions | 33.97 s in the source, 10.57 s left | silence | `style-breathing.md` |

## The 24 sentences of the approved video

All kept. Output start is when the first word of the sentence plays in the finished video.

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

Source start and end are Whisper word times (sentence 1 by the energy region, Whisper put it at 2.00). Total 260 tokens, 259 words (`%` is a token, not a word).

## Transcript repair this job needed before any cut

| Problem | Span | Repair |
|---|---|---|
| Whisper large-v3 on the whole clip skipped 0.00 to 28.58 with no error | 2.00 to 31.30 | transcribed again in windows 2.0 to 13.2, 13.2 to 21.0, 21.0 to 31.3 without loudnorm, merged into `work/tr.json`; its first token "Akne" (28.58) and "više faktora," replaced by the window's words |
| Check that caught it | every speech region must hold words; the first word must start within 1 s of the first region (2.66) | |
