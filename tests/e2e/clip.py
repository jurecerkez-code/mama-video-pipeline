"""The clip that "mom" records in the whole path test: a drawn woman who speaks in tones.

No picture or voice of a real person belongs in this public repository, so the test makes its own. The drawing passes the
face finder the editor uses (YuNet), so the cover, the chin and the cuts are really measured. Every word is a pair of tones of
its own, and stand_ins/faster_whisper hears which word it is, at the right second and in any window, like Whisper would.

    python tests/e2e/clip.py <folder>      writes DCIM/DJI_001/DJI_<now>_0001_D.MP4 the way the Pocket 3 does
"""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
LOW = [330 + 45 * i for i in range(8)]          # Hz; a word is one low and one high tone (like a telephone key)
HIGH = [860 + 110 * i for i in range(8)]
SENTENCES = ["Zašto smo umorni poslije ručka?", "Kad pojedemo puno bijelog kruha, šećer u krvi naglo naraste.",
             "Zato prvo pojedite povrće, zatim meso, a kruh ostavite za kraj.", "Tako ćete imati energije cijeli dan.",
             "Zapamtite, redoslijed je važan."]
SECOND = ["Koliko vode trebaš popiti?", "Čaša vode prije jela smanji glad.", "Kava i čaj se također broje.",
          "Zapamtite, žeđ nije isto što i glad."]                  # the other part of a series
WORDS = [w for s in SENTENCES + SECOND for w in s.split()]         # 64 pairs of tones is all there is
WORD_S, GAP_S, SENTENCE_S, START_S, END_S = 0.34, 0.09, 0.62, 1.2, 2.4
LOST_S = 0.25          # so much sound is missing after every sentence, as on her phone: the time stamps know it, the samples do not (FACTS A11)


def spoken(sentences=SENTENCES) -> list[dict]:
    """[{"w", "s", "e"}] of the whole recording."""
    out, t = [], START_S
    for sentence in sentences:
        for w in sentence.split():
            out.append({"w": w, "s": round(t, 3), "e": round(t + WORD_S, 3)})
            t += WORD_S + GAP_S
        t += SENTENCE_S
    return out


