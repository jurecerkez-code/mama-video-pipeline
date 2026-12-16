#!/usr/bin/env python3
"""E21: is this recording mirrored? Reads the text in the picture (a diploma on the wall, print on her shirt) as it is
and flipped, and compares. Her phone recorded mirrored for months and two approved videos went out with a diploma that
reads AMOLPID, because nobody looks at the wall.

    python mirror.py src.mp4   ->   {"verdict": "mirrored" | "normal" | "unknown", "normal": 0, "flipped": 55, "words": [...]}

"unknown" is the usual answer when there is no text in the frame, and changes nothing. The text reader is RapidOCR
(PP-OCR models inside the wheel, runs on onnxruntime, which faster-whisper already brings; nothing leaves the machine).
Without it the answer is "unknown" too.
"""
import json
import re
import subprocess
import sys

import numpy as np

W, H = 1080, 1920
AT = (0.04, 0.17, 0.33, 0.5, 0.67, 0.83)   # shares of the length
MIN_SCORE = 12      # letters times confidence, about two words of six letters
CLEAR = 3           # one direction must read at least this many times better than the other


def frame(src, t):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf",
                          f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3) if len(raw) == W * H * 3 else None


def sharpen(im):
    """Faint print on cloth is only readable with more local contrast (the GUESS shirt, golden video 4)."""
    import cv2
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
    lab[..., 0] = cv2.createCLAHE(3.0, (8, 8)).apply(lab[..., 0])
    im = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    return cv2.addWeighted(im, 1.6, cv2.GaussianBlur(im, (0, 0), 2), -0.6, 0)


def words(read, im):
    """[(letters only, confidence)] for every text of 4 letters or more that the reader is sure of."""
    found = []
    for crop in (im, im[H // 2:]):          # the whole frame, and the lower half closer (her shirt)
        for item in read(np.ascontiguousarray(crop))[0] or []:
            text, conf = re.sub(r"[^A-Za-zČĆŠŽĐčćšžđ]", "", item[1]), float(item[2])
            if len(text) >= 4 and conf >= 0.8:
                found.append((text, conf))
    return found


def verdict(normal, flipped):
    if flipped >= MIN_SCORE and flipped >= CLEAR * normal:
        return "mirrored"
    if normal >= MIN_SCORE and normal >= CLEAR * flipped:
        return "normal"
    return "unknown"


def check(src, read=None):
    if read is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except Exception as exc:  # noqa: BLE001 - not installed, or a system library is missing
            return {"verdict": "unknown", "normal": 0, "flipped": 0, "words": [], "note": f"no text reader: {exc}"}
        read = RapidOCR()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout or 0)
    got = {"normal": [], "flipped": []}
    for share in AT:
        im = frame(src, dur * share)
        if im is None:
            continue
        for look in (im, sharpen(im)):
            got["normal"] += words(read, look)
            got["flipped"] += words(read, look[:, ::-1])
    score = {k: round(sum(len(t) * c for t, c in v)) for k, v in got.items()}
    v = verdict(score["normal"], score["flipped"])
    best = got["flipped" if v == "mirrored" else "normal"]
    return {"verdict": v, **score, "words": list(dict.fromkeys(t for t, _ in best))[:10]}


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1]), ensure_ascii=False))
