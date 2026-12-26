"""The gate (ARCHITECTURE section 7). `mamactl submit <job>` runs these checks instead of trusting Hermes.

Rule and measurement checks are here. The image questions for the vision model come next (they need
NEBIUS_API_KEY in the .env); until then submit refuses to mail a job rather than mailing it unchecked.
"""
from __future__ import annotations

import json
import re
import smtplib
import ssl
import subprocess
from email.message import EmailMessage
from pathlib import Path

import jsonschema

from . import config, corrections, llm, words

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "contracts" / "edit_decision.schema.json"


# The same signs as the editor's broken_letters (E24): what č, ć, đ, š and ž become through a wrong encoding.
BROKEN = set("ÄÅäåĹĺĽľŒœŚśŤťżŻˇ˝†‡")


def broken_text(job: Path, cfg: dict) -> str:
    """The first word with broken letters anywhere the viewer reads: title, subtitle, intro, recipe notes and the
    captions as the render drew them (work/subs.ass, else work/captions.json). Checked here too, so a video from an
    editor without E24 cannot go out with "MOĹ˝DA" in the title."""
    texts = [str(cfg.get(k, "")) for k in ("title", "subtitle", "series")]
    texts += [str((cfg.get("intro") or {}).get(k, "")) for k in ("title", "sub")]
    texts += [str(n.get("text", "")) for n in cfg.get("notes") or [] if isinstance(n, dict)]
    for name in ("subs.ass", "captions.json"):
        try:
            texts.append((job / "work" / name).read_text(encoding="utf-8"))
            break
        except (OSError, UnicodeDecodeError):
            continue
    return next((w for t in texts for w in re.split(r"[\s,{}\\]+", t) if BROKEN & set(w)), "")


def words_of(text: str) -> list[str]:
    return [w for w in re.findall(r"[\wčćžšđČĆŽŠĐ]+", text.lower()) if w]


def transcript_words(job: Path) -> list[dict]:
    return [w for seg in json.loads((job / "work" / "tr.json").read_text(encoding="utf-8")) for w in seg["words"]]


def keep_words(cfg: dict, tw: list[dict]) -> list[dict]:
    """The words actually on screen: between start and end after the fixes are applied."""
    out = []
    fixes = cfg.get("fixes") or []
    for w in tw:
        if not (cfg["start"] <= w["s"] <= cfg["end"]):
            continue
        out.append(w)
    return out


def apply_fixes(tokens: list[dict], fixes: list[dict]) -> list[dict]:
    """The tokens as the viewer sees them: a fix replaces a run, timings spread over the new words.

    A fix with an empty `to` deletes, which is how Whisper's invented "Hvala što pratite kanal" goes away.
    """
    seq = [dict(t) for t in tokens]
    bare = lambda ws: [w.strip("\"„“.,:;?!") for w in ws]
    for f in fixes:
        src, dst = f.get("from") or [], f.get("to") or []
        if not src:
            continue
        only = None
        if f.get("near") is not None:       # a caption mom corrected: the one nearest to that second, like the editor does it
            runs = [i for i in range(len(seq) - len(src) + 1) if bare(s["w"] for s in seq[i:i + len(src)]) == bare(src)]
            only = min(runs, key=lambda i: abs(seq[i]["s"] - f["near"]), default=-1)
        i = 0
        while i <= len(seq) - len(src):
            same = bare(s["w"] for s in seq[i:i + len(src)])
            if same == bare(src) and seq[i]["s"] >= f.get("after", -1) and only in (None, i):
                s0, e0 = seq[i]["s"], seq[i + len(src) - 1]["e"]
                n = max(1, len(dst))
                step = (e0 - s0) / n
                seq[i:i + len(src)] = [{"w": w, "s": s0 + j * step, "e": s0 + (j + 1) * step, "p": 1.0}
                                       for j, w in enumerate(dst)]
                if only is not None:
                    break
                i += n
            else:
                i += 1
    return seq


HOLD = "Hermes je poslao hold"
WISH = 0.35      # less than this share of her text is said in the video: it is no script


