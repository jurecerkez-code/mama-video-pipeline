# Croatian transcription: which model hears mom best

Run on 2026-12-01 in the cloud workspace (2 CPU cores, CPU only, int8, faster whisper 1.2.1, `language="hr"`, beam 5, word timestamps, the editor's short `initial_prompt`). Input: the raw recordings of 4 of mom's videos from Jure's laptop (histamin, eksplozija, biljni proteini, masnoće 1), 7.4 minutes of speech in total. They were recorded on a phone, not on the Pocket 3.

## Result

| Model | WER | CER | Time per minute of audio | Verdict |
|---|---|---|---|---|
| **`5roop/whisper-large-v3-ParlaSpeech-HR`** (large-v3 fine tuned on Croatian parliament speech, CC BY SA 4.0) | **4.6 %** | **1.6 %** | 0.9 min | best on her voice; writes ije/je correctly |
| `openai/whisper-large-v3` (today's editor) | 6.9 % | 2.1 % | 1.2 min | close second; misses ije/je (diabetes, životinski) |
| `openai/whisper-large-v3-turbo` | 11.1 % | 5.4 % | 0.6 min | fast, clearly worse |
| `GoranS/whisper-large-v3-turbo-hr-parla` | 12.5 % | 8.5 % | 0.4 min | repeats phrases in loops |
| `BuzzASR/croatian` | 15.4 % | 7.9 % | 1.0 min | glues words together |

WER per video, best model: histamin 1.1 %, eksplozija 7.9 %, biljni proteini 4.0 %, masnoće 5.5 %.

The two models with the best published Croatian numbers (GoranS, BuzzASR) were the worst on mom's voice. Published benchmarks are read speech from other people; only her own recordings decide.

## What the remaining errors are

- **Foreign and brand words**: ghee, chia, Banting. No model gets them; the glossary, the script and Hermes fix them.
- **Similar sounding words**: "u spomen na" heard as "uz spomena", "napitci" as "napitice", "suncokretovo" as "suncukretovo".
- **Invented words in silence** (every model did it at least once): "hvala" after her last word, a sentence repeated at the end with all its words on the same timestamp, and with a long glossary prompt one model looped "hvala lijepa" a dozen times.

## Glossary test

A longer `initial_prompt` with her recurring terms (dijabetes, preddijabetes, životinjski, mliječni, ghee, chia, ...) cut large-v3's errors on eksplozija from 12.1 % to 5.5 %, but made the best model loop "hvala lijepa" on histamin. A glossary helps only together with the hallucination guards below. (The large-v3 glossary run finished 2 of 4 videos; the workspace ran out of memory on the rest.)

## What this changes

1. Editor change E2: default model `5roop/whisper-large-v3-ParlaSpeech-HR`, converted with `ct2-transformers-converter --quantization int8`; its own repository has no usable `tokenizer.json`, so the converter step copies the standard large-v3 tokenizer (identical vocabulary of 51,866 tokens). large-v3 stays the fallback.
2. Hallucination guards in `analyze`: `vad_filter=True`, `condition_on_previous_text=False`, `hallucination_silence_threshold`; plus a gate check that rejects repeated phrases and words that start after her last speech region.
3. The gate check "every caption word confirmed" stays: about 1 word in 20 is still wrong before the script and Hermes.

## Limits of this test, and what Block 1.3 adds

- The reference transcripts were written from the model outputs and her scripts by an agent that cannot listen to audio. Where models disagreed, the reference followed the script, the majority, and the word timings. Because the reference started from large-v3's text, it favours large-v3, so the winner's lead is if anything understated.
- 4 videos, phone audio. Block 1.3 repeats the test on the golden set with references Jure corrects while listening, and on Pocket 3 audio from Block 5.3, with and without the DJI Mic 2.

No audio or transcript of mom is stored in this repository.
