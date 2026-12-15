# Style reference: "Najbolja stvar za srce i krvne žile" (talking head with one insert)

> **Pauses: superseded by E19 (15 Dec 2026).** This video was cut when every pause over 0.35 s became 0.23 s. The pause,
> length and words per second numbers below describe that cut; they are no longer targets. The editor sets the
> pauses now. Sentences, order, cover, inserts, speeds and kept actions below still hold.

The approved edit, written so that a session can repeat it from the raw clips alone. Never copy, cut or take a
frame from the finished video: it is the measuring tape, not material.

## Sources and seconds

| Name | File (folder `suplementi PALO/10.12/najbolja stvar za srce i krvne zile`) | Length | Role |
|---|---|---|---|
| raw | `VID_20261209_154732.mp4` | about 135 s | the whole talk, one take |
| insert | `VID_20261211_105108.mp4` (sent 12 Dec) | 18 s, no speech | bottle and spoon, for the pour |

Every "raw" second below is a second of `VID_20261209_154732.mp4`. Both files are mirrored (the shirt logo reads
backwards): `join --hflip` (E14), which keeps the timeline, so raw seconds stay valid. "out" is the second in the
finished video. Word times are energy times (where her voice starts and stops), not whisper times, which run up
to 0.4 s early.

## Result

| Measure | Value | Source |
|---|---|---|
| Length | 102.87 s | out |
| Words on screen | 185 tokens (Hermes counted 186 or 187 with its tokenizer) | captions |
| Words per second | 1.80 (185 / 102.87) | |
| Her speech time | 86.86 s (31 energy regions), 2.13 words per speech second | regions |
| Air | 16.0 s: lead 0.73 + 30 pauses 14.30 + tail 0.98 | |
| Speedups | none, everything at 1x | |
| Cuts | 19 intervals | `Edit(cfg).iv` |

## Every sentence kept (all 20 of the take)

| # | raw | out | words | Sentence |
|---|---|---|---|---|
| 1 | 0.93-4.10 | 0.73-3.90 | 7 | Najbolja stvar za srce i krvne žile. |
| 2 | 5.74-8.57 | 4.13-6.96 | 4 | Žlica maslinovog ulja natašte. |
| 3 | 11.09-14.44 | 7.33-10.68 | 7 | Ulje naravno mora biti organsko, ekstra djevičansko. (her voice over the insert) |
| 4 | 23.33-24.58 | 17.47-18.72 | 3 | Pecka u grlu. |
| 5 | 26.26-27.33 | 20.40-21.47 | 3 | Što je dobro? |
| 6 | 28.25-32.72 | 21.70-26.17 | 7 | To znači da ima puno polifenola, oleokantala. |
| 7 | 34.11-40.42 | 26.40-31.89 | 13 | Ima ga inače najviše u mladom ulju, znači ono koje je tek napravljeno. |
| 8 | 43.84-48.90 | 32.12-37.18 | 10 | Oleokantale još zovu i prirodni ibuprofen jer ima protupalni učinak. |
| 9 | 49.67-54.47 | 37.41-42.21 | 11 | Pored oleokantala maslinovo ulje sadrži i druge polifenole i vitamin E. |
| 10 | 54.47-61.35 | 42.21-48.95 | 12 | Vitamin E je, recimo, odličan antioksidans i utječe na smanjenje oksidativnog stresa. |
| 11 | 68.51-76.97 | 49.18-57.31 | 16 | Polifenoli smanjuju oksidaciju kolesterola, pa na taj način utječu na smanjenje i stvaranja plakova i ateroskleroze. |
| 12 | 77.09-79.73 | 57.43-60.07 | 7 | To sve pozitivno utječe na krvni tlak. |
| 13 | 79.73-86.98 | 60.07-67.32 | 13 | Kad smo govorili o kolesterolu, govorili smo da je loš taj oksidirani kolesterol. |
| 14 | 87.22-88.88 | 67.56-69.22 | 6 | On loše djeluje na krvne žile. |
| 15 | 92.11-95.89 | 69.45-73.23 | 6 | Polifenoli također djeluju protiv sljepljivanja trombocita. |
| 16 | 96.62-101.03 | 73.46-77.87 | 8 | A to pozitivno utječe na smanjenje stvaranja ugrušaka. |
| 17 | 104.16-105.12 | 78.10-79.06 | 3 | Još jedna stvar. |
| 18 | 105.26-109.40 | 79.20-83.34 | 11 | Žlica maslinovog ulja ujutro je odlična za osobe koje imaju hemoroide. |
| 19 | 109.80-116.93 | 83.57-90.56 | 16 | Znači, maslinovo ulje pomaže da se vene rektuma oporave i neće doći do pucanja i krvarenja. |
| 20 | 119.80-131.87 | 90.79-101.89 | 22 | Uglavnom, maslinovo ulje ima puno korisnih sastojaka i svi oni pomažu za zdravlje srca, krvnih žila, za zdravlje mozga, želuca i crijeva. |