def on_screen(cfg: dict, dec: dict, shown: list[dict]) -> list[str]:
    """Every text the viewer reads, for the dictionary: captions, title, subtitle, recipe notes, tags and graphics."""
    out = [" ".join(t["w"] for t in shown), str(cfg.get("title", "")), str(cfg.get("subtitle", ""))]
    out += [str(n.get("text", "")).replace("\\N", " ") for n in cfg.get("notes") or [] if isinstance(n, dict)]
    out += [str(t.get(k, "")) for t in (cfg.get("intro") or {}).get("tags") or [] for k in ("text", "note")]

    def texts(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("text", "big", "unit") or isinstance(v, (dict, list)):
                    yield from texts(v)
        elif isinstance(x, list):
            for v in x:
                yield from texts(v)
        elif isinstance(x, str):
            yield x
    return out + list(texts(cfg.get("graphics") or []))


def lone_texts(cfg: dict) -> list[str]:
    """What stands on the picture by itself, one line each: title, the line under it, boxes, cards ("60 % masnoća u mozgu")."""
    out = [str(cfg.get("title", "")), str(cfg.get("subtitle", ""))]
    out += [str(n.get("text", "")).replace("\\N", " ") for n in cfg.get("notes") or [] if isinstance(n, dict)]
    out += [str(t.get("text", "")) for t in (cfg.get("intro") or {}).get("tags") or [] if t.get("text") != cfg.get("series")]
    for g in cfg.get("graphics") or []:
        for part in [g, g.get("left"), g.get("right"), *(g.get("items") or [])] if isinstance(g, dict) else []:
            if isinstance(part, dict):
                out.append(" ".join(str(part[k]) for k in ("big", "unit", "text") if part.get(k)))
    return [x for x in out if x.strip()]


def dropped(cfg: dict, t: dict) -> bool:
    return any(a <= (t["s"] + t["e"]) / 2 <= b for a, b in cfg.get("drop") or [])


def confirmed(job: Path, dec: dict, env: dict) -> set[str]:
    """Words that are right although a dictionary or a model may not know them: Hermes read them, she wrote them, or the
    text she attached has them."""
    written = list(env.get("scripts") or [])
    pril = job / "package" / "prilozi"
    if pril.is_dir():
        written += [p.read_text(encoding="utf-8", errors="ignore") for p in pril.glob("*.txt")]
    return ({w.strip("\"„“.,:;?!").lower() for w in dec.get("checked_words") or []} | set(words_of(" ".join(written)))
            | words.learned(job.parents[1]))


def doubts(job: Path, env: dict) -> list[str]:
    """What the model finds odd when it reads the captions as a text (words.misheard). Asked once, before the render."""
    if env.get("MAMA_VLM_GATE") != "1":
        return []
    try:
        cfg, dec = (json.loads((job / n).read_text(encoding="utf-8")) for n in ("config.json", "decision.json"))
        shown = [t for t in apply_fixes(keep_words(cfg, transcript_words(job)), cfg.get("fixes") or []) if not dropped(cfg, t)]
        said = " ".join(t["w"] for t in shown)
        odd = words.misheard(said, confirmed(job, dec, env), env)
        texts = words.screen(said, lone_texts(cfg), env)
    except (llm.ModelUnavailable, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"[{job.name}] titlovi nisu dodatno pročitani: {exc}", flush=True)
        return []
    return [f"možda krivo čuta riječ: \"{x['word']}\", možda \"{x['should_be']}\" ({x['why']}). Ako je krivo, ispravi u fixes; "
            f"ako je dobro, dodaj je u checked_words" for x in odd] + \
           [f"natpis na slici \"{x['text']}\": {x['why']}, možda \"{x['should_be']}\". Ispravi ga i u decision.json i u config.json, ili u "
            f"notes_for_jure napiši zašto je dobar" for x in texts]


def check_decision(job: Path, cfg: dict, dec: dict, env: dict) -> list[str]:
    """What can be judged before a render: the decision, the words and the letters. The worker asks it before it spends an
    hour, and `check` asks it again on the finished video."""
    reasons: list[str] = []
    if dec.get("hold"):
        reasons.append(HOLD + ": " + (dec.get("hold_reason") or "bez razloga"))
        return reasons
    if cfg.get("provisional"):
        reasons.append("config.json je još privremen iz faze candidates, Hermes ga nije napisao")
    try:
        # graphics are left out of this check: a bad one was already left out of the picture by gfx.py (E22)
        jsonschema.validate({k: v for k, v in dec.items() if k != "graphics"}, json.loads(SCHEMA.read_text(encoding="utf-8")))
    except jsonschema.ValidationError as exc:
        reasons.append(f"decision.json ne prolazi shemu: {exc.message} ({'/'.join(map(str, exc.path))})")
    if not cfg.get("title"):
        reasons.append("config.json nema naslov")
    if dec.get("title") != cfg.get("title") or dec.get("subtitle") != cfg.get("subtitle"):
        reasons.append("config.json i decision.json se ne slažu u naslovu ili podnaslovu")
    bad = broken_text(job, cfg)
    if bad:
        reasons.append(f"pokvarena slova (kodiranje), video ne smije van: {bad}")

    reg = json.loads((job / "work" / "regions.json").read_text(encoding="utf-8"))["regions"]
    speech = sum(e - s for s, e in reg if cfg["start"] <= s <= cfg["end"])
    if speech < 5:
        reasons.append(f"u videu ima samo {speech:.1f} s govora")

    tw = transcript_words(job)
    said = keep_words(cfg, tw)
    tokens = [t for t in said if not dropped(cfg, t)]
    if not tokens:
        reasons.append("nijedna riječ iz transkripta nije unutar start i end")
        return reasons
    if tokens[-1]["e"] > cfg["end"] + 0.01:
        reasons.append("zadnja riječ pada poslije end")

    script = " ".join((env.get("scripts") or []))
    shown = apply_fixes(tokens, cfg.get("fixes") or [])
    if script.strip():
        want = set(words_of(script))
        # what was taken out on purpose (drop) was still said: a cough or a sentence mom cut is not a skipped script
        got = set(words_of(" ".join(t["w"] for t in shown + [t for t in said if dropped(cfg, t)])))
        share = len(want & got) / max(1, len(want))
        # She types wishes into the same field ("izbaci dio gdje tata kašlje", the order of the clips). Hardly a word of a
        # wish is in the video; a script with skipped sentences is still mostly there.
        if WISH < share < 0.70:
            reasons.append(f"pokrivenost skripte je {share:.0%} (mama je preskočila rečenice)")

    fixed = {s.strip("\"„“.,:;?!").lower() for f in cfg.get("fixes") or [] for s in f.get("from") or []}
    checked = {w.lower() for w in dec.get("checked_words") or []}
    script_words = set(words_of(script))
    for t in shown:
        if t["p"] < 0.5:
            w = t["w"].strip("\"„“.,:;?!").lower()
            if w not in fixed and w not in checked and w not in script_words:
                reasons.append(f"nesigurna riječ na ekranu: {t['w']} (p {t['p']:.2f})")

    sure = confirmed(job, dec, env)
    strange = words.unknown(on_screen(cfg, dec, shown), sure)
    if strange:
        reasons.append("nema u hrvatskom rječniku: " + ", ".join(strange[:12]) + ". Krivo napisanu ispravi u fixes (ili u "
                       "naslovu i natpisu), točnu dodaj u checked_words")
    wrong = [w for w in words.misspelt(on_screen(cfg, dec, shown), sure) if w not in strange]
    if wrong:
        reasons.append("krivo napisano (d, z i b ispred p, t, k pišu se t, s, p: potkožno, ispekao, optužilo): " + ", ".join(wrong[:12]))
    again = corrections.glossary(job.parents[1])
    for t in shown:
        w = t["w"].strip("\"„“.,:;?!").lower()
        if w in again and w not in {str(x).lower() for x in dec.get("checked_words") or []}:
            reasons.append(f"ova riječ je već jednom ispravljena: \"{w}\" u \"{again[w]}\"; ispravi je u fixes ili je potvrdi u checked_words")
            again.pop(w)

    flat = [t["w"].strip("\"„“.,:;?!").lower() for t in shown]
    for i in range(len(flat) - 5):
        if flat[i:i + 3] == flat[i + 3:i + 6]:
            reasons.append("ponavlja se isti izraz tri puta: " + " ".join(flat[i:i + 3]))
            break
    last_speech = max(e for _s, e in reg)
    late = [t["w"] for t in shown if t["s"] > last_speech + 0.05]
    if late:
        reasons.append("riječi poslije zadnjeg govora: " + " ".join(late[:8]))
    reasons += not_said(job, dec)
    reasons += too_long(job, cfg)
    return reasons


def _said(job: Path) -> dict:
    """work/said.json (editor E47 to E49): the captions and the cut against what she says. Empty in a new version of a video that is out:
    there only what was asked for changes, and what mom writes into a caption is right."""
    from . import versions
    try:
        found = json.loads((job / "work" / "said.json").read_text(encoding="utf-8"))
        return found if isinstance(found, dict) and not versions.latest(job) else {}
    except (OSError, ValueError):
        return {}


def not_said(job: Path, dec: dict) -> list[str]:
    """What stands on the screen is what she says, and the video ends when she has finished. On 26 Dec 2026 Jure saw both go wrong in one
    video: Hermes had put a word she says at the beginning of the sentence at its end, and the tasting was recorded and not shown."""
    found, sure, out = _said(job), {w for x in dec.get("checked_words") or [] for w in words_of(str(x))}, []
    for x in found.get("text") or []:
        a, b = words_of(x["said"]), words_of(x["shown"])
        odd = [w for w in dict.fromkeys(a + b) if a.count(w) != b.count(w)] or b          # only the order is wrong: all of them
        if set(odd) <= sure:
            continue
        out.append(f"na ekranu ne piše što ona kaže ({x['at']}): piše \"{x['shown'] or '(ništa)'}\", a čuje se \"{x['said'] or '(ništa)'}\". Ispravi to u fixes. Ako si "
                   f"siguran da je tvoj tekst točan, dodaj u checked_words: {', '.join(odd)}")
    if end := found.get("end"):
        out.append(f"video staje na {end['now']} s snimke, a ona završava na {end['should']}: tek tada poseže za kamerom, a prije toga još kuša, "
                   f"pokazuje ili govori. Postavi end na {end['should']}; ako je video složen iz komada, produži zadnji komad do {end['should']} "
                   "(whole) i složi ga ponovno")
    return out


def lost_sentences(job: Path) -> list[str]:
    """Sentences of hers that are not in the video. Asked once, because some belong out (a question to dad, a line she starts again);
    what stays out Jure reads in the mail (for_jure)."""
    return [f"ovo ona kaže, a nije u videu ({x['s']} do {x['e']} s u src.mp4): \"{x['text']}\". Vrati tu rečenicu, ili u notes_for_jure "
            f"napiši zašto ne ide" for x in _said(job).get("left_out") or []]


def not_arrived(job: Path) -> list[str]:
    """A caption she corrected must stand in the new video the way she wrote it. Until 25 Dec 2026 a correction whose place was missed by
    a fifth of a second went out as version 2 with the old caption, and nobody said a word."""
    from . import review, versions
    try:
        shown = words_of(" ".join(w["w"] for w in json.loads((job / "work" / "captions.json").read_text(encoding="utf-8"))))
    except (OSError, ValueError, KeyError, TypeError):
        return []
    asked = [c for c in review.sent_for(job, versions.latest(job) + 1) if c.get("kind") in ("captions", "cut") and c.get("words")]
    over = lambda a, b: a["version"] == b["version"] and a["words"][0] <= b["words"][1] and b["words"][0] <= a["words"][1]
    out = []
    for n, c in enumerate(asked):
        want = words_of(c.get("text") or "")
        if c["kind"] != "captions" or not want or any(over(c, d) and (d["kind"] == "cut" or m > n) for m, d in enumerate(asked) if m != n):
            continue                        # the sentence was cut out too, or she corrected it once more
        if not any(shown[k:k + len(want)] == want for k in range(len(shown) - len(want) + 1)):
            out.append(f"mamin ispravak titla nije na videu: \"{c.get('said', '')}\" treba pisati \"{c['text']}\"; upiši ga u fixes")
    return out


MAX_OUT_MIN = 8        # 25 MB for eight minutes is already soft; at 20 minutes nothing would be left for the picture


def too_long(job: Path, cfg: dict) -> list[str]:
    """Said before the render: until 25 Dec 2026 a very long cut ended after hours in a video nobody could look at."""
    s, _ = planned_duration(job, cfg)
    return [f"video bi trajao {s / 60:.0f} min, najviše je {MAX_OUT_MIN}: skrati ga, ili napiši hold i predloži kako ga podijeliti"] if s > MAX_OUT_MIN * 60 else []


def planned_duration(job: Path, cfg: dict) -> tuple[float, float]:
    """(seconds, tolerance): the plan of this render says exactly how long it is; without one, the cut and 20 s."""
    try:
        plan = job / "work" / "plan.json"
        return float(json.loads(plan.read_text(encoding="utf-8"))["duration"]), 1.0
    except (OSError, ValueError, KeyError, TypeError):
        return cfg["end"] - cfg["start"], 20.0


def check(job: Path, cfg: dict, dec: dict, env: dict) -> list[str]:
    """Every reason the video must not go out; an empty list means the rules pass."""
    reasons = check_decision(job, cfg, dec, env)
    if dec.get("hold") or any(r.startswith("nijedna riječ") for r in reasons):
        return reasons
    out = job / "out.mp4"
    if not out.exists():
        reasons.append("out.mp4 ne postoji")
        return reasons
    mb = out.stat().st_size / 1e6
    limit = float(env.get("MAX_MAIL_MB") or 25)
    if mb > limit:
        reasons.append(f"out.mp4 ima {mb:.1f} MB, više od {limit:.0f} MB")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_type,width,height,r_frame_rate:format=duration",
                            "-of", "json", str(out)], capture_output=True, text=True)
    info = json.loads(probe.stdout or "{}")
    streams = info.get("streams") or []
    v = [s for s in streams if s.get("codec_type") == "video"]
    a = [s for s in streams if s.get("codec_type") == "audio"]
    if not v or (v[0].get("width"), v[0].get("height")) != (1080, 1920):
        reasons.append("video nije 1080x1920")
    if not a:
        reasons.append("nema zvuka")
    dur = float((info.get("format") or {}).get("duration") or 0)
    want, slack = planned_duration(job, cfg)
    if abs(dur - want) > slack:
        reasons.append(f"trajanje {dur:.1f} s ne odgovara rezu ({want:.1f} s)")
    loud = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(out), "-af", "ebur128", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    got = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", loud)
    if got and abs(float(got[-1]) + 14) > 1.5:
        reasons.append(f"glasnoća je {got[-1]} LUFS, cilj je -14")
    sync_path = job / "work" / "sync.json"
    if sync_path.exists():
        reasons.extend(sync_reasons(job))
    reasons.extend(not_arrived(job))
    reasons.extend(cut_reasons(job))
    reasons.extend(audio_reasons(job))
    if not reasons and env.get("MAMA_VLM_GATE") == "1":
        reasons.extend(visual_reasons(job, env, cfg))
    return reasons


