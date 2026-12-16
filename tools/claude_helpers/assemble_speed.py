"""assemble with speed: like mama_video.assemble, plus per segment speed and 'whole' regions, for recipe videos.

Usage: python3 assemble_speed.py <base_dir> <out_dir> '[[s, e, speed, whole], ...]'
  s, e   source seconds in <base_dir>/src.mp4 (cut only in silences or where nothing moves)
  speed  1 = normal; 2 or 3 = sped up b-roll (video setpts/speed, audio atempo at low volume). Words inside are dropped.
  whole  true = nothing inside the segment is cut (b-roll you picked on purpose): its energy regions stay so captions snap to the
         real speech, and every gap inside it is written to <out_dir>/keep_pauses.json for the config. (One region per segment
         looked simpler but snap() then stretches the words over the whole segment: captions run seconds late.)
         false = keep the energy regions from analyze (talking parts: pauses still get cut). Sped segments are always whole.
Then config: "src": "src.mov", "start": 0, "end": <printed length>; set "clean_regions": false when whole b-roll segments
have quiet tails that must stay.
"""
import sys, os, json
sys.path.insert(0, os.path.expanduser("~/mama"))
from mama_video import run


def atempo(k):
    f = []
    while k > 2.0: f.append("atempo=2.0"); k /= 2.0
    f.append(f"atempo={k:.4f}"); return ",".join(f)


def assemble_speed(base, out, segs):
    os.makedirs(f"{out}/work", exist_ok=True); ins, fc = [], []
    segs = [list(x) + [1, False][len(x) - 2:] if len(x) < 4 else list(x) for x in segs]
    for i, (s, e, k, whole) in enumerate(segs):
        ins += ["-ss", f"{s}", "-t", f"{e - s}", "-i", f"{base}/src.mp4"]
        a = f"[{i}:a]asetpts=PTS-STARTPTS" + (f",{atempo(k)},volume=0.4" if k != 1 else "") + f",aresample=48000[a{i}]"
        fc.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{k},fps=30[v{i}];{a}")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-r", "30", "-c:a", "pcm_s16le", f"{out}/src.mov"])
    tr = json.load(open(f"{base}/work/tr.json", encoding="utf-8")); rg = json.load(open(f"{base}/work/regions.json", encoding="utf-8"))
    words, regs, keep, off = [], [], [], 0.0
    for s, e, k, whole in segs:
        L = (e - s) / k
        if k == 1:
            for seg in tr:
                for w in seg["words"]:
                    if s <= (w["s"] + w["e"]) / 2 <= e: words.append({**w, "s": max(s, w["s"]) - s + off, "e": min(e, w["e"]) - s + off})
        else:
            lost = [w["w"] for seg in tr for w in seg["words"] if s <= (w["s"] + w["e"]) / 2 <= e]
            if lost: print(f"WARNING sped segment {s}-{e} drops words: {' '.join(lost)}")
        if k != 1: regs.append([off, off + L])
        else:
            mine = [[max(a, s) - s + off, min(b, e) - s + off] for a, b in rg["regions"] if min(b, e) - max(a, s) > 0.1]
            if whole and not mine: mine = [[off, off + L]]
            regs += mine
            if whole:   # keep every gap inside this segment: energy regions stay (captions snap to real speech), nothing is cut
                edges = [off] + [x for r in mine for x in r] + [off + L]
                keep += [[round(edges[i], 3), round(edges[i + 1], 3)] for i in range(0, len(edges), 2) if edges[i + 1] - edges[i] > 0.01]
        print(f"{off:7.2f}-{off + L:7.2f}  src {s:7.2f}-{e:7.2f}  x{k}{'  whole' if whole or k != 1 else ''}")
        off += L
    json.dump([{"text": "", "words": words}], open(f"{out}/work/tr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({**rg, "regions": regs, "duration": off}, open(f"{out}/work/regions.json", "w", encoding="utf-8"))
    json.dump(keep, open(f"{out}/keep_pauses.json", "w", encoding="utf-8"))   # paste into config keep_pauses
    print(f"{out}: {off:.2f}s, {len(words)} words; use src.mov, start 0, end {off:.2f}")


if __name__ == "__main__":
    assemble_speed(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]))
