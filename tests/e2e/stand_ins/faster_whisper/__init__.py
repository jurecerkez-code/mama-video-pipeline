"""Hears the tones of tests/e2e/clip.py the way the real package hears her: words with seconds, in whatever window it gets.

Only the test's own Python finds this folder (whole_path.py puts it on the path); nothing is installed."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import clip  # noqa: E402

WORDS = [w for s in clip.SENTENCES for w in s.split()]
BY_TONES = {clip.tones(w): w for w in reversed(WORDS)}


def hear(audio: np.ndarray, sr: int = 16000) -> list[tuple[str, float, float]]:
    hop = sr // 100
    n = len(audio) // hop
    if not n:
        return []
    level = np.sqrt((audio[:n * hop].reshape(n, hop) ** 2).mean(1))
    loud = level > max(level.max() * 0.12, 1e-4)
    out, i = [], 0
    while i < n:
        if not loud[i]:
            i += 1
            continue
        j = i
        while j < n and loud[j]:
            j += 1
        if j - i >= 12:
            piece = audio[i * hop:j * hop] * np.hanning((j - i) * hop)
            spec, freq = np.abs(np.fft.rfft(piece, 1 << 16)), np.fft.rfftfreq(1 << 16, 1 / sr)

            def peak(tones):
                return max(tones, key=lambda f: spec[(freq > f - 12) & (freq < f + 12)].max())
            word = BY_TONES.get((peak(clip.LOW), peak(clip.HIGH)))
            if word:
                out.append((word, i / 100, j / 100))
        i = j
    return out


class WhisperModel:
    def __init__(self, name, **kw):
        self.name = name

    def transcribe(self, audio, **kw):
        found, sentence, segments = hear(np.asarray(audio, dtype=np.float32)), [], []
        for w, s, e in found:
            sentence.append(SimpleNamespace(word=" " + w, start=s, end=e, probability=0.96))
            if w[-1] in ".?!":
                segments.append(sentence)
                sentence = []
        segments += [sentence] if sentence else []
        return iter([SimpleNamespace(start=x[0].start, end=x[-1].end, text="".join(w.word for w in x), words=x) for x in segments]), None