CAPTIONS_RUN = "titlovi ne prate njen glas"      # code puts them there, so Hermes cannot repair it (send.submit)
CAPTIONS_OFF_MS = 100      # E44: the captions against her voice in the finished video, half of the words
CAPTIONS_FAR = 0.10        # and how many words may be more than 250 ms off


def sync_reasons(job: Path) -> list[str]:
    """E15, E44 in the pipeline: the render stage measures her voice against her lips and the captions against her voice, and the
    gate refuses a video where one runs away from the other.

    A missing work/sync.json means the job was rendered by an editor without `sync`: no reason, because the
    frames and the sound of an older render are not worse than before E15 measured them.
    """
    sync_path = job / "work" / "sync.json"
    if not sync_path.exists():
        return []
    try:
        measured = json.loads(sync_path.read_text(encoding="utf-8"))
        med, caps = float(measured.get("median_ms") or 0), measured.get("captions") or {}
        off, far, n = float(caps.get("median_ms") or 0), int(caps.get("far") or 0), int(caps.get("words") or 0)
        silent = [str(t) for t in caps.get("silent") or []]
    except (ValueError, TypeError, AttributeError):
        return ["work/sync.json se ne može pročitati, sinkronizacija usana nije izmjerena"]
    where, out = measured.get("offsets_ms") or [], []
    if abs(med) > 15 and not (len(where) < 3 and abs(med) <= 25):  # one or two intervals is a sample, not a median worth refusing
        out.append(f"usne i glas se razilaze {med:.0f} ms (po intervalima {where}); postavi voice_advance i pusti render s mix_only")
    if abs(off) > CAPTIONS_OFF_MS or far > CAPTIONS_FAR * n:       # E44
        out.append(f"{CAPTIONS_RUN}: {abs(off):.0f} ms {'prije' if off < 0 else 'poslije'} nje, a {far} od {n} riječi više od "
                   f"četvrt sekunde ({', '.join(map(str, caps.get('worst') or []))})")
    if silent:                                                     # E47: measured on the finished video, music and all
        out.append("na ekranu piše nešto što se u videu ne čuje: " + "; ".join(f"\"{t}\"" for t in silent[:5]) + ". Ili je taj dio ubrzan "
                   "ili bez zvuka, ili to nitko ne kaže")
    return out


