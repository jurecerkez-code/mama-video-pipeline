"""One whisper window in its own process (memory is freed after each window). Reads work/norm.f32 (16 kHz mono float32)."""
import sys, json, numpy as np
a, b, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
srcf = sys.argv[4] if len(sys.argv) > 4 else "work/norm.f32"   # work/raw.f32 = no loudnorm, for re-checks
prompt = sys.argv[5] if len(sys.argv) > 5 else "Prehrana, recept, nutricentarzg.com"
audio = np.fromfile(srcf, dtype=np.float32)[int(a * 16000):int(b * 16000)]
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=2)
segs, _ = m.transcribe(audio, language="hr", word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                       no_repeat_ngram_size=4, initial_prompt=prompt or None)
res = [{"text": s.text, "lp": s.avg_logprob, "words": [{"w": w.word.strip(), "s": w.start + a, "e": w.end + a, "p": w.probability} for w in s.words]} for s in segs]
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