def tones(word: str) -> tuple[int, int]:
    n = WORDS.index(word)
    return LOW[n % 8], HIGH[n // 8 % 8]


def write_voice(path: Path, words: list[dict]) -> float:
    """The recording: quiet like hers (about -30 LUFS) with the hiss of a room under it. Returns its length."""
    dur = words[-1]["e"] + END_S
    rng = np.random.default_rng(3)
    x = rng.normal(0, 0.0004, int(dur * SR))
    for w in words:
        n = int((w["e"] - w["s"]) * SR)
        t, (lo, hi) = np.arange(n) / SR, tones(w["w"])
        edge = np.minimum(1, np.minimum(t, t[::-1]) / 0.03)
        i = int(w["s"] * SR)
        x[i:i + n] += edge * (0.055 * np.sin(2 * np.pi * lo * t) + 0.045 * np.sin(2 * np.pi * hi * t))
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", ""))
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return dur


def woman(mouth: float, size: tuple[int, int] = (1080, 1920)):
    """A drawn woman at a table; `mouth` from 0 (a closed smile) to 1 (open)."""
    from PIL import Image, ImageDraw, ImageFilter
    k = 2
    s = size[0] * k / 1080
    im = Image.new("RGB", (size[0] * k, size[1] * k), (222, 214, 200))
    d = ImageDraw.Draw(im)

    def box(a, b, c, e): return a * s, b * s, c * s, e * s
    d.rectangle(box(0, 1560, 1080, 1920), fill=(150, 108, 72))
    d.ellipse(box(330, 430, 750, 980), fill=(92, 58, 38))
    d.rounded_rectangle(box(300, 620, 780, 1060), 120 * s, fill=(92, 58, 38))
    d.polygon([(455 * s, 880 * s), (625 * s, 880 * s), (650 * s, 1100 * s), (430 * s, 1100 * s)], fill=(214, 164, 134))
    d.rounded_rectangle(box(200, 1050, 880, 1700), 150 * s, fill=(70, 104, 158))
    d.polygon([(430 * s, 1045 * s), (650 * s, 1045 * s), (540 * s, 1190 * s)], fill=(226, 178, 148))
    d.ellipse(box(385, 500, 695, 940), fill=(236, 190, 160))
    im = im.filter(ImageFilter.GaussianBlur(3 * s))
    shade = Image.new("L", im.size, 0)
    sd = ImageDraw.Draw(shade)
    for x0, y0, x1, y1, v in ((400, 740, 470, 860, 90), (610, 740, 680, 860, 90), (420, 610, 515, 690, 110),
                              (565, 610, 660, 690, 110), (440, 880, 640, 960, 100)):
        sd.ellipse(box(x0, y0, x1, y1), fill=v)
    sd.polygon([(528 * s, 650 * s), (505 * s, 780 * s), (575 * s, 780 * s)], fill=80)
    im = Image.composite(Image.new("RGB", im.size, (196, 128, 104)), im, shade.filter(ImageFilter.GaussianBlur(16 * s)))
    d = ImageDraw.Draw(im)
    d.pieslice(box(372, 455, 708, 720), 180, 360, fill=(92, 58, 38))
    for cx in (467, 613):
        d.ellipse(box(cx - 34, 638, cx + 34, 672), fill=(250, 248, 244))
        d.ellipse(box(cx - 15, 638, cx + 15, 670), fill=(74, 52, 40))
        d.ellipse(box(cx - 7, 646, cx + 7, 662), fill=(10, 10, 12))
        d.arc(box(cx - 38, 630, cx + 38, 690), 195, 345, fill=(52, 34, 26), width=int(6 * s))
        d.arc(box(cx - 46, 596, cx + 46, 660), 205, 335, fill=(84, 54, 38), width=int(9 * s))
    d.arc(box(512, 738, 568, 792), 20, 160, fill=(168, 104, 84), width=int(6 * s))
    low = 880 + 46 * mouth
    d.chord(box(464, 820, 616, low), 12, 168, fill=(178, 62, 66))
    d.chord(box(476, 830, 604, low - 14), 14, 166, fill=(252, 250, 246))
    return im.filter(ImageFilter.GaussianBlur(1.2 * s)).resize(size, Image.LANCZOS)


def make(folder: Path, when: dt.datetime | None = None, sentences=SENTENCES, tint: int = 0) -> Path:
    """The clip and its sidecars where the Pocket 3 puts them. `tint` changes the picture, so two clips are never the same file."""
    when = when or dt.datetime.now()
    d = Path(folder) / "DCIM" / "DJI_001"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"DJI_{when:%Y%m%d%H%M%S}_0001_D.MP4"
    tmp = Path(folder).parent / f"clip-{when:%H%M%S}-{tint}"
    tmp.mkdir(parents=True, exist_ok=True)
    words = spoken(sentences)
    dur = write_voice(tmp / "voice.wav", words)
    for i, m in enumerate((0.0, 0.45, 0.9)):
        im = woman(m)
        if tint:
            im.paste((60 + 40 * tint % 180, 120, 90), (0, 0, 1080, 40))
        im.save(tmp / f"m{i}.png")
    lines, t = [], 0.0                       # the mouth moves while she speaks
    for w in words:
        if w["s"] - t > 0.001:
            lines += ["file m0.png", f"duration {w['s'] - t:.3f}"]
        third = (w["e"] - w["s"]) / 3
        lines += [x for i in (1, 2, 1) for x in (f"file m{i}.png", f"duration {third:.3f}")]
        t = w["e"]
    lines += ["file m0.png", f"duration {dur - t:.3f}", "file m0.png"]
    (tmp / "list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    ends = [w["e"] + 0.25 for w in words if w["w"][-1] in ".?!"][:-1]
    lost = "+".join(f"between(t,{t:.3f},{t + LOST_S - 0.005:.3f})" for t in ends)
    part = d / "clip.part"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-i", str(tmp / "voice.wav"),
                    "-vf", "fps=30,noise=alls=4:allf=t,format=yuv420p", "-af", f"asetnsamples=n=480:p=0,aselect='not({lost})'",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-c:a", "aac",
                    "-b:a", "192k", "-t", f"{dur:.3f}", "-f", "mp4", str(part)], check=True)
    part.replace(out)
    out.with_suffix(".LRF").write_bytes(b"small copy for the camera's own screen")
    out.with_suffix(".WAV").write_bytes(b"the camera's own microphones, when a wireless one is connected")
    return out


def captions_off(video: Path, said: list[dict]) -> list[tuple[float, str]]:
    """How many seconds after the beginning of its tones each word comes on the screen of the finished video; minus: before it.
    said: work/captions.json. Listens to the video itself, so whatever happened to the sound on the way counts."""
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-af", "aresample=async=1:min_hard_comp=0.01", "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, np.float32)
    t, out = np.arange(480) / 16000, []
    for w in said:
        if w["w"] not in WORDS:                      # a title or a corrected word has no tones
            continue
        both = [np.exp(-2j * np.pi * f * t) * np.hanning(480) for f in tones(w["w"])]
        at = np.arange(max(0.0, w["s"] - 0.8), w["s"] + 0.8, 0.01)
        level = np.array([min(abs(np.dot(x, b)) for b in both) if len(x := a[int(q * 16000):int(q * 16000) + 480]) == 480 else 0.0 for q in at])
        out.append((round(float(w["s"] - at[int(np.argmax(level > level.max() / 2))] - 0.015), 3), w["w"]))
    return out


if __name__ == "__main__":
    print(make(Path(sys.argv[1])))