PAUSE_GAP_MIN = 28.0       # the editor's E25 target: pauses at least this far (dB) under her voice
MUSIC_EDGE_MIN = -4.0      # E26: the first second of music no quieter than this against the track's body


def audio_reasons(job: Path) -> list[str]:
    """E25, E26 in the pipeline: the render writes work/audio.json with how far the pauses lie under her voice and how
    full the music is where it starts. A room hum lifted by the loudness step, or a soft music intro under the first
    seconds, holds the video once with the measured number. No file (a render before E25): no reason."""
    path = job / "work" / "audio.json"
    try:
        if path.stat().st_mtime < (job / "config.json").stat().st_mtime:
            return []
        a = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    gap = a.get("pause_gap_db")
    if isinstance(gap, (int, float)) and gap < PAUSE_GAP_MIN:
        out.append(f"šum u pauzama je samo {gap:.0f} dB ispod njezina glasa (cilj {PAUSE_GAP_MIN:.0f}), čišćenje "
                   f"{a.get('clean', '?')}, SNR snimke {a.get('snr_db', '?')} dB")
    edge = a.get("music_start_vs_body_db")
    if isinstance(edge, (int, float)) and edge < MUSIC_EDGE_MIN:
        out.append(f"glazba na početku {-edge:.0f} dB tiša nego dalje u pjesmi: početak videa zvuči bez glazbe")
    return out


