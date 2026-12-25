"""mama_video.analyze for long sources: whisper large-v3 on the whole file gets OOM killed above about 4 min (8 GB box).
Same outputs (work/regions.json, work/tr.json, contact sheets), but transcribes in windows of at most ~70 s cut in silences,
each window in its own process (whisper_win.py) so memory is freed; finished windows are kept (work/win_i.json) and skipped on a rerun."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.expanduser("~/mama"))
import numpy as np
from mama_video import pcm, envelope, regions, run, timed

src = sys.argv[1]; MAXW = float(sys.argv[2]) if len(sys.argv) > 2 else 70
os.makedirs("work", exist_ok=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
db = envelope(src); p10 = float(np.percentile(db, 10)); th = round(p10 + 11)
reg = regions(db, th)
json.dump({"threshold": th, "noise_floor": p10, "regions": reg, "duration": dur}, open("work/regions.json", "w", encoding="utf-8"))
# window cuts in the middle of the longest gaps
cuts = [0.0]
while dur - cuts[-1] > MAXW:
    lo, hi = cuts[-1] + 25, cuts[-1] + MAXW
    gaps = [(reg[k + 1][0] - reg[k][1], (reg[k][1] + reg[k + 1][0]) / 2) for k in range(len(reg) - 1) if lo < (reg[k][1] + reg[k + 1][0]) / 2 < hi]
    cuts.append(max(gaps)[1] if gaps else hi)
cuts.append(dur)
audio = pcm(src, af="loudnorm"); audio.tofile("work/norm.f32"); out = []
for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
    wf = f"work/win_{i}.json"
    if not os.path.exists(wf):   # resumable: a finished window is not transcribed again
        r = subprocess.run([sys.executable, os.path.expanduser("~/mama/whisper_win.py"), str(a), str(b), wf])
        if r.returncode: print(f"window {a:.1f}-{b:.1f} FAILED ({r.returncode})", flush=True); continue
    for s in json.load(open(wf, encoding="utf-8")):
        out.append({"text": s["text"], "words": s["words"]})
        print(f"[{s['words'][0]['s'] if s['words'] else a:6.2f}]" + " ".join(w["w"] + (f"(?{w['p']:.2f})" if w["p"] < 0.8 else "") for w in s["words"]), flush=True)
out = timed(src, [s for s in out if s["words"]])      # E43: every word where she says it (needs `word_times.py fetch` once)
json.dump(out, open("work/tr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
gaps = [(round(reg[k][1], 2), round(reg[k + 1][0], 2)) for k in range(len(reg) - 1) if reg[k + 1][0] - reg[k][1] > 0.3]
print(f"\nwindows {[round(c, 1) for c in cuts]}\nduration {dur:.2f}s  noise floor {p10:.1f} dB  threshold {th} dB")
print(f"speech from {reg[0][0]:.2f} to {reg[-1][1]:.2f}")
print("pauses > 0.3 s:", gaps)
for name, ss, t in [("start", 0, 4), ("end", max(0, dur - 5), 5)]:
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(t), "-i", src, "-vf",
         "fps=5,scale=120:-1,drawtext=text='%{pts\\:hms}':x=3:y=3:fontsize=13:fontcolor=yellow:box=1:boxcolor=black,tile=10x2",
         "-frames:v", "1", f"work/sheet_{name}.png"])
print("contact sheets: work/sheet_start.png work/sheet_end.png")
