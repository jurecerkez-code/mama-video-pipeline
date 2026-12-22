"""Makes client/ui/ready.wav: three soft rising notes (C5, E5, G5), clearly different from the two notes that say
"you can unplug the camera" (D24). Run it again only to change the sound."""
import math
import struct
import wave
from pathlib import Path

RATE = 44100
NOTES = [(523.25, 0.0), (659.25, 0.22), (783.99, 0.44)]
LENGTH = 2.4


def sample(t: float) -> float:
    v = 0.0
    for f, start in NOTES:
        x = t - start
        if x <= 0:
            continue
        env = min(1.0, x / 0.015) * math.exp(-x * 2.6)
        v += env * (math.sin(2 * math.pi * f * x) + 0.18 * math.sin(4 * math.pi * f * x))
    return v * min(1.0, (LENGTH - t) / 0.2)


out = Path(__file__).resolve().parents[1] / "client/ui/ready.wav"
raw = [sample(i / RATE) for i in range(int(RATE * LENGTH))]
k = 0.42 / max(map(abs, raw))
with wave.open(str(out), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(b"".join(struct.pack("<h", int(v * k * 32767)) for v in raw))
print(out, out.stat().st_size)