def cut_reasons(job: Path) -> list[str]:
    """E23 in the pipeline: the render stage measures her face around every cut (editor `cuts`, work/cuts.json).
    A cut where her face is missing, jumps in size or leaves its place is a reach or a lean toward the lens. A missing
    or older file gives no reason, like sync: a render from before E23 is not worse than before."""
    path = job / "work" / "cuts.json"
    try:
        if path.stat().st_mtime < (job / "config.json").stat().st_mtime:
            return []
        cuts = json.loads(path.read_text(encoding="utf-8")).get("cuts") or []
    except (OSError, ValueError, AttributeError):
        return []
    return [f"kod reza na {c['out']:.1f} s ({c['why']}): posezanje ili naginjanje prema kameri; "
            f"pomakni rez ili izbaci taj dio" for c in cuts if c.get("why")]


CARD_AFTER_S = 1.0  # the booking card has faded in fully one second after it starts


def card_frame(job: Path) -> str:
    """The booking card as the viewer sees it: a frame of out.mp4 one second into the card (Block 2.2, D21).
    `work/preview.png` is drawn by `plan` on a source frame; it stays the fallback before a render."""
    plan, out_mp4, card = job / "work" / "plan.json", job / "out.mp4", job / "work" / "card.png"
    try:
        start = float(json.loads(plan.read_text(encoding="utf-8")).get("card") or 0)
    except (OSError, ValueError, TypeError):
        start = 0.0
    if start > 0 and out_mp4.exists():
        try:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{start + CARD_AFTER_S:.2f}",
                            "-i", str(out_mp4), "-frames:v", "1", "-vf", "scale=540:-1", str(card)], check=False)
        except OSError:
            pass
        if card.exists() and card.stat().st_mtime >= out_mp4.stat().st_mtime:
            return "work/card.png"
    return "work/preview.png"


