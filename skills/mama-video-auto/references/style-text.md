# Style: text

Measured on the approved acne video (12 Dec 2026).

## On screen

| Field | Value | Rule |
|---|---|---|
| Hook (intro title, cover) | ŠTO MLADE TJERA U OČAJ? | her own first sentence when it is a question that the video answers; uppercase, at most 2 lines |
| Intro subtitle (green pill) | Akne, šećer i crijeva | topic + the two causes she names, 3 to 4 words, sentence case |
| Banner title | ŠTO MLADE TJERA U OČAJ? | always the same text as the hook |
| Banner subtitle | Akne, šećer i crijeva | always the same text as the intro subtitle |
| Intro ends on (`until_word`) | Akne. | the punchline after her opening question; intro lasts until output 3.96 s (word end + 0.25) |
| Name tag | output 3.96 to 8.96 s | 5 s from the end of the intro |
| Booking card word (`card_from_word`) | Prije | the first word of her last sentence; card from output 105.09 s to the end (13.31 s) |
| Tags on the cover | none | no props in a talking head |

## Word fixes

Fixes change only what Whisper got wrong or what standard spelling requires; her grammar stays where she said it that way.

| Source s | Whisper wrote | Video shows | Kind | How it was decided |
|---|---|---|---|---|
| 4.3 | tjera očaj? | tjera u očaj? | missing word | prompt test tied (-0.130 without "u", -0.134 with); "u" is required by the grammar; listed for mom |
| 12.4 | lolijih žljezda. | lojnih žlijezda. | Whisper error | the only real word; spelling ije |
| 19.5 | vaniti. | van. | Whisper error | prompt test -0.121 against -0.156 unprompted |
| 24.4 | se akne. | se akna. | grammar choice | prompt test -0.152 against -0.160; listed for mom |
| 29.1 | žljeza? | žlijezda? | Whisper error | spelling |
| 34.8 | prehranu. | prehrana. | grammar choice | subject of "najčešći su"; listed for mom |
| 40.6 | akre. | akni. | Whisper error | the only real word |
| 55.3 | učenje izulina. | lučenje inzulina | Whisper error | prompt test -0.026 against -0.084 unprompted; period removed, the sentence goes on |
| 56.5 | Izulin sličan hormona rasta. | i inzulinu sličnog hormona rasta. | Whisper error | same prompt test (-0.026) |
| 75.1 | završaju | završavaju | dialect to standard | prompt test tied (-0.118 against -0.117 for "završe"); listed for mom |
| 79.2 | odakri. | od akni. | Whisper error | prompt test -0.118 against -0.134 unprompted |
| 81.8, 89.7, 94.2, 100.2 | crjeva, crjeva, crjevima., crjeva, | crijeva, crijeva, crijevima., crijeva, | spelling | ije |
| 122.4 | poslaću | poslat ću | dialect to standard spelling | same sound, standard Croatian writes two words |
| 127.1 | priroda | prirodan | Whisper error | unprompted window gave "prirodan" |
| 146.0 | Hvala što pratite kanal. | (deleted) | Whisper phantom | after her last word, she says nothing |

Kept as she said it although not standard: "upali folikula dlake" (all three windows heard "folikula"), "toksicirati" (unprompted -0.076 beat "intoksicirati" -0.111), "kod akne".

Prompt test = the same raw window (8 s or more, no loudnorm) transcribed with each candidate as `initial_prompt`; higher `avg_logprob` wins; a difference under 0.01 is a tie and the grammar decides.
