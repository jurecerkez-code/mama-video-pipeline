"""Compare candidate phrasings for one window by whisper avg_logprob (higher wins). Raw audio, no loudnorm.
Usage: python3 prompt_test.py <work/raw.f32> <start> <end> "<prompt 1>" "<prompt 2>" ..."""
import sys, numpy as np
from faster_whisper import WhisperModel
f, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
audio = np.fromfile(f, dtype=np.float32)[int(a * 16000):int(b * 16000)]
m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=2)
for p in [""] + sys.argv[4:]:
    segs, _ = m.transcribe(audio, language="hr", beam_size=5, condition_on_previous_text=False, initial_prompt=p or None)
    segs = list(segs); lp = np.mean([s.avg_logprob for s in segs]) if segs else -9
    print(f"{lp:6.3f}  [{p or 'no prompt'}]  ->  {' '.join(s.text.strip() for s in segs)}", flush=True)