def judged_frames(job: Path) -> list[str]:
    """The images the gate asked about, for the repair session to look at (it sees pixels, FACTS H15)."""
    names = ("cover.png", "card.png", "preview.png", "sheet_start.png", "sheet_end.png")
    return [f"work/{n}" for n in names if (job / "work" / n).exists()]


def stale_sheets(job: Path) -> list[str]:
    """The start and end sheets must show the video that is sent. On 13 Dec the kruh job was judged on sheets
    from the raw source (13:55) while its out.mp4 was rendered at 16:05: the source tail showed her walking
    off, the video did not, and the gate could not tell either way. A sheet older than out.mp4 is a reason."""
    out_mp4 = job / "out.mp4"
    if not out_mp4.exists():
        return []
    reasons = []
    for name in ("sheet_start.png", "sheet_end.png"):
        sheet = job / "work" / name
        if sheet.exists() and sheet.stat().st_mtime < out_mp4.stat().st_mtime:
            reasons.append(f"work/{name} je stariji od out.mp4: provjera bi gledala sirovu snimku, ne video")
    return reasons


def same_picture_as_before(job: Path, cfg: dict) -> bool:
    """The cuts, the start and the card of this render are those of the version that already passed: her face, the
    beginning, the end and the card are the same frames. On 22 Dec the gate passed a video, mom's app changed only its
    title, and the model then refused the untouched card frame it had accepted before (Hermes was sent to repair it)."""
    from . import versions
    n = versions.good(job)
    if not n:
        return False
    try:
        old, new = (json.loads(p.read_text(encoding="utf-8")) for p in
                    (versions.root(job) / f"v{n}" / "plan.json", job / "work" / "plan.json"))
        was = json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(new.get("segments")) and old.get("segments") == new.get("segments") and old.get("card") == new.get("card") \
        and all(was.get(k) == cfg.get(k) for k in ("src", "zoom", "card_top", "card_style", "overlays"))