Caption fixes (`fixes`): "polifenola" gets its comma; "Vitamine je recimo" to "Vitamin E je, recimo,"; "antijoksidans" to
"antioksidans"; "kolesterola" gets its comma; "krni" to "krvni"; "krvni život." to "krvne žile." (prompt test, meaning
wins); "ujutru" to "ujutro"; "hemeroide." to "hemoroide.". Dialect to standard spelling, her words otherwise.

## Everything cut, with the rule that cut it

| raw | Length | What is there | Rule |
|---|---|---|---|
| 0.00-0.20 | 0.20 | camera's first frames | start on the cover frame (below) |
| 8.65-10.80 | 2.15 | silence after "natašte." while she takes the bottle | the insert starts here; 0.37 s of the 2.52 s pause stays, held by the pair [8.37, 8.74] (seconds of the assembled source) |
| 15.70-17.80 | 2.10 | she pours oil onto the spoon below the frame | mom's correction 12 Dec: replace the pour by the insert, keep her voice |
| 61.50-68.43 | 6.93 | false start "Smanjenje..." (61.88-63.03) and 5 s of silence before she says the sentence again | false start: a fragment of 1 to 1.5 s followed by the full sentence is a retake, cut it with `segments` (`clean_regions` only drops fragments under 1 s) |
| 132.85-end | | she reaches for the phone from about 133.3 | end 1.0 s after the last word, before the reach |
| 27 pauses | 25.74 s of source, 6.91 s left | breath and thinking between sentences | silence cutter: a source pause up to 0.35 s stays whole, a longer one becomes 0.23 s |

Pauses the cutter shortened (raw start, source length, out length): 4.10 1.64 0.23; 27.33 0.92 0.23; 32.72 1.39 0.23;
36.43 1.05 0.23; 40.42 3.42 0.23; 48.90 0.77 0.23; 88.88 3.23 0.23; 95.89 0.73 0.23; 101.03 3.13 0.23; 116.93 2.87 0.23;
125.38 0.68 0.23, and 16 shorter ones. Note that the long pauses after sentences 7, 14, 16 and 19 (3.42, 3.23, 3.13,
2.87 s) were cut to 0.23 s: those are thinking pauses with a still face, not actions.

## The insert (decision of mom, 12 Dec)

| What | Value |
|---|---|
| Picture | insert 9.00-13.90 (4.90 s, hflip): she pours onto the spoon, the bottle upright with its label |
| Sound under it | raw 10.80-15.70, her sentence 3 and the silence around it |
| Visible | out 7.04-11.94 |
| Back to the talk | raw 17.80: the full spoon rises into the frame and she drinks |

The editor cannot do this yet (E18 in `server/editor/README.md`): until it can, a job that needs an insert holds and
says so in `notes_for_jure`.