def visual_reasons(job: Path, env: dict, cfg: dict | None = None) -> list[str]:
    """One picture per question, just as ARCHITECTURE 7 says. Fail closed when the model cannot answer. When only words
    changed since the version that passed, only the text on the cover is asked about again."""
    from . import vision
    only_words = cfg is not None and same_picture_as_before(job, cfg)
    # The cover is the video's first frame, so judge that frame: a still built from the source differs
    # by sharpening and colour and the model reads a different face.
    cover = job / "work" / "cover.png"
    try:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "0", "-i", str(job / "out.mp4"),
                        "-frames:v", "1", "-vf", "scale=540:-1", str(cover)], check=False)
    except OSError:
        pass  # no ffmpeg here: fall back to the still below instead of failing the whole gate
    if not cover.exists() and (job / "work" / "first_frame.png").exists():
        cover.write_bytes((job / "work" / "first_frame.png").read_bytes())  # no video yet: judge the still
    card = card_frame(job)
    checks = [
        ("work/cover.png",
         "Is the woman looking into the lens with a pleasant, warm expression, either a smile or a calm "
         "closed mouth, in focus, with no hand or object over her face?",
         "yes", "cover nema miran pogled u kameru"),
        ("work/cover.png", "Does any text or coloured box cover the woman's face or mouth?",
         "no", "tekst prekriva lice na coveru"),
        (card, "Does any text or coloured box cover the woman's face or mouth?",
         "no", "tekst prekriva lice kod kartice"),
        ("work/sheet_start.png",
         "Is anyone reaching toward the camera lens to touch, adjust, stop or cover the recording, "
         "or is the camera shaking? Holding or showing food to the viewer does not count.",
         "no", "posezanje za kamerom na početku"),
        ("work/sheet_end.png",
         "Is anyone reaching toward the camera lens to touch, adjust, stop or cover the recording, "
         "or is the camera shaking? Holding or showing food to the viewer does not count.",
         "no", "posezanje za kamerom na završetku"),
        # 14 Dec 2026: the reach question does not cover her walking out of the frame or toward the lens at
        # the end. On her raw tails (kruh, pizza, jetrica) this question said yes 7 of 9 times, on five
        # finished videos it said no 12 of 12 times (DeepSeek V4.1 Flash, FACTS H15).
        ("work/sheet_end.png",
         "These are the last seconds of a video, frames in reading order. Does the woman walk, turn away, "
         "step aside, leave the frame or move toward the camera, instead of standing in place talking, eating "
         "or showing food?",
         "no", "na kraju odlazi iz kadra ili hoda prema kameri"),
    ]
    if only_words:
        checks = [c for c in checks if c[0] == "work/cover.png" and c[2] == "no"]
    out = []
    stale = stale_sheets(job)
    if stale:
        return out + stale
    for rel, question, expected, fail in checks:
        path = job / rel
        if not path.exists():
            out.append(f"nedostaje slika za provjeru: {rel}")
            continue
        try:
            result = vision.answer(path, question, env)
        except vision.NoAnswer:
            raise                     # not a fault of the video: send.submit waits and asks again
        except Exception as exc:
            out.append(f"{rel}: {exc}")
            continue
        if result.get("answer") != expected:
            out.append(f"{fail}: {result.get('why', '')}")
    return out


def send_message(env: dict, subject: str, body: str, to: str, attachment: Path | None = None) -> str:
    """One plain message over Gmail SMTP; raises RuntimeError with what is missing instead of failing silently."""
    need = ["SMTP_USER", "SMTP_APP_PASSWORD"]
    missing = [k for k in need if not env.get(k)]
    if missing:
        raise RuntimeError("SMTP nije podešen u .env: " + ", ".join(missing))
    if not to:
        raise RuntimeError("nema primatelja: MAIL_JURE i MAIL_MOM su prazni")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = env["SMTP_USER"]
    msg["To"] = to
    msg.set_content(body)
    if attachment is not None:
        kind = ("video", "mp4") if attachment.suffix == ".mp4" else ("application", "zip")
        msg.add_attachment(attachment.read_bytes(), maintype=kind[0], subtype=kind[1], filename="video.mp4" if kind[0] == "video" else attachment.name)
    size = len(msg.as_bytes())
    # Python counts the socket timeout over the whole upload: allow at least 1 Mbit/s for a 25 MB video (about 34 MB encoded).
    timeout = max(60, size // 125_000)
    host, password = env.get("SMTP_HOST") or "smtp.gmail.com", env["SMTP_APP_PASSWORD"]
    if host.endswith("gmail.com"):      # Google shows it in four groups, and copied from there the spaces are not even plain ones
        password = "".join(password.split())
    with smtplib.SMTP(host, int(env.get("SMTP_PORT") or 587), timeout=timeout) as s:
        s.starttls(context=ssl.create_default_context())       # without a context Python does not look at the certificate
        s.login(env["SMTP_USER"], password)
        limit = int(s.esmtp_features.get("size") or 0)  # the server's own limit (RFC 1870 SIZE), FACTS M2
        if limit and size > limit:
            raise RuntimeError(f"poruka ima {size / 1e6:.1f} MB nakon kodiranja, server prima najviše {limit / 1e6:.1f} MB")
        s.send_message(msg)
    return to


def for_jure(job: Path) -> str:
    """What only Jure reads under a video: clips that could not be read, which graphics were drawn, which were left out and why
    (E22), and Hermes' own notes. None of it stops a video, so this is the one place where it shows."""
    out = []
    try:
        if bad := json.loads((job / "work" / "left_out.json").read_text(encoding="utf-8")):
            out.append("PAZI, oštećene snimke nisu u videu: " + ", ".join(map(str, bad)))
    except (OSError, ValueError):
        pass
    if lost := _said(job).get("left_out"):
        out.append("Ovo kaže, a nije u videu: " + "; ".join(f"\"{x['text']}\"" for x in lost[:12]))
    try:
        g = json.loads((job / "work" / "graphics.json").read_text(encoding="utf-8"))
        drawn, left = g.get("drawn", []), g.get("left_out", [])
        out.append(f"Grafike: {len(drawn)} nacrtano" + (", " + ", ".join(d.get("kind", "") for d in drawn) if drawn else ""))
        out += [f"  izbačena {o.get('graphic')}: {o.get('why')}" for o in left]
    except (OSError, ValueError):
        out.append("Grafike: nijedna")
    try:
        places = json.loads((job / "work" / "graphics_hints.json").read_text(encoding="utf-8"))
        if places:
            out.append(f"Mjesta za grafike u transkriptu: {len(places)}")
    except (OSError, ValueError):
        pass
    try:
        notes = json.loads((job / "decision.json").read_text(encoding="utf-8")).get("notes_for_jure")
        if notes:
            out.append("Hermes: " + (notes if isinstance(notes, str) else " ".join(map(str, notes))))
    except (OSError, ValueError):
        pass
    return "\n" + "\n".join(out) + "\n"


def manifest(job: Path) -> dict:
    try:
        return json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def for_mom_text(job: Path, cfg: dict) -> str:
    """The words of docs/UX_COPY_HR.md. No link: the review page answers only inside Tailscale, and she reads mail on her phone."""
    m = manifest(job)
    if m.get("kind") == "series" and m.get("part"):
        first = f"Bok mama, u privitku je dio {m['part']} od {m['parts']} serijala \"{m.get('name') or 'bez imena'}\". Objavljuj ih redom."
    else:
        first = (f"Bok mama, u privitku je gotov video \"{cfg['title']}\". Samo ga objavi. Prvi kadar je već naslovnica, ne moraš "
                 "ništa birati.")
    return first + "\n\nAko želiš nešto promijeniti, otvori Nutricentar na laptopu, pa Moji videi.\n"


def subject(job: Path, cfg: dict) -> str:
    """One part of a series says which one it is (UX_COPY_HR, features/02_script.feature)."""
    m = manifest(job)
    if m.get("kind") == "series" and m.get("part"):
        return f"Serijal {m.get('name') or 'bez imena'}: dio {m['part']} od {m['parts']} je gotov"
    return f"Tvoj video je gotov: {cfg['title']}"


def mail(job: Path, cfg: dict, env: dict, con=None, to: str = "") -> str:
    """One mail with the video attached; returns the recipient. Jure's also says what was left out and why, and carries a link
    to the review page (decision D16). A self test mails one line without the video: every Sunday 25 MB of the same recording
    would fill his mailbox."""
    # To mom only when the pipeline is on auto AND this job came in on auto. A self test, a folder Jure enqueued
    # and a job from the shadow weeks carry mode "shadow": they go to Jure, whatever the .env says now (D22).
    from . import db, versions
    row = db.get_job(con, job.name) if con is not None else None
    for_mom = config.mode(env) == "auto" and (row is None or row.get("mode") == "auto")
    if to:                     # mamactl resend and approve say who; Jure's notes never go to mom
        for_mom = to != env.get("MAIL_JURE")
    else:
        to = (env.get("MAIL_MOM") or env.get("MAIL_JURE")) if for_mom else env.get("MAIL_JURE")
    if manifest(job).get("device") == "selftest":
        return send_message(env, "mama-pipeline: samotest je napravio video", f"{cfg['title']}\n\nServer: mamactl show {job.name}\n", to)
    body = for_mom_text(job, cfg) if for_mom else f"{cfg['title']}\n{cfg.get('subtitle', '')}\n\nVideo je u privitku.\n"
    if not for_mom:
        body += for_jure(job)
        if row is not None and not versions.for_mom(job, row.get("mode")):   # D24
            body += ("Mama ovaj video još ne vidi u aplikaciji. Pusti joj ga gumbom \"Pusti mami\" na stranici za "
                     f"pregled, ili na serveru: mamactl release {job.name}\n")
    if con is not None and not for_mom:
        try:
            from . import review
            link = review.link(con, env, minutes=review.MAIL_LINK_DAYS * 24 * 60, one_time=False, job=job.name)
            body += ("\nAko želiš nešto promijeniti, otvori video na stranici za pregled i označi točno taj "
                     f"dio koji smeta.\nLink vrijedi {review.MAIL_LINK_DAYS} dana: {link}\n")
        except Exception:  # a mail without the link is still a good mail
            pass
    return send_message(env, subject(job, cfg), body, to, attachment=versions.finished(job))      # never one the gate stopped after it