## Air: what stayed at 1x although nothing is said

| raw | Source | out | Why it stays |
|---|---|---|---|
| 0.20-0.93 | 0.73 | 0.73 | lead: the cover frame and the smile before her first word |
| 14.44 | 2.92 | 2.92 | end of the insert and the spoon rising: an action on camera |
| 20.54 | 2.79 | 2.79 | she drinks and swallows: the action the video promises |
| 24.58 | 1.68 | 1.68 | beat after "Pecka u grlu.", a three word punchline before "Što je dobro?" |
| 131.87-132.85 | 0.98 | 0.98 | tail after the last word, then the 0.3 s fade |

Rule for `keep_pauses`: keep a pause whole when (a) she does something the viewer must see (pour, drink, taste,
show), or (b) it follows a sentence of 3 words or fewer that answers or sets up the next one. Every other pause
is the editor's (E19; 0.23 s in this cut). The kept pauses here sum to 7.39 s, 7.2 % of the video.

Output pause profile: 30 pauses, median 0.23 s, 90th percentile 0.50 s, sum 14.30 s.

## Pace and the allowed gap

| Version | Length | Words | Words per second |
|---|---|---|---|
| Approved | 102.87 s | 185 | 1.80 |
| Same cut with the three kept pauses at 0.23 s | 102.87 - 7.39 + 3 × 0.23 = 96.17 s | 185 | 1.92 |
| Hermes' cut, called too fast by Jure | 96 s | 186 or 187 | 1.94 |
| Bone: every pause 0.23 s, lead 0.08, tail 0.15 | 86.86 + 30 × 0.23 + 0.23 = 93.99 s | 185 | 1.97 |

Hermes lost exactly the three kept pauses: its 96 s equals the approved cut with those pauses shortened. The
test is those kept pauses, never the length: since E19 the same sentences run longer than 102.87 s.

## Cover (frame 0 = raw 0.20)

| raw | Face |
|---|---|
| 0.00 | widest smile, eyes crinkled; the camera's first frame, 0.93 s before speech |
| 0.10-0.40 | smile with teeth, eyes open on the lens |
| 0.50 | blink |
| 0.60-0.80 | mouth shaping the first word |

Used 0.20: inside the smile, 0.73 s before her first word (window 0.3 to 0.8 s). Accepted: a little less eye
crinkle than 0.00, and a short smile: it lasts out 0.00 to about 0.27, then she blinks (out 0.30) and her face
goes neutral as she starts the sentence. Only frame 0 is the cover, so a smile that lasts a quarter of a second is
enough; a frame where she is already shaping a word is not.

Placement: hook `y` 1060 (close framing, below her chin), `until_word` "žile.", so the hook leaves at out 4.15;
name tag out 4.15 to 9.15; booking card from "Uglavnom" (raw 119.80) at out 90.74 to the end, default height
(bottom, 1355): her face is high in the frame and nothing she shows sits at the bottom. `zoom` "punch".

## Title and subtitle

| Field | Text | Where it comes from |
|---|---|---|
| title (cover hook and banner) | NAJBOLJA STVAR ZA SRCE I KRVNE ŽILE | her first sentence, raw 0.93-4.10, and mom's folder name |
| subtitle | Žlica maslinovog ulja natašte | her second sentence, raw 5.74-8.57 |

Rule: **the title raises the question, the subtitle answers it.** The line that names the concrete thing (a food,
an amount, a time of day) is the subtitle; the line that promises a benefit without naming the thing is the title.
A Hermes session chose the reverse ("ŽLICA MASLINOVOG ULJA NATAŠTE" as title): that puts the answer in the big text,
so the cover reads as a tip with no reason to watch, and the hook on the cover no longer matches the sentence she
says while it is on screen. Second check: at least one of the two lines is the sentence she speaks during the
intro, word for word. Jure chose this pair from the options (the recommended one).
