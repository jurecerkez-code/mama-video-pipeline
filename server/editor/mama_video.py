#!/usr/bin/env python3
"""nutricentarzg video editor: silence cuts, karaoke captions, title banner, address card, music, smooth zoom.
Usage:  python3 mama_video.py analyze <video>      -> transcript, pauses, start/end hints, contact sheets
        python3 mama_video.py plan    <config.json> -> words per speech region, cuts, duration, preview.png
        python3 mama_video.py candidates <config.json> -> work/candidates.png face grid; pick smiling frames
        python3 mama_video.py thumbs  <config.json> -> work/thumb_1..3.png covers from cfg thumb_times
        python3 mama_video.py render  <config.json> -> out.mp4 (about 10 min; run in background)
        python3 mama_video.py assemble <base_dir> <out_dir> '[[s,e],...]' -> reorder / pick takes without re-transcribing
        python3 mama_video.py join <out.mp4> <clip1> <clip2> ... -> several phone clips into one source, audio locked to video per clip
        python3 mama_video.py sync    <config.json> -> lip sync of the finished video, median must be within 15 ms (E15)
"""
import json, re, subprocess, sys, os
import numpy as np

W, H, FPS = 1080, 1920, 30
LEAN = set("U I A O S SA NA OD DO ZA IZ PO PRI KOD BEZ ILI ALI PA NI NE DA JER KAO KAD KOJA KOJI KOJE".split())
GREEN = "&H0057D97E&"              # current word highlight
BOX = "&H00418E3E&"                # banner / card green
# E13 (decision D6, Dec 2026): on every video a name tag after the intro and a booking card at the end
NAME_TAG = ["Ružica Čerkez", "mag. ing. prehrambene tehnologije", "nutricionistica, fitoterapeutkinja"]
BOOK_CARD = ["Konzultacije o prehrani", "NARUČI SE", "nutricentarzg.com"]
# E16: the music bed is a real track Jure chose (Leva, Eternity, Pixabay; 12 Dec 2026). It is not in git (public repo, Pixabay
# content license): the pipeline passes its path as MAMA_MUSIC, cfg music_file overrides it, the synth is only a fallback.
MUSIC_LUFS = -24.5     # about 10 dB under the voice before ducking; -30.5 was too quiet (Jure, 12 Dec)
# E25: how hard the voice is cleaned follows the recording. SNR is her speech over the room's noise floor in the raw
# audio; under CLEAN_SNR (dB) the strong chain runs (RNNoise, then afftdn, then a gate under the noise floor), above it the
# light chain (afftdn and the gate). Baby video of 17 Dec: SNR 22 dB, pauses 22 dB under her voice with the old chain,
# 44 dB with the strong one; histamin (SNR 30): 34 dB with the old chain. PAUSE_GAP_MIN is what the gate asks of voice.wav.
CLEAN_SNR = 27.0
PAUSE_GAP_MIN = 28.0
RNNOISE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "rnnoise-sh.rnnn")  # GregorR/rnnoise-models, not copyrighted
MUSIC_FULL_DB = 3.0    # E26: the music starts where a second of it is within 3 dB of its body (Leva, Eternity: about 6 s in)
MUSIC_SKIP_MAX = 15.0
# E31: ffmpeg's AAC encoder turns a sharp click (a spoon on a bowl) into a burst: a mix at -3.6 dB came out at +6.9 dB. Its noise
# substitution (PNS) and TNS do it; without both the encoded peak stays within 0.1 dB of the mix.
AAC = ["-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0"]
VOICE_ADVANCE = 0.05   # E15: the voice chain (atrim + afftdn) lands about 50 ms late; `sync` measures it


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    return r.stderr


def last_json(text):
    """The last complete JSON object in ffmpeg's stderr (loudnorm prints one, then stats lines follow)."""
    i = text.rindex("{")
    depth = 0
    for k in range(i, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[i:k + 1])
    raise ValueError("no JSON object in ffmpeg output")


def pcm(src, ss=None, t=None, af=None):
    """16 kHz, one channel, and sample n is second n / 16000 of the recording. E41: that is not a matter of course. A phone loses
    a bit of sound now and then and only moves its time stamps, 64 times and 0.45 s in one clip of four minutes (22 Dec 2026). Read
    without them, every word, pause and cut after such a place lies too early, and the captions run ahead of her voice."""
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + ["-i", src]
    cmd += ["-af", "aresample=async=1:min_hard_comp=0.01:first_pts=0" + (f",{af}" if af else ""), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)


def has_filter(name):
    try:
        return name in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    except OSError:
        return False


def level_db(x):
    return float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)) if len(x) else -120.0


def voice_chain(src, regs, floor, force=None):
    """E25: the cleaning chain for this recording and why. Measures her speech in the analyze regions against the noise
    floor; a quiet recording (far from the phone) gets RNNoise, because the loudness step lifts the room by 25 dB or more.
    force "strong" (cfg voice_clean, mom's "jače očisti šum" from her app, D23) takes the strong chain whatever the SNR."""
    a = pcm(src)
    speech = level_db(np.concatenate([a[int(s * 16000):int(e * 16000)] for s, e in regs] or [a]))
    snr = speech - floor
    gate = f"agate=threshold={10 ** ((floor + 12) / 20):.5f}:ratio=3:range=0.2:attack=5:release=200"
    strong = (snr < CLEAN_SNR or force == "strong") and os.path.exists(RNNOISE) and has_filter("arnndn")
    if strong:
        import shutil
        shutil.copy(RNNOISE, "work/rnnoise.rnnn")   # a path without a drive letter: ffmpeg filter syntax breaks on "C:"
        chain = f"highpass=f=80,arnndn=m=work/rnnoise.rnnn:mix=0.85,afftdn=nf=-70:nr=12,{gate}"
    else:
        chain = f"highpass=f=80,afftdn=nf={max(-80, round(floor))}:nr=10,{gate}"
    return chain, {"speech_db": round(speech, 1), "floor_db": round(floor, 1), "snr_db": round(snr, 1),
                   "clean": "strong" if strong else "light"}


def pause_gap(path):
    """E25: how far the quiet parts of a voice file lie under her speech (dB): the 70th against the 5th percentile of
    50 ms frames. Measured on voice.wav, so the kept pauses and breaths are in it."""
    a = pcm(path); n = len(a) // 800
    e = 20 * np.log10(np.sqrt((a[:n * 800].reshape(n, 800) ** 2).mean(1)) + 1e-12)
    return round(float(np.percentile(e, 70) - np.percentile(e, 5)), 1)


def voice_lag(raw, done):
    """E35: how much later the cleaned voice is than the raw one, in seconds. The noise filters look ahead, each by its own
    amount: 0.025 s for the light chain, 0.035 for the strong one (24 Dec 2026). None when it cannot be told."""
    a, b = pcm(raw, t=120), pcm(done, t=120); n = min(len(a), len(b))
    if n < 16000: return None
    N = 1 << (2 * n - 1).bit_length()
    c = np.abs(np.fft.irfft(np.fft.rfft(b[:n], N) * np.conj(np.fft.rfft(a[:n], N)), N)[:1600]); k = int(np.argmax(c))
    return round(k / 16000, 4) if c[k] > 5 * np.median(c) else None


def advance_of(cfg):
    """How much earlier the voice is laid down so that it meets her lips: the config, else what this voice measured."""
    if "voice_advance" in cfg: return float(cfg["voice_advance"])
    try: lag = json.load(open("work/audio.json", encoding="utf-8")).get("voice_lag_s")
    except (OSError, ValueError): lag = None
    return VOICE_ADVANCE if lag is None else lag


def music_start(path):
    """E26: seconds into the track where it is full: the first second within MUSIC_FULL_DB of the median second of its
    first minute. A soft intro otherwise sits under her voice and the ducking, and the video starts with no music."""
    a = pcm(path, t=75); sec = [level_db(a[i:i + 16000]) for i in range(0, len(a) - 16000, 16000)]
    if len(sec) < 8:
        return 0.0, 0.0
    body = float(np.median(sec[5:60] if len(sec) > 10 else sec))
    off = next((i for i, v in enumerate(sec) if v >= body - MUSIC_FULL_DB), 0)
    off = float(min(off, MUSIC_SKIP_MAX))
    return off, round(sec[int(off)] - body, 1)


def longer_music(path, need):
    """E30: the music lasts as long as the video. A track that is too short (a recipe of 3 minutes, a track of 2:23) goes back
    to an earlier place that sounds the same and plays on, so its own ending comes at the end. Two seconds of overlap when no
    such place exists. Returns the new length in seconds."""
    from scipy.io import wavfile
    from scipy.signal import fftconvolve
    R, x = wavfile.read(path); x = x.astype(np.float32) / 32768; total = len(x) / R
    if total >= need or total < 8:
        return total
    m = x.mean(1) if x.ndim == 2 else x; w = int(min(6, total / 8) * R); best = (-1.0, 0, 0)
    for share in (0.5, 0.55, 0.6):
        a = int(share * len(m)); seg = m[a:a + w]; lo, hi = max(0, a - 60 * R), a - int(min(15, total / 4) * R)
        s = m[lo:hi + w - 1]; c = fftconvolve(s, seg[::-1], "valid")
        e = np.concatenate([[0], np.cumsum(s.astype(np.float64) ** 2)]); e = np.sqrt(np.maximum((e[w:] - e[:-w]) * float((seg ** 2).sum()), 1e-9))
        r = c[:len(e)] / e; i = int(r.argmax())
        if r[i] > best[0]: best = (float(r[i]), a, lo + i)
    r, a, b = best; f = int((0.3 if r > 0.6 else 2.0) * R); k = np.linspace(0, 1, f, dtype=np.float32)
    k = k[:, None] if x.ndim == 2 else k
    up, down = (k, 1 - k) if r > 0.6 else (np.sqrt(k), np.sqrt(1 - k))
    turn = np.concatenate([x[a:a + f] * down + x[b:b + f] * up, x[b + f:a]]); parts, n = [x[:a]], len(x)
    while n < need * R: parts.append(turn); n += len(turn)
    # the last turn plays on past `a` into the rest of the track
    y = np.concatenate(parts + [x[a:]])
    wavfile.write(path, R, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    print(f"music {total:.0f} s is shorter than the video: goes back {(a - b) / R:.2f} s, {len(parts) - 1} times (alike {r:.2f})", flush=True)
    return len(y) / R


def envelope(src):
    a = pcm(src); hop = 160; n = len(a) // hop
    return 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))


def regions(db, th):
    sp = db > th; segs, i, n = [], 0, len(db)
    while i < n:
        if sp[i]:
            j = i
            while j < n and sp[j]: j += 1
            segs.append([i * 0.01, j * 0.01]); i = j
        else: i += 1
    m = []
    for s in segs:
        if m and s[0] - m[-1][1] < 0.2: m[-1][1] = s[1]
        else: m.append(s)
    return [s for s in m if s[1] - s[0] > 0.1]


# ---------------------------------------------------------------- when she says it
def heard(src, known=None):
    """E43: the letters the second model hears in src, one row every 20 ms, kept in work/ so that the next step does not listen
    again. None without the model: then Whisper's own times stay. `known`: keep this for src instead of listening."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import word_times, zlib
        if not word_times.ready(): return None
        st = os.stat(src); key = f"{st.st_size} {st.st_mtime_ns}"; keep = "work/letters_%08x.npz" % zlib.crc32(os.path.abspath(src).encode())
        if known is None and os.path.exists(keep):
            try:
                with np.load(keep) as z:
                    if str(z["key"]) == key: return z["heard"].astype(np.float32)
            except Exception: pass    # noqa: BLE001 - half a file after a power cut: listen again
        L = word_times.listen(pcm(src)) if known is None else known
        word_times._loaded.pop("m", None)                 # what it heard is kept; 0.7 GB less beside Whisper, which may listen again (E46)
        np.savez_compressed(keep, key=key, heard=L.astype(np.float16))
        return L
    except Exception as exc:  # noqa: BLE001 - exact times are worth a lot, a video is worth more
        print(f"točno vrijeme riječi nije izmjereno: {exc}", flush=True); return None


def heard_in_pieces(L, pieces):
    """What was heard in the source, in the order of the assembled one: nothing is listened to twice, and `plan`, which Hermes waits
    for, stays quick. A sped or muted piece says nothing."""
    import word_times
    n = int(np.ceil(sum(p["dur"] for p in pieces) / word_times.STEP)); t = (np.arange(n) + 0.5) * word_times.STEP
    quiet = np.full(L.shape[1], -12.0, np.float32); quiet[word_times.letters()["[PAD]"]] = 0.0
    out = np.tile(quiet, (n, 1))
    for p in pieces:
        here = (t >= p["at"]) & (t < p["at"] + p["dur"])
        if p["speed"] == 1.0 and not p.get("mute"): out[here] = L[np.clip(((t[here] - p["at"] + p["s"]) / word_times.STEP).astype(int), 0, len(L) - 1)]
    return out


def on_her_voice(src, words):
    """E43: [[word, start, end], ...] with the times at which she says them, and how sure the second model is of each. (words, None)
    when that could not be measured."""
    L = heard(src) if words else None
    if L is None: return words, None
    import word_times
    placed, score = word_times.exact(L, words, word_times.letters())
    if placed is None: print("točno vrijeme riječi: drugi model prepoznaje premalo riječi, ostaju Whisperova vremena", flush=True)
    return (placed, score) if placed else (words, None)


def timed(src, out, judge=True):
    """E43: the whole transcript on her voice. Words that a second hearing brought once more go, and (`judge`) a word the second model
    does not hear at all gets a low `p`: Whisper misheard it, or nobody said it, and Hermes and the gate look at it."""
    import math
    words = [w for seg in out for w in seg["words"]]; placed, score = on_her_voice(src, [[w["w"], w["s"], w["e"]] for w in words])
    if score is None: return out
    import word_times
    twice = word_times.doubled([w["w"] for w in words], score, {k for k, w in enumerate(words) if w.get("again")})
    if twice:
        print("dvaput zapisano, ostaje jednom:", " ".join(words[k]["w"] for k in sorted(twice)))
        gone = {id(words[k]) for k in twice}
        return timed(src, [seg for seg in ({**seg, "words": [w for w in seg["words"] if id(w) not in gone]} for seg in out) if seg["words"]], judge)
    early = np.median([b[1] - w["s"] for w, b in zip(words, placed)]) * 1000; doubt = set()
    if not judge and abs(early) >= 20: print(f"vrijeme riječi: Whisper ih je stavio {early:.0f} ms prerano, sada su na njenom glasu")
    for k, (w, (_, a, b), x) in enumerate(zip(words, placed, score)):
        w["s"], w["e"] = a, b
        if judge and x is not None and x < word_times.UNHEARD and not w.get("sure") and len(re.sub(r"[^A-Za-zČĆĐŠŽčćđšž]", "", w["w"])) >= 4:
            w["p"] = min(w.get("p", 1.0), round(math.exp(x), 2)); doubt.add(k)
    if not judge: return out
    L, second = heard(src), []
    for u in word_times.sentences(placed):
        if doubt & set(u):
            a, b = placed[u[0]][1], placed[u[-1]][2]
            second.append({"s": a, "e": b, "whisper": " ".join(placed[k][0] for k in u), "second": word_times.written(L, a - 0.3, b + 0.3)})
    free = np.ones(len(L), bool)                          # she speaks there and no word stands in the transcript
    for _, a, b in placed: free[max(0, int((a - 0.2) / word_times.STEP)):int((b + 0.2) / word_times.STEP) + 1] = False
    second += [{"s": round(a, 2), "e": round(b, 2), "whisper": "", "second": word_times.written(L, a, b)} for a, b in word_times.spoken(L, free, least=4)]
    try: takes = json.load(open("work/takes.json", encoding="utf-8"))
    except (OSError, ValueError): takes = []
    for y in takes:                                       # and where no hearing was what the second model hears
        near = [w for w, a, b in placed if b > y["s"] and a < y["e"]]
        if near and not any(x["s"] < y["e"] and x["e"] > y["s"] for x in second):
            second.append({"s": y["s"], "e": y["e"], "whisper": " ".join(near), "second": word_times.written(L, y["s"] - 0.3, y["e"] + 0.3)})
    second.sort(key=lambda x: x["s"])
    for x in second: x["again"] = [t for y in takes if y["s"] < x["e"] + 0.3 and y["e"] > x["s"] - 0.3 for t in y["takes"]]
    json.dump(second, open("work/second.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for x in second: print(f"nesigurno {x['s']:.1f}-{x['e']:.1f}: Whisper \"{x['whisper']}\", drugi model \"{x['second']}\", ponovno {x['again']}")
    return out


# ---------------------------------------------------------------- analyze
def holes(reg, words, min_dur=1.0, cover=0.35):
    """E17: speech regions where Whisper heard almost nothing. It drops whole sentences now and then (the acne
    clip lost its first 28 s), and a job that trusts the transcript then cuts her speech as if it were silence."""
    found = []
    for a, b in reg:
        if b - a < min_dur:
            continue
        got = sum(min(b, w["e"]) - max(a, w["s"]) for w in words if w["e"] > a and w["s"] < b)
        if got < cover * (b - a):
            found.append((a, b))
    return found


# What Whisper writes over kitchen noise and silence and she never says (22 Dec 2026: 7 times in one recipe).
INVENTED = re.compile(r"^\W*(hvala (vam )?što pratite( (naš )?kanal)?|(pogledajte|pratite)( na)? naš(oj)? kanal\w*|(na )?našo?j? kanal\w*|"
                      r"titl\w+( \w+){0,2}|prijevod( \w+){0,3}|(ću\W*){2,}|m{3,})\W*$", re.I)


def invented(words):
    return bool(INVENTED.match(" ".join(w["w"] for w in words)))


# A list never has a comma after one of these, so three of them mean Whisper writes in the look of the word list it was given
# ("Prije, nekoliko, desetljeća, jedno, je, istraživanje", series of 24 Dec 2026).
SMALL = {"je", "su", "se", "sam", "si", "smo", "ste", "i", "a", "u", "na", "za", "od", "do", "s", "sa", "iz", "o", "po", "da", "ne", "bi", "nam", "vam", "kao"}


def commas(words): return [w["w"][:-1].lower() for w in words if w["w"][-1:] == ","]


def copied(words):
    """Whisper put a comma after every word, the small ones too."""
    c = commas(words)
    return len(words) >= 6 and len(c) > 0.6 * len(words) and sum(x in SMALL for x in c) >= 3


def listed(words):
    """A sentence that looks like the list: every word has its comma, or nearly every word of a long one. In the second case
    Whisper swallowed the small words ("mnogi, uzimaju, čistog, žlicu" for "zato ga mnogi uzimaju čistog na žlicu")."""
    return copied(words) or (len(words) >= 12 and len(commas(words)) > 0.5 * len(words))


def unlist(out, hear):
    """E39: such a sentence is heard again without the word list. When that does not help, its commas go: one caption per
    word is worse than a sentence without a comma."""
    done = []
    for seg in out:
        ws = seg["words"]
        if not listed(ws): done.append(seg); continue
        try: fresh = [{**w, "again": 1} for w in hear(max(0.0, ws[0]["s"] - 0.2), ws[-1]["e"] + 0.2) if w["w"]]
        except Exception as exc:  # noqa: BLE001 - the first hearing still has the words
            print(f"zarezi {ws[0]['s']:.1f}-{ws[-1]['e']:.1f}: {exc}"); fresh = []
        if len(fresh) < 0.8 * len(ws) or listed(fresh) or invented(fresh):
            if not copied(ws): done.append(seg); continue      # perhaps she really counts twelve things
            fresh = [{**w, "w": w["w"].rstrip(",") if k + 1 < len(ws) else w["w"]} for k, w in enumerate(ws)]
        print(f"zarez iza svake riječi {ws[0]['s']:.1f}-{ws[-1]['e']:.1f}: prepisano ponovno, {len(fresh)} riječi")
        done.append({"text": " ".join(w["w"] for w in fresh), "words": fresh})
    return done


def fill_holes(reg, out, hear):
    """E17, E38: phrases Whisper invents go, and a speech region with almost no words in it is heard again on its own, in
    windows of at most 15 s without the loudness step (a long or loud window invents phrases). The second hearing replaces
    the first only where it found more words, so no sentence stands there twice."""
    words = [w for seg in out if not invented(seg["words"]) for w in seg["words"]]
    gone = sum(len(seg["words"]) for seg in out) - len(words)
    if gone: print(f"izmišljeno, izbačeno {gone} riječi")
    for a, b in holes(reg, words):
        n = max(1, int(np.ceil((b - a) / 15)))
        for k in range(n):
            x, y = a + k * (b - a) / n, a + (k + 1) * (b - a) / n
            try: fresh = hear(max(0.0, x - 0.2), y + 0.2)
            except Exception as exc:  # noqa: BLE001 - a hole is not a reason to lose the whole transcript
                print(f"rupa {x:.1f}-{y:.1f} nije prepisana: {exc}"); continue
            sent, part = [], []
            for w in fresh:                       # an invented sentence may stand beside a real one
                part.append(w)
                if w["w"][-1:] in ".?!": sent.append(part); part = []
            fresh = [{**w, "again": 1} for s in sent + [part] if s and not invented(s) for w in s]
            had = [w for w in words if x <= (w["s"] + w["e"]) / 2 < y]
            if len(fresh) > len(had):
                words = [w for w in words if not x <= (w["s"] + w["e"]) / 2 < y] + fresh
                print(f"rupa {x:.1f}-{y:.1f}: prepisano {len(fresh)} riječi (prije {len(had)})")
    return sentences_of(sorted(words, key=lambda w: w["s"]))


def sentences_of(words):
    """The words as segments of the transcript: a sentence each, and a new one after a pause of a second."""
    segs, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        if w["w"][-1:] in ".?!" or k + 1 == len(words) or words[k + 1]["s"] - w["e"] > 1.0:
            segs.append({"text": " ".join(x["w"] for x in cur), "words": cur}); cur = []
    return segs


def lacking(old, new, bare, reg):
    """The words of `old` that `new` simply lacks although something is heard there. The second model misses what she says quietly or away
    from the camera ("njih ćemo još malo narezati, i oraške", the fruit cake): less is no better there, so they stay, and Hermes looks."""
    import difflib
    sound = lambda w: any(s < w["e"] and e > w["s"] for s, e in reg); out = []
    for tag, i, j, p, q in difflib.SequenceMatcher(None, bare(old), bare(new), False).get_opcodes():
        if tag not in ("delete", "replace"): continue
        a, b = (new[p]["s"] - 0.1, new[q - 1]["e"] + 0.1) if q > p else (0.0, 0.0)
        out += [w for w in old[i:j] if not a <= (w["s"] + w["e"]) / 2 <= b and sound(w)]
    return out


def listen_again(src, out, hear, reg, least=12.0, most=28.0):
    """E46: where the transcript is not what the second model hears, Whisper hears that place once more, in the raw recording and with
    what is said around it: alone it invents ("Pogledajte na naš kanal" over "pirova krupica, pirov griz"), and in the whole recording it
    drops words ("suhe sastojke" for "pomiješamo suhe sastojke", and Hermes guessed the missing one into the wrong place). New words
    stay only where they are what the second model hears too. The same words twice are sure. The rest is left to Hermes, with everything
    that was heard there (`work/takes.json`, `timed`)."""
    L = heard(src); words = [w for seg in out for w in seg["words"]]
    if L is None: return out
    import word_times as wt
    end = len(L) * wt.STEP; cut = lambda a, b: L[max(0, int(a / wt.STEP)):int(b / wt.STEP) + 1]; bare = lambda ws: [wt.letters_of(w["w"]) for w in ws]
    talk = wt.spoken(L, least=1) + [(w["s"], w["e"]) for w in words]; places, windows, left = [], [], []
    for _, _, a, b in wt.differs(L, [[w["w"], w["s"], w["e"]] for w in words]):
        if places and a - places[-1][1] < 0.3: places[-1][1] = max(b, places[-1][1])
        else: places.append([a, b])

    def around(a, b, length):
        """At least so many seconds with the place in the middle, from a moment without speech to another."""
        def quiet(t, step):
            return next((x for x in (t + step * 0.1 * k for k in range(31)) if not any(p - 0.05 < x < q + 0.05 for p, q in talk)), t)
        more = max(3.0, (length - (b - a)) / 2)
        return max(0.0, quiet(a - more, -1)), min(end, quiet(b + more, 1))
    for a, b in places:
        x, y = around(a, b, least)
        if windows and x < windows[-1][1] and y - windows[-1][0] <= most: windows[-1][1] = max(y, windows[-1][1]); windows[-1][2].append((a, b))
        else: windows.append([x, y, [(a, b)]])

    def judge(a, b, takes):
        """The old words of a place, the new ones that fit best, how far those are from what is heard, how much better they fit, and
        whether one hearing brought the old words again."""
        inside = lambda ws: [w for w in ws if a - 0.2 <= (w["s"] + w["e"]) / 2 <= b + 0.2]
        old = inside(words); lo = min([a - 0.1] + [w["s"] for w in old]); hi = max([b + 0.1] + [w["e"] for w in old]); part = cut(lo, hi)
        worth = lambda ws: wt.fit_words(part, [w["w"] for w in ws]) if ws else wt.fit(part, "")
        best = max([inside(t) for t in takes] or [old], key=worth); own = wt.written(L, lo, hi)
        return old, best, (wt.fit(part, own) - worth(best)) / max(4, len(own)), worth(best) - worth(old), bool(old) and any(bare(inside(t)) == bare(old) for t in takes)
    for x, y, here in windows:
        takes = []
        for way in ("raw", "her text", "longer"):        # the words of her own text only when it is not clear without them: Whisper copies them
            u, v = around(here[0][0], here[-1][1], max(20.0, y - x + 6)) if way == "longer" else (x, y)
            try: fresh = [w for w in (hear(u, v) if way == "her text" else hear(u, v, None)) if w["w"]]
            except Exception as exc:  # noqa: BLE001 - the first hearing still has its words
                print(f"{u:.1f}-{v:.1f} nije poslušano ponovno: {exc}"); continue
            fresh = [w for seg in sentences_of(fresh) if not invented(seg["words"]) for w in seg["words"]]
            if not fresh or listed(fresh): continue
            placed, _ = wt.exact(cut(u, v), [[w["w"], w["s"] - u, w["e"] - u] for w in fresh], wt.letters())
            takes.append([{**w, "s": a + u, "e": b + u, "again": 1} for w, (_, a, b) in zip(fresh, placed)] if placed else fresh)
            if all(far <= 1.0 or same for _, _, far, _, same in (judge(a, b, takes) for a, b in here)): break
        for a, b in here:
            old, best, far, better, same = judge(a, b, takes); fits = far <= 2 * wt.DOUBT and better > 5
            stay = lacking(old, best, bare, reg) if fits else old
            if fits:
                gone, new = {id(w) for w in old}, sorted(best + stay, key=lambda w: w["s"])
                words = sorted([w for w in words if id(w) not in gone] + new, key=lambda w: w["s"])
                if bare(new) != bare(old): print(f"poslušano ponovno {a:.1f}-{b:.1f}: \"{' '.join(w['w'] for w in old)}\" je \"{' '.join(w['w'] for w in new)}\"")
            elif same:
                for w in old: w["sure"] = 1
                print(f"dvaput isto {a:.1f}-{b:.1f}: \"{' '.join(w['w'] for w in old)}\", drugi model \"{wt.written(L, a, b)}\"")
            if stay if fits else not same:
                left.append({"s": a, "e": b, "takes": list(dict.fromkeys(" ".join(w["w"] for w in t if a - 0.2 <= (w["s"] + w["e"]) / 2 <= b + 0.2) for t in takes))})
    json.dump(left, open("work/takes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return sentences_of(words)


def analyze(src):
    from faster_whisper import WhisperModel   # pip install --break-system-packages faster-whisper
    os.makedirs("work", exist_ok=True)
    for old in ("work/tr_src.json", "work/regions_src.json", "work/assemble.json", "work/takes.json"):   # E9: of an earlier transcript
        if os.path.exists(old): os.remove(old)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    db = envelope(src); p10 = float(np.percentile(db, 10)); th = round(p10 + 11)
    reg = regions(db, th)
    json.dump({"threshold": th, "noise_floor": p10, "regions": reg, "duration": dur}, open("work/regions.json", "w", encoding="utf-8"))
    m = WhisperModel(os.environ.get("WHISPER_MODEL") or "large-v3", device="cpu", compute_type="int8",
                     cpu_threads=int(os.environ.get("WHISPER_THREADS") or min(10, os.cpu_count() or 2)))
    gloss = os.environ.get("WHISPER_GLOSSARY")
    lines = open(gloss, encoding="utf-8").read().strip().splitlines() if gloss and os.path.exists(gloss) else []
    prompt = lines[0] if lines else "Inzulinska rezistencija, prehrana, salo, šećer, nutricentarzg.com"
    # The words of her own text (second line) only help the second hearing of a hole. In the first hearing Whisper copied
    # them: 77 words at 0.88 with the list, 89 at 0.97 without it, on the same 45 s (24 Dec 2026).
    words = " ".join(lines) or prompt
    # feed a numpy array: passing a path breaks on this PyAV version
    segs, _ = m.transcribe(pcm(src, af="loudnorm"), language="hr", word_timestamps=True, beam_size=5,
                           condition_on_previous_text=False, initial_prompt=prompt)
    out = []
    for s in segs:
        out.append({"text": s.text, "words": [{"w": w.word.strip(), "s": w.start, "e": w.end, "p": w.probability} for w in s.words]})
        print(f"[{s.start:6.2f}-{s.end:6.2f}]" + " ".join(f"{w.word.strip()}" + (f"(?{w.probability:.2f})" if w.probability < 0.8 else "") for w in s.words))
    hear = lambda a, b, hint=words: [
        {"w": w.word.strip(), "s": w.start + a, "e": w.end + a, "p": w.probability}
        for seg in m.transcribe(pcm(src, ss=a, t=b - a), language="hr", word_timestamps=True, beam_size=5,
                                condition_on_previous_text=False, initial_prompt=hint)[0] for w in seg.words]
    # On her voice before the holes are looked for: by Whisper's times a word she did say lay outside its own second, so the place was
    # heard again and the word stood there twice. And once more after it, for the words that came.
    out = timed(src, unlist(out, lambda a, b: hear(a, b, None)), judge=False)
    # E46: with the second model only what Whisper invents goes here, and `listen_again` hears the places where she really speaks. Alone, a
    # hole was heard with the words of her text, and over the orange she squeezed Whisper read out twelve of them.
    knows = on_her_voice(src, [[w["w"], w["s"], w["e"]] for seg in out for w in seg["words"]])[1] is not None
    out = timed(src, fill_holes([] if knows else reg, out, hear), judge=False)
    out = timed(src, listen_again(src, out, hear, reg) if knows else out)
    out.sort(key=lambda seg: seg["words"][0]["s"] if seg["words"] else 0.0)
    for seg in out: seg["words"] = [{k: v for k, v in w.items() if k not in ("again", "sure")} for w in seg["words"]]     # only `doubled` and `timed` ask for them
    json.dump(out, open("work/tr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    gaps = [(round(reg[k][1], 2), round(reg[k + 1][0], 2)) for k in range(len(reg) - 1) if reg[k + 1][0] - reg[k][1] > 0.3]
    print(f"\nduration {dur:.2f}s  noise floor {p10:.1f} dB  threshold {th} dB")
    print(f"speech from {reg[0][0]:.2f} to {reg[-1][1]:.2f}  (check clicks: a lone short region before speech is not a word)")
    print("pauses > 0.3 s:", gaps)
    label = "work/label.ttf"  # forward slash: a Windows backslash breaks ffmpeg's filter parser
    if not os.path.exists(label):
        import shutil
        shutil.copy(os.path.join(FONTS, "Inter-Bold.ttf"), label)
    for name, ss, t in [("start", 0, 4), ("end", max(0, dur - 5), 5)]:
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(t), "-i", src, "-vf",
             f"fps=5,scale=120:-1,drawtext=text='%{{pts\\:hms}}':x=3:y=3:fontsize=13:fontcolor=yellow:fontfile={label}:"
             "box=1:boxcolor=black,tile=10x2",
             "-frames:v", "1", f"work/sheet_{name}.png"])
    print("contact sheets: work/sheet_start.png work/sheet_end.png (pts relative to sheet start)")


# ---------------------------------------------------------------- timeline
# Every sign č, ć, đ, š and ž (and their capitals) can turn into when UTF-8 is read as cp1250, cp1252 or Latin-1, upper
# cased and written back: "MOĹ˝DA" for "MOŽDA", and "SVJEżE" for "SVJEŽE" after a round trip (Hermes test, 16 Dec).
BROKEN = set("ÄÅäåĹĺĽľŒœŚśŤťżŻˇ˝†‡")


def broken_letters(text: str) -> str:
    """The first word whose letters went through the wrong encoding, else empty. No Croatian word has any of them."""
    return next((w for w in str(text).split() if BROKEN & set(w)), "")


def without(ranges, cut):
    """ranges minus the cut ones, in order."""
    out = [[a, b] for a, b in ranges]
    for x, y in cut:
        out = [p for a, b in out for p in ([[a, b]] if y <= a or x >= b else [[a, x], [y, b]]) if p[1] - p[0] > 1e-6]
    return out


def whole_parts(iv, whole):
    """E9: what the pause rule took out of a part that must stay whole (sped work, pouring) comes back."""
    out = [list(iv[0])]
    for s, e in iv[1:]:
        for a, b in sorted(whole):
            a2, b2 = max(a, out[-1][1]), min(b, s)
            if b2 - a2 <= 1e-6: continue
            if a2 - out[-1][1] < 1e-6: out[-1][1] = b2
            else: out.append([a2, b2])
        out.append([s, e])
    return out


def assembled(cfg):
    """E9: how `assemble` made this source: {"pieces": [{s, e, speed, at, dur}], "whole": [[s, e]]}. Empty for a plain one."""
    try:
        d = json.load(open("work/assemble.json", encoding="utf-8"))
        if os.path.normpath(d["src"]) == os.path.normpath(cfg["src"]): return d
    except (OSError, ValueError, KeyError):
        pass
    return {"pieces": [], "whole": []}


def from_source(cfg, t):
    """Second t of the original recording in the assembled source; None when that moment was left out."""
    for p in assembled(cfg)["pieces"]:
        if p["s"] - 0.02 <= t <= p["e"] + 0.02: return p["at"] + min(p["dur"], max(0.0, (t - p["s"]) / p["speed"]))
    return None


def corrected(said, to):
    """E42: the words of a correction with the times of the words they stand for. said: [[word, start, end], ...] as heard, to: the
    words as they shall be written. A word that is the same, or nearly, keeps its own time; only what is really new shares the
    time of what it replaces. Hermes corrects by whole sentences: one correction of 43 words once spread them evenly by their
    letters over 24 s, and the captions of that part ran up to a second and a half away from her voice."""
    import difflib
    if not to: return []
    bare = lambda w: re.sub(r"[^\wčćđšž]", "", w.lower())
    a, b = [bare(x[0]) for x in said], [bare(x) for x in to]; n, m = len(a), len(b)
    alike = [[1.0 if x == y else difflib.SequenceMatcher(None, x, y).ratio() for y in b] for x in a]
    best = [[0.0] * (m + 1) for _ in range(n + 1)]              # the pairs, in order, that are most alike together
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            pair = best[i + 1][j + 1] + alike[i][j] if alike[i][j] >= 0.5 else -1.0
            best[i][j] = max(pair, best[i + 1][j], best[i][j + 1])
    twin, i, j = {}, 0, 0
    while i < n and j < m:
        if alike[i][j] >= 0.5 and best[i][j] == best[i + 1][j + 1] + alike[i][j]: twin[j] = i; i += 1; j += 1
        elif best[i][j] == best[i + 1][j]: i += 1
        else: j += 1
    out, j = [None] * m, 0
    for j, i in twin.items(): out[j] = [to[j], said[i][1], said[i][2]]
    j = 0
    while j < m:
        if out[j]: j += 1; continue
        k = j
        while k < m and not out[k]: k += 1                       # to[j:k] are new
        before, after = twin.get(j - 1, -1), twin.get(k, n)
        if after - before > 1: s, e = said[before + 1][1], said[after - 1][2]                # in place of these words
        elif before >= 0 and after < n and said[after][1] - said[before][2] > 0.15 * (k - j): s, e = said[before][2], said[after][1]   # in the pause
        elif before >= 0:                                        # nothing there: they share the word before
            j0 = j - 1; s, e = said[before][1], said[before][2]
            L = np.cumsum([0] + [len(w) + 1.0 for w in to[j0:k]]); L = L / L[-1]
            for q in range(j0, k): out[q] = [to[q], s + L[q - j0] * (e - s), s + L[q - j0 + 1] * (e - s)]
            j = k; continue
        else: s, e = max(0.0, said[0][1] - 0.2 * k), said[0][1]
        L = np.cumsum([0] + [len(w) + 1.0 for w in to[j:k]]); L = L / L[-1]
        for q in range(j, k): out[q] = [to[q], s + L[q - j] * (e - s), s + L[q - j + 1] * (e - s)]
        j = k
    return out


def correct_near(raw, src, dst, near, gone):
    """E42: a caption mom corrected. raw: [[word, start, end], ...], changed in place. Only the run of words nearest to second `near` is
    hers; the seconds of the transcript and of the captions differ a little, so a limit in seconds once lost two of three. What was
    cut out in the middle of it (`gone`) she does not see, and it stays where it is. False: these words stand nowhere."""
    seen = [k for k, (_, s, e) in enumerate(raw) if not any(a <= (s + e) / 2 <= b for a, b in gone)]
    for places in (seen, range(len(raw))):
        places = list(places); runs = [places[i:i + len(src)] for i in range(len(places) - len(src) + 1)]
        runs = [r for r in runs if [raw[k][0] for k in r] == src]
        if runs: break
    else: return False
    run = min(runs, key=lambda r: abs(raw[r[0]][1] - near))
    between = [raw[k] for k in range(run[0], run[-1]) if k not in run]
    raw[run[0]:run[-1] + 1] = sorted(corrected([raw[k] for k in run], dst) + between, key=lambda w: w[1])
    return True


class Edit:
    def __init__(self, cfg, made=None):
        """made: the parts and zooms of a picture and a voice that are there already (`layers`). The words may be other ones since; the
        cuts are not looked for again, or the captions would stand on another cut than the one she hears."""
        self.c = cfg
        r = json.load(open("work/regions.json", encoding="utf-8"))
        S, E = cfg["start"], cfg["end"]
        self.REG = [x for x in r["regions"] if x[1] > S and x[0] < E]
        self.words = self.fixed_words()
        bad = broken_letters(" ".join([str(cfg.get("title", "")), str(cfg.get("subtitle", ""))] + [w[0] for w in self.words]))
        if bad:
            sys.exit(f"broken letters: {bad}. tr.json and config.json must be UTF-8")
        self.words, sure = on_her_voice(cfg["src"], self.words); self.exact = sure is not None
        # A false start before `start` and what she says after `end` are not in the video. They used to stand at its second 0, and the
        # cover, which waits for `until_word`, found that word there and left at once.
        self.words = [w for w in self.words if w[2] > S and w[1] < E]
        if cfg.get("clean_regions", True): self.clean_regions()
        self.timed = self.snap()
        natural = cfg.get("pace", "natural") == "natural"
        cut = self.drop_parts()            # E34: parts that must not be in the video
        if made: self.iv, self.zs, self.cuts = made["iv"], made["zs"], made["cuts"]
        else: self.look_for_cuts(S, E, natural, cut)
        self.DUR = sum(e - s for s, e in self.iv)
        self.TW = [(w, self.remap(s), self.remap(e)) for w, s, e in self.timed]

    def hear_cleaned(self):
        """E43: under a hood or a mixer that never stops the second model recognises less than half of the words, and Whisper's times would
        stay. In her cleaned voice (work/voice.wav, as long as the video) it may hear them after all, and that is what the viewer hears."""
        if self.exact or not os.path.exists("work/voice.wav"): return
        ahead = advance_of(self.c)                       # the mix leaves out this much of its beginning
        words, sure = on_her_voice("work/voice.wav", [[w, s + ahead, e + ahead] for w, s, e in self.TW])
        if sure is None: return
        self.TW = [(w, max(0.0, s - ahead), max(0.02, e - ahead)) for w, s, e in words]; self.subs()
        print("vrijeme riječi: izmjereno na očišćenom glasu", flush=True)

    def look_for_cuts(self, S, E, natural, cut):
        iv = self.natural_iv(S, E) if natural else self.tight_iv(S, E)
        iv[0][0] = S; iv[-1][1] = E
        at = {iv[i][0] for i in self.turns} if natural else set()
        iv = without(whole_parts(iv, assembled(self.c)["whole"]), cut)
        if not iv:
            sys.exit("drop leaves nothing of the video between start and end")
        if natural:                        # the zoom may also change where a part was dropped: it hides the jump
            ends = {b for _, b in cut}
            self.turns = {i for i, x in enumerate(iv) if i and (x[0] in at or x[0] in ends)}
        # E15: snap every cut to the frame grid so video and audio are cut at exactly the same instants (no drift)
        iv = [[round(s * FPS) / FPS, round(e * FPS) / FPS] for s, e in iv]
        self.iv = iv
        self.cuts = sum(b[0] - a[1] > 0.5 / FPS for a, b in zip(iv, iv[1:]))   # real cuts; a zoom change removes no time
        zs, z, last = [], False, 0.0       # punch-in toggles only at real pauses, at most every 1.8 s
        for i, (s, e) in enumerate(iv):
            # natural pace: only between sentences and at most every 4 s; tight pace: at every long cut, 1.8 s
            turn = i in self.turns if natural else i > 0 and s - iv[i - 1][1] >= 0.30
            if turn and self.remap(s) - last >= (4.0 if natural else 1.8): z = not z; last = self.remap(s)
            zs.append(z)
        self.zs = zs

    def drop_parts(self):
        """E34: cfg `drop` [[s, e], ...] in seconds of src: a cough, a sentence mom cut in her app, someone walking by.
        Their words leave the captions and their sound is no speech any more, so the pause around the place gets the
        length its punctuation asks for. The words keep the times they had before the drop."""
        cut = sorted([float(a), float(b)] for a, b in self.c.get("drop") or [] if float(b) > float(a))
        if not cut:
            return []
        stay = [k for k, (_, s, e) in enumerate(self.timed) if not any(a <= (s + e) / 2 <= b for a, b in cut)]
        if not stay:
            sys.exit("drop takes every word of the video")
        self.words = [self.words[k] for k in stay]; self.timed = [self.timed[k] for k in stay]
        self.REG = [r for r in without(self.REG, cut) if r[1] - r[0] > 0.05]
        self.groups = {}
        for k, (_, s, e) in enumerate(self.timed):
            m = (s + e) / 2
            r = min(range(len(self.REG)), key=lambda r: max(self.REG[r][0] - m, m - self.REG[r][1], 0))
            self.groups.setdefault(r, []).append(k)
        return cut

    def tight_iv(self, S, E):
        """`"pace": "tight"`: the cut before E19, every pause over 0.35 s becomes 0.23 s."""
        cfg = self.c
        pre, post = cfg.get("pre", 0.08), cfg.get("post", 0.15)
        iv = []
        for s, e in self.REG:
            s2, e2 = max(S, s - pre), min(E, e + post)
            keep = iv and any(iv[-1][1] <= a + post + 0.01 and s2 >= b - pre - 0.01 for a, b in cfg.get("keep_pauses", []))
            if iv and (s2 - iv[-1][1] < 0.12 or keep): iv[-1][1] = e2
            else: iv.append([s2, e2])
        return iv

    def natural_iv(self, S, E):
        """E19: a pause keeps the length its place in the sentence asks for, so the video breathes.
        Sentence end up to `pause_sentence` (0.70 s), after a question or a line of 3 words or fewer up to
        `pause_beat` (0.90), comma up to `pause_comma` (0.45), no punctuation up to `pause_inside` (0.40).
        A cut that would save less than `min_cut` (0.30 s) is not made: every cut is a visible jump of her
        face, and 0.1 to 0.2 s is not worth one. What goes is the middle of the pause: 60 % of the air
        stays after her word (the sound of it dies out, she breathes), 40 % before the next one."""
        c, R = self.c, self.REG
        keep = c.get("keep_pauses", [])
        lim = {"beat": c.get("pause_beat", 0.90), "sentence": c.get("pause_sentence", 0.70),
               "comma": c.get("pause_comma", 0.45), "inside": c.get("pause_inside", 0.40)}
        idx_of = {r: max(v) for r, v in self.groups.items()}   # last word said in each region
        iv = [[S, E]]; self.cut_log = []; self.turns = set(); last = None; busy = busy_at(c)
        for r in range(len(R) - 1):
            last = idx_of.get(r, last)
            a, b = R[r][1], R[r + 1][0]; gap = b - a
            kind = "inside" if last is None else self.pause_kind(last)
            turn = kind in ("sentence", "beat")
            shows = any(x < b and y > a for x, y in busy)     # E48: she tastes it, and the pause would have been cut to 0.9 s
            if shows or any(a >= k0 - 0.16 and b <= k1 + 0.16 for k0, k1 in keep) or gap - lim[kind] < c.get("min_cut", 0.30):
                if turn and gap >= 0.30:      # no time is removed, the zoom may change as her next sentence starts
                    iv[-1][1] = b - 0.1; iv.append([b - 0.1, E]); self.turns.add(len(iv) - 1)
                continue
            iv[-1][1] = a + 0.6 * lim[kind]; iv.append([b - 0.4 * lim[kind], E])
            if turn: self.turns.add(len(iv) - 1)
            self.cut_log.append((a, gap, lim[kind], kind, self.words[last][0] if last is not None else ""))
        return iv

    def pause_kind(self, k):
        """What the pause after word k is: beat, sentence, comma or inside, read from the punctuation."""
        bare = [w[0].strip("\u201e\u201c\"") for w in self.words]
        end = bare[k][-1:]
        if end not in ".?!":
            return "comma" if end in ",:;" and end else "inside"
        n, j = 1, k - 1
        while j >= 0 and bare[j][-1:] not in (".", "?", "!"):
            n += 1; j -= 1
        return "beat" if end == "?" or n <= 3 else "sentence"

    def fixed_words(self):
        raw = [[w["w"].strip(), w["s"], w["e"]] for s in json.load(open("work/tr.json", encoding="utf-8")) for w in s["words"]]
        gone = [[float(a), float(b)] for a, b in self.c.get("drop") or []]
        for fx in self.c.get("fixes", []):
            src, dst, after = fx["from"], fx["to"], fx.get("after", -1)
            if fx.get("near") is not None:
                if not correct_near(raw, src, dst, fx["near"], gone): print(f"ispravak nije našao svoje riječi: {' '.join(src)}")
                continue
            i = 0
            while i <= len(raw) - len(src):
                if [x[0] for x in raw[i:i + len(src)]] == src and raw[i][1] >= after:
                    raw[i:i + len(src)] = corrected(raw[i:i + len(src)], dst); i += len(dst)
                else: i += 1
        return raw

    def clean_regions(self):
        """Camera handling (reaching for the phone, stopping or starting a clip) is quiet noise that the analyze
        threshold counts as speech. Drop short regions that get no word, and trim a region's tail that runs more than
        0.5 s past its last word when that tail is 22 dB below her speech level."""
        db = envelope(self.c["src"]); m = np.zeros(len(db), bool)
        for a, b in self.REG: m[int(a * 100):int(b * 100)] = True
        if not m.any(): return            # E9: a source that is already only speech
        L = float(np.percentile(db[m], 95)); self.snap(); out = []; self.reg_log = []
        for r, (rs, re_) in enumerate(self.REG):
            idx = self.groups.get(r)
            if not idx:
                if re_ - rs < 1.0: self.reg_log.append(f"dropped wordless {rs:.2f}-{re_:.2f}"); continue
                out.append([rs, re_]); continue
            we = max(self.words[k][2] for k in idx)
            if re_ > we + 0.5 and not any(a <= re_ - 0.1 and we <= b for a, b in assembled(self.c)["whole"]):
                seg = db[int(we * 100):int(re_ * 100)]; loud = np.where(seg > L - 22)[0]
                end = min(re_, max(we + 0.1, we + (loud[-1] + 1) * 0.01 + 0.05 if len(loud) else we + 0.1))
                if end < re_ - 0.2: self.reg_log.append(f"trimmed tail {rs:.2f}-{re_:.2f} to {end:.2f}"); re_ = end
            out.append([rs, re_])
        self.REG = out

    def snap(self):
        """Assign each word to an energy region. Measured times (E43) stay as they are. Whisper's own start early, so without the
        second model the words of a region are stretched over it and keep their relative timing inside."""
        R, W_ = self.REG, self.words; groups = {}
        for k, (w, s, e) in enumerate(W_):
            mid = (s + e) / 2 + (0 if self.exact else 0.15)
            best = min(range(len(R)), key=lambda r: 0 if R[r][0] <= mid <= R[r][1] else min(abs(mid - R[r][0]), abs(mid - R[r][1])))
            groups.setdefault(best, []).append(k)
        self.groups = groups; out = [None] * len(W_)
        if self.exact: return [(w, s, e) for w, s, e in W_]
        for r, idx in groups.items():
            rs, re_ = R[r]; ws, we = W_[idx[0]][1], W_[idx[-1]][2]
            for k in idx:
                f0 = (W_[k][1] - ws) / max(1e-3, we - ws); f1 = (W_[k][2] - ws) / max(1e-3, we - ws)
                out[k] = (W_[k][0], rs + f0 * (re_ - rs), rs + f1 * (re_ - rs))
        return out

    def remap(self, t):
        acc = 0.0
        for s, e in self.iv:
            if t < s: return acc
            if t <= e: return acc + t - s
            acc += e - s
        return acc

    # ---------------- subtitles
    def subs(self):
        def ts(t):
            cs = int(round(max(0, t) * 100)); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

        def clean(w): return re.sub(r"[.,:;?!]+$", "", w.replace("„", "").replace("“", "")).upper()

        TW, DUR = self.TW, self.DUR
        ch, cur = [], []
        sign = lambda k: k < len(TW) and not re.search(r"\w", TW[k][0])      # E20: "%" stays with its number ("OD ČAK 60" / "% MASNOĆA")
        for i, (w, s, e) in enumerate(TW):
            if cur and not sign(i) and (sum(not sign(j) for j in cur) == 3 or s - TW[cur[-1]][2] > 0.45
                                        or len(" ".join(clean(TW[j][0]) for j in cur + [i, i + 1][:1 + sign(i + 1)])) > 17):
                # E20: a caption never ends on a word that belongs to the next one ("NALAZI U" / "NAŠEM TIJELU")
                carry = [cur.pop()] if len(cur) > 1 and clean(TW[cur[-1]][0]) in LEAN else []
                ch.append(cur); cur = carry
            cur.append(i)
            if re.search(r"[.,:;?!]“?$", w): ch.append(cur); cur = []
        if cur: ch.append(cur)
        head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,2,90,90,600,1
Style: Title,Inter ExtraBold,58,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,1,0,3,20,0,8,70,70,230,1
Style: Sub,Inter SemiBold,42,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,0,0,3,14,0,8,70,70,322,1
Style: Series,Inter Black,34,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,4,0,3,12,0,8,70,70,150,1
Style: Note,Inter Black,50,&H00FFFFFF,&H00FFFFFF,&H001E68E2,&H001E68E2,0,0,0,0,100,100,0,0,3,16,0,8,90,90,470,1
Style: End,Inter ExtraBold,66,&H00FFFFFF,&H00FFFFFF,{BOX},{BOX},0,0,0,0,100,100,0,0,3,20,0,2,80,80,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        # intro: the first seconds carry the cover look (big hook + tags), so the platform's default cover
        # (first frame) IS the cover. Banner and captions start when the intro overlay leaves.
        intro = self.c.get("intro"); T = 0.0
        if intro:
            uw = intro.get("until_word")
            hit = next((t for t in TW if t[0] == uw), None) if uw else None
            T = hit[2] + 0.25 if hit else intro.get("dur", 2.5)
        self.intro_T = T
        b0 = max(0, T - 0.15) if intro else 0
        ev = []
        if self.c.get("series"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Series,,0,0,0,,{{\\fad(250,0)}}{self.c['series']}")
        tfs = f"\\fs{self.c['title_size']}" if self.c.get("title_size") else ""
        if self.c.get("title"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Title,,0,0,0,,{{\\fad(250,0){tfs}}}{self.c['title']}")
        if self.c.get("subtitle"): ev.append(f"Dialogue: 1,{ts(b0)},{ts(DUR)},Sub,,0,0,0,,{{\\fad(250,0)}}{self.c['subtitle']}")
        if intro: ch = [idx for idx in ch if TW[idx[0]][1] >= T - 0.05]
        for ci, idx in enumerate(ch):
            cs = TW[idx[0]][1] - 0.04
            nxt = TW[ch[ci + 1][0]][1] - 0.04 if ci + 1 < len(ch) else DUR
            ce = nxt if nxt - TW[idx[-1]][2] < 0.6 else TW[idx[-1]][2] + 0.3
            for k, i in enumerate(idx):
                s = cs if k == 0 else TW[i][1]; e = TW[idx[k + 1]][1] if k + 1 < len(idx) else ce
                parts = [(f"{{\\c{GREEN}}}" + clean(TW[j][0]) + "{\\c&H00FFFFFF&}") if j == i else clean(TW[j][0]) for j in idx]
                pop = "{\\fscx112\\fscy112\\t(0,110,\\fscx100\\fscy100)}" if k == 0 else ""
                ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
        cw = self.c.get("card_from_word")
        card = next((t[1] for t in TW if t[0].strip("„“.,:;?!") == cw), max(0, DUR - 4)) - 0.05 if cw else max(0, DUR - 4)
        if self.c.get("card_style", "book") == "text":   # E13: old plain site card; default is the booking card PNG
            ev.append(f"Dialogue: 2,{ts(card)},{ts(DUR)},End,,0,0,0,,{{\\fscx88\\fscy88\\t(0,160,\\fscx100\\fscy100)\\fad(150,0)}}{self.c.get('card', 'nutricentarzg.com')}")
        self.card_t = card
        # recipe notes: small orange boxes under the banner; t = src seconds, dur = output seconds, \N = line break
        for nt in self.c.get("notes", []):
            t = nt["t"] if "t" in nt else from_source(self.c, float(nt["src_t"]))   # E9: src_t is a second of src.mp4
            if t is None: print(f"note left out, its moment is not in the video: {nt['text']}"); continue
            s = self.remap(t); e = min(DUR - 0.3, s + nt.get("dur", 4.0))
            y = nt.get("y", self.c.get("notes_y"))      # E33: 1365 = under the captions, off a bowl filmed from above
            at = f"\\an8\\pos({W // 2},{int(y)})" if y else ""
            ev.append(f"Dialogue: 2,{ts(s)},{ts(e)},Note,,0,0,0,,{{{at}\\fscx85\\fscy85\\t(0,160,\\fscx100\\fscy100)\\fad(150,200)}}{nt['text']}")
        open("work/subs.ass", "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
        bad = broken_letters(open("work/subs.ass", encoding="utf-8").read())   # what libass will draw, read back
        if bad:
            sys.exit(f"broken letters in work/subs.ass: {bad}")
        return card

    # ---------------- zoom: punch at pauses + slow drift inside shots (never flickers)
    def zoom_curve(self):
        punch = self.c.get("zoom", "punch") == "punch"
        starts = [self.remap(s) for s, e in self.iv]; shots, cur = [], 0
        for i in range(1, len(self.iv)):
            if self.zs[i] != self.zs[i - 1]: shots.append((starts[cur], starts[i], self.zs[cur])); cur = i
        shots.append((starts[cur], self.DUR, self.zs[cur]))
        z = np.ones(int(round(self.DUR * FPS)) + 2)
        for k, (a, b, close) in enumerate(shots):
            i0, i1 = int(round(a * FPS)), int(round(b * FPS))
            p = np.linspace(0, 1, max(1, i1 - i0)); ease = p * p * (3 - 2 * p)
            if punch:
                z0, d = (1.12 if close else 1.0), (0.05 if b - a > 2.5 else 0.025)
                z[i0:i1] = z0 - d * ease if close else z0 + d * ease
            else:
                z[i0:i1] = 1.0 + 0.08 * ease if k % 2 == 0 else 1.08 - 0.08 * ease
        return z


# ---------------------------------------------------------------- music (original, synthesized, royalty free)
def make_music(path, dur):
    from scipy.signal import lfilter, fftconvolve, butter, sosfilt
    from scipy.io import wavfile
    SR = 44100; N = int(SR * dur); rng = np.random.default_rng(7)
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)

    def place(b, s, t):
        i = int(t * SR)
        if i < len(b): j = min(len(b), i + len(s)); b[i:j] += s[:j - i]

    def pluck(m, d=1.0, v=0.3):
        p = int(SR / hz(m)); n = int(d * SR); x = np.zeros(n); x[:p] = lfilter([.5, .5], [1], rng.uniform(-1, 1, p))
        a = np.zeros(p + 2); a[0] = 1; a[p] = a[p + 1] = -0.996 / 2
        y = lfilter([1], a, x); y[-1300:] *= np.linspace(1, 0, 1300); return y * v

    def kick(v=.45):
        t = np.arange(int(.35 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(45 + 75 * np.exp(-t * 30)) / SR) * np.exp(-t * 9) * v

    def shaker(v):
        t = np.arange(int(.07 * SR)) / SR
        return sosfilt(butter(4, 6000, 'hp', fs=SR, output='sos'), rng.uniform(-1, 1, len(t))) * np.exp(-t * 60) * np.minimum(1, t / .008) * v

    def bass(m, d, v):
        t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * hz(m) * t) + .2 * np.sin(4 * np.pi * hz(m) * t)) * np.minimum(1, t / .02) * np.exp(-t * 1.5) * v

    def pad(notes, d, v=.06):
        t = np.arange(int((d + 1.5) * SR)) / SR; s = np.zeros(len(t))
        for m in notes:
            for c in (-5, 0, 5): s += np.sin(2 * np.pi * hz(m) * 2 ** (c / 1200) * t + rng.uniform(0, 6))
        return s * np.minimum(1, t / 1.2) * np.where(t < d, 1, np.exp(-(t - d) / .5)) * v / len(notes)

    beat = 60 / 100; bar = 4 * beat
    chords = [(41, [65, 69, 72]), (36, [64, 67, 72]), (38, [62, 65, 69]), (34, [62, 65, 70])]
    pl, dr, bs, pd = (np.zeros(N) for _ in range(4)); t = 0.0; i = 0
    while t < dur:
        root, ch = chords[i % 4]
        for k, m in enumerate([ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[2]]):
            place(pl, pluck(m, 1.0, .30 if k % 4 == 0 else .22), t + k * beat / 2)
        for b in range(4):
            if b in (0, 2): place(dr, kick(), t + b * beat)
            place(dr, shaker(.05), t + b * beat + beat / 2); place(dr, shaker(.025), t + b * beat + beat * .75)
        place(bs, bass(root, beat * 1.8, .22), t); place(bs, bass(root, beat * 1.8, .18), t + 2 * beat)
        place(pd, pad(ch, bar), t); t += bar; i += 1
    pl = sosfilt(butter(2, 4500, 'lp', fs=SR, output='sos'), pl)
    st = lambda x, p=0: np.stack([x * (1 - p) ** .5 * .9, x * (1 + p) ** .5 * .9], 1)
    x = st(pl, .25) + st(dr) + st(bs) + st(pd, -.2)
    tt = np.arange(int(1.6 * SR)) / SR; out = []
    for c in range(2):
        ir = sosfilt(butter(2, 5000, 'lp', fs=SR, output='sos'), rng.normal(0, 1, len(tt))) * np.exp(-tt / .35); ir /= np.sqrt((ir ** 2).sum())
        out.append(x[:, c] * .8 + fftconvolve(x[:, c], ir)[:N] * .44)
    x = sosfilt(butter(2, 60, 'hp', fs=SR, output='sos'), np.stack(out, 1), axis=0); x = x / np.abs(x).max() * .89
    wavfile.write(path, SR, (x * 32767).astype(np.int16))


# ---------------------------------------------------------------- intro overlay (= the cover)
def keep_together(title):
    """The title in pieces a line may break between: "5 + 5" and "200 g" stay on one line."""
    out = []
    for w in title.split():
        sign = not re.search(r"\w", w)
        if out and (sign or not re.search(r"\w", out[-1][-1:]) and out[-1][-1:] in "+=≠<>/&" or
                    re.fullmatch(r"\d+([.,]\d+)?", out[-1].split()[-1]) and w.lower().strip(".,!?") in ("g", "kg", "ml", "dl", "kcal", "%", "mg")):
            out[-1] += " " + w
        else: out.append(w)
    return out


def intro_png(cfg, path):
    """Transparent 1080x1920 overlay for the first seconds: soft dark band, big hook, green sub pill, food tags.
    cfg intro: {"title", "sub", "y" (top of hook, default 860), "until_word", "tags": [{"text","x","y","color","note"}]}"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    it = cfg["intro"]; F = lambda st, sz: ImageFont.truetype(font(st), sz)
    COL = {"green": (62, 142, 65, 255), "orange": (226, 104, 30, 255), "black": (0, 0, 0, 255)}
    y0 = it.get("y", 860)
    band = Image.new("L", (W, H), 0); ImageDraw.Draw(band).rectangle((0, y0 - 40, W, y0 + 340), fill=150)
    band = band.filter(ImageFilter.GaussianBlur(45))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(band)
    d = ImageDraw.Draw(im)
    size = it.get("size", 116)
    while True:
        f = F("Black", size); lines, cur = [], ""
        for w in keep_together(it["title"]):
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= 980 or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        if (len(lines) <= 2 and max(d.textlength(l, font=f) for l in lines) <= 980) or size <= 70: break
        size -= 6
    y = y0
    for l in lines:
        d.text((W / 2, y), l, font=f, fill="white", anchor="mt", stroke_width=max(6, size // 15), stroke_fill="black"); y += size * 1.06

    def pill(cx, y, text, f, fill):
        tw = d.textlength(text, font=f)
        d.rounded_rectangle((cx - tw / 2 - 24, y, cx + tw / 2 + 24, y + f.size + 26), 18, fill=fill)
        d.text((cx, y + 13), text, font=f, fill="white", anchor="mt"); return y + f.size + 26
    if it.get("sub"):
        fs = F("ExtraBold", 48)
        while d.textlength(it["sub"], font=fs) > 900: fs = F("ExtraBold", fs.size - 2)
        pill(W / 2, y + 14, it["sub"], fs, COL["green"])
    for tg in it.get("tags", []):
        yy = pill(tg["x"], tg["y"], tg["text"], F("Black", tg.get("size", 46)), COL.get(tg.get("color", "green")))
        if tg.get("note"):
            d.text((tg["x"], yy + 8), tg["note"], font=F("Black", 38), fill="white", anchor="mt", stroke_width=4, stroke_fill="black")
    im.save(path)


# ---------------------------------------------------------------- E13: name tag + booking card (PNG layers)
def _shadow(im, box, r):
    from PIL import Image, ImageDraw, ImageFilter
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle(box, r, fill=(0, 0, 0, 110))
    return Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))


def name_tag_png(cfg, path, x=50, bottom=1600):
    """Mom's name (green box) and titles (dark box) lower left, below the captions. cfg name_tag: [name, line, ...] or false."""
    from PIL import Image, ImageDraw, ImageFont
    name, *lines = cfg.get("name_tag", NAME_TAG)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fn, fl = ImageFont.truetype(font("ExtraBold"), 54), ImageFont.truetype(font("SemiBold"), 36)
    nw = d.textlength(name, font=fn); lw = max(d.textlength(l, font=fl) for l in lines)
    y1 = bottom - (44 + 48 * len(lines)); y0 = y1 - 88
    im = _shadow(im, (x, y0, x + max(nw, lw) + 56, bottom), 20); d = ImageDraw.Draw(im)
    d.rounded_rectangle((x, y1 - 6, x + lw + 56, bottom), 18, fill=(0, 0, 0, 190))
    d.rounded_rectangle((x, y0, x + nw + 56, y1 + 6), 18, fill=(62, 142, 65, 255))
    d.text((x + 28, y0 + 15), name, font=fn, fill="white")
    for i, l in enumerate(lines): d.text((x + 28, y1 + 18 + i * 48), l, font=fl, fill="white")
    im.save(path)


def book_card_png(cfg, path, top=None):
    """Booking card: line, green NARUČI SE button, site. Default y 1355 to 1611 (below the captions); cfg card_top moves it
    (450 puts it under the banner, for recipe endings where food sits at the bottom of the frame). cfg book_card: [line, button, site].
    The button cannot be clicked; the real link goes in the post or on the profile."""
    from PIL import Image, ImageDraw, ImageFont
    top = cfg.get("card_top", 1355) if top is None else top
    t1, tb, ts = cfg.get("book_card", BOOK_CARD); F = lambda st, sz: ImageFont.truetype(font(st), sz)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f1, fb, fs = F("SemiBold", 40), F("Black", 68), F("ExtraBold", 40)
    pw = 700; px0 = (W - pw) / 2; bw = d.textlength(tb, font=fb) + 120; bh = 104; yb = top + 70; bottom = yb + bh + 82
    im = _shadow(im, (px0, top, px0 + pw, bottom), 28); d = ImageDraw.Draw(im)
    d.rounded_rectangle((px0, top, px0 + pw, bottom), 28, fill=(0, 0, 0, 190))
    d.text((W / 2, top + 16), t1, font=f1, fill="white", anchor="mt")
    d.rounded_rectangle(((W - bw) / 2, yb, (W + bw) / 2, yb + bh), bh / 2, fill=(62, 142, 65, 255), outline="white", width=4)
    d.text((W / 2, yb + bh / 2 + 2), tb, font=fb, fill="white", anchor="mm")
    d.text((W / 2, yb + bh + 18), ts, font=fs, fill="white", anchor="mt")
    im.save(path)


# ---------------------------------------------------------------- render
def zoom_frame(buf, SW, SH, k, fy=0.30):
    """One frame of the zoom: the W x H window of the source, k source pixels per output pixel. E11: OpenCV, about twice
    as fast as PIL's transform and the same picture (tests/unit/test_editor_zoom.py); PIL stays the fallback."""
    tx, ty = SW / 2 - W / 2 * k, SH * fy - H * fy * k
    try:
        import cv2
    except ImportError:
        from PIL import Image
        return Image.frombytes("RGB", (SW, SH), buf).transform((W, H), Image.AFFINE, (k, 0, tx, 0, k, ty), resample=Image.BICUBIC).tobytes()
    half = (k - 1) / 2      # PIL counts from the pixel's corner, OpenCV from its centre
    return cv2.warpAffine(np.frombuffer(buf, np.uint8).reshape(SH, SW, 3), np.float32([[k, 0, tx + half], [0, k, ty + half]]), (W, H),
                          flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).tobytes()


# The settings that live in the final mix. Her cleaned voice and the cut and zoomed picture do not depend on them, so a fast mix may
# change these. Any other one, also one nobody has thought of yet, makes both again.
IN_THE_MIX = {"title", "subtitle", "title_size", "series", "intro", "fixes", "notes", "notes_y", "graphics", "overlays", "name_tag", "card",
              "card_style", "card_top", "book_card", "card_from_word", "music_file", "music_lufs", "music_start", "remake_music",
              "voice_advance", "max_mb", "out", "mix_only"}


def layers_of(cfg):
    """What work/voice.wav and work/zoomed.mkv are made from, as text: another one means they do not belong to this config."""
    st = os.stat(cfg["src"])
    return json.dumps([{k: v for k, v in cfg.items() if k not in IN_THE_MIX and not k.startswith("thumb")}, st.st_size, st.st_mtime_ns], sort_keys=True)


def layers(cfg):
    """The parts and the zooms the two layers were made with, when they are whole and fit this config; else None."""
    try:
        made = json.load(open("work/layers.json", encoding="utf-8"))
        return made if made["of"] == layers_of(cfg) and all(os.path.exists(f) for f in ("work/voice.wav", "work/zoomed.mkv")) else None
    except (OSError, ValueError, KeyError): return None


def render(cfg):
    made = layers(cfg) if cfg.get("mix_only") else None
    if cfg.get("mix_only") and not made: print("mix_only: the layers are not there or belong to another cut, everything is made again", flush=True)
    ed = Edit(cfg, made); src = cfg["src"]; iv, DUR = ed.iv, ed.DUR
    ed.subs()
    print(f"{ed.cuts} cuts, {DUR:.2f}s", flush=True)
    if made: ed.hear_cleaned(); return mix(cfg, ed)
    if os.path.exists("work/layers.json"): os.remove("work/layers.json")      # until both are whole again nothing may stand on them
    # voice: clean + two pass loudnorm (-14 LUFS: a bit louder, she records quietly)
    fc = [f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={e - s - 0.02:.3f}:d=0.02[a{i}]" for i, (s, e) in enumerate(iv)]
    fc.append("".join(f"[a{i}]" for i in range(len(iv))) + f"concat=n={len(iv)}:v=0:a=1[ca]")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", ";".join(fc), "-map", "[ca]", "-c:a", "pcm_s16le", "-ar", "48000", "work/voice_raw.wav"])
    rj = json.load(open("work/regions.json", encoding="utf-8"))
    chain, audio = voice_chain(src, [r for r in rj.get("regions", []) if cfg["start"] <= r[0] < cfg["end"]], rj["noise_floor"], cfg.get("voice_clean"))
    pre = chain + ",acompressor=threshold=-26dB:ratio=2.5:attack=8:release=150:makeup=1"
    m = run(["ffmpeg", "-hide_banner", "-i", "work/voice_raw.wav", "-af", pre + ",loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"])
    j = last_json(m)
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", "work/voice_raw.wav", "-af", pre + "," + ln + ",aresample=48000", "-ac", "2", "work/voice.wav"])
    audio["pause_gap_db"] = pause_gap("work/voice.wav")
    audio["voice_lag_s"] = voice_lag("work/voice_raw.wav", "work/voice.wav")
    json.dump(audio, open("work/audio.json", "w", encoding="utf-8"), indent=1)
    print(f"voice: {audio['clean']} cleaning (SNR {audio['snr_db']} dB), pauses {audio['pause_gap_db']} dB under her voice", flush=True)
    print("voice done", flush=True)
    ed.hear_cleaned()
    # video: native cut, then per-frame sub-pixel zoom (cover 9:16 at 1080x1920)
    # one select filter instead of N trims + concat: trims on one input buffer frames in RAM and get OOM killed on long sources
    # E15: frames s*FPS .. e*FPS-1 exactly, so every segment has as many frames as its audio has seconds * FPS
    sel = "+".join(f"between(t,{s - 0.25 / FPS:.4f},{e - 0.75 / FPS:.4f})" for s, e in iv)
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"fps={FPS},select='{sel}',setpts=N/{FPS}/TB", "-an", "-c:v", "ffv1", "work/native.mkv"])
    SW, SH = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                       "work/native.mkv"], capture_output=True, text=True).stdout.strip().split(","))
    z = ed.zoom_curve(); fy = 0.30; cover = max(W / SW, H / SH)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "work/native.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", "work/zoomed.mkv"], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = dec.stdout.read(SW * SH * 3)
        if len(buf) < SW * SH * 3: break
        k = 1 / (cover * z[min(i, len(z) - 1)])
        enc.stdin.write(zoom_frame(buf, SW, SH, k, fy)); i += 1
    enc.stdin.close()
    if enc.wait() or dec.wait(): sys.exit("the zoomed picture is not whole, ffmpeg ended with an error")
    json.dump({"of": layers_of(cfg), "iv": iv, "zs": ed.zs, "cuts": ed.cuts}, open("work/layers.json", "w", encoding="utf-8"))
    print("zoom done", flush=True)
    mix(cfg, ed)


def graphics_of(cfg, ed, draw=True):
    """E22: the HyperFrames graphics of server/graphics as layers for mix. Never an error: without Node, HyperFrames or
    a graphic that fits, the video goes out as before. draw=False (plan) only says which ones would be left out."""
    wanted = cfg.get("graphics") or []
    if not wanted or os.environ.get("MAMA_GRAPHICS") == "0": return []
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "graphics"))
        import gfx
        tag = cfg.get("name_tag", NAME_TAG); first = ed.intro_T if cfg.get("intro") else 3.0
        free_from = first + 5.1 if tag else ed.intro_T + 0.2
        low_card = cfg.get("card_style", "book") == "book" and cfg.get("card_top", 1355) > 1000
        free_to = ed.card_t if low_card else ed.DUR - 0.4
        said = " ".join(w for w, _, _ in ed.TW)

        def when(t):
            """The moment the caption shows that word: whisper's own starts run up to 0.2 s off, and a drawing next to
            its word must come with it."""
            near = min(range(len(ed.words)), key=lambda k: abs(ed.words[k][1] - t), default=None)
            return ed.TW[near][1] if near is not None and abs(ed.words[near][1] - t) < 0.5 else ed.remap(t)
        if draw:
            done = gfx.layers(wanted, when, said, free_from, free_to); out = json.load(open("work/graphics.json", encoding="utf-8"))["left_out"]
        else:
            done, out = gfx.schedule(wanted, when, said + " " + gfx.job_text(gfx.Path(".")), free_from, free_to)
        for d in done: print(f"graphic {d['graphic']} {d['t0']:.2f}-{d['t0'] + d['dur']:.2f}", flush=True)
        for o in out: print(f"graphic {o['graphic']} LEFT OUT: {o['why']}", flush=True)
        return [{**d, "top": gfx.TOP} for d in done]
    except Exception as exc:  # noqa: BLE001 - a decoration must never cost mom her video
        print(f"graphics LEFT OUT: {exc}", flush=True); return []


HD_CRF = 18   # E28: visually lossless for a phone video


def hd_name(out):
    """out.mp4 -> out_hd.mp4"""
    a, b = os.path.splitext(out)
    return f"{a}_hd{b}"


def mix(cfg, ed):
    """Final mix only: reuses work/voice.wav and work/zoomed.mkv. cfg mix_only re-runs just this (about 4 min instead of 15)
    after a music or level change."""
    clear_card(cfg, ed)
    write_timeline(ed, ed.card_t)     # what this render really is: mom's cut changes it without a `plan` before
    DUR = ed.DUR
    # music + final mix (E16)
    mf = cfg.get("music_file") or os.environ.get("MAMA_MUSIC") or os.path.expanduser("~/mama/music/leva-eternity.mp3")   # the last one: Claude in the chat
    if mf and os.path.exists(mf):
        run(["ffmpeg", "-v", "error", "-y", "-i", mf, "-af", "silenceremove=start_periods=1:start_threshold=-50dB", "-ar", "44100", "-ac", "2", "work/music.wav"])
    elif not os.path.exists("work/music.wav") or cfg.get("remake_music"): make_music("work/music.wav", DUR + MUSIC_SKIP_MAX + 5)
    mo, edge = (0.0, 0.0) if cfg.get("music_start") == 0 else music_start("work/music.wav")
    mo = float(cfg.get("music_start", mo))
    longer_music("work/music.wav", mo + DUR + 0.5)   # E30
    try:
        audio = json.load(open("work/audio.json", encoding="utf-8"))
    except (OSError, ValueError):
        audio = {}
    audio.update({"music_start_s": mo, "music_start_vs_body_db": edge})
    json.dump(audio, open("work/audio.json", "w", encoding="utf-8"), indent=1)
    print(f"music from {mo:.1f} s of the track", flush=True)
    mm = run(["ffmpeg", "-hide_banner", "-ss", f"{mo:.2f}", "-i", "work/music.wav", "-af", "ebur128", "-f", "null", "-"])
    va = advance_of(cfg)
    gain = cfg.get("music_lufs", MUSIC_LUFS) - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", mm)[-1])
    fo = DUR - 0.3
    fc = (f"[2:a]aresample=48000,atrim={mo:.3f}:{mo + DUR:.3f},asetpts=PTS-STARTPTS,volume={gain:.2f}dB,afade=t=in:d=0.4,afade=t=out:st={DUR - 1.5:.3f}:d=1.5[mus];"
          f"[1:a]atrim=start={va:.3f},asetpts=PTS-STARTPTS,apad=whole_dur={DUR:.3f},asplit[vo][sc];[mus][sc]sidechaincompress=threshold=0.04:ratio=3:attack=40:release=450[duck];"
          f"[vo][duck]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false,afade=t=out:st={fo:.3f}:d=0.3[aout];"
          f"[0:v]unsharp=5:5:0.45:5:5:0,{assfilter()},fade=t=out:st={fo:.3f}:d=0.3,format=yuv420p[vout]")
    extra = []
    if cfg.get("intro"):
        T = ed.intro_T; clear_chin(cfg); intro_png(cfg, "work/intro.png")
        fc = fc.replace(f"{assfilter()},fade=t=out", f"{assfilter()}[vs];[3:v]format=rgba,fade=t=out:st={T - 0.35:.3f}:d=0.35:alpha=1[ov];"
                        f"[vs][ov]overlay=0:0:enable='lte(t,{T:.3f})',fade=t=out")
        extra = ["-loop", "1", "-t", f"{DUR:.3f}", "-i", "work/intro.png"]
    # E13 PNG layers: name tag for 5 s when the intro leaves (3 s without intro), booking card from card_from_word to the end,
    # plus cfg overlays [{"png", "t0": seconds | "intro" | "card", "dur" (optional, else to the end)}]
    lay = list(cfg.get("overlays", []))
    if cfg.get("name_tag", NAME_TAG):
        name_tag_png(cfg, "work/name_tag.png"); lay.insert(0, {"png": "work/name_tag.png", "t0": "intro", "dur": 5.0})
    if cfg.get("card_style", "book") == "book":
        book_card_png(cfg, "work/book_card.png"); lay.append({"png": "work/book_card.png", "t0": "card"})
    ni = 3 + (1 if cfg.get("intro") else 0)
    for k, o in enumerate(lay):
        t0 = {"card": ed.card_t, "intro": ed.intro_T if cfg.get("intro") else 3.0}[o["t0"]] if isinstance(o["t0"], str) else o["t0"]
        t1 = min(DUR, t0 + o["dur"]) if o.get("dur") else DUR
        fx = f"fade=t=in:st={t0:.3f}:d=0.3:alpha=1" + (f",fade=t=out:st={t1 - 0.35:.3f}:d=0.35:alpha=1" if t1 < DUR else "")
        tail = f",fade=t=out:st={fo:.3f}:d=0.3,format=yuv420p[vout]"
        fc = fc.replace(tail, f"[pv{k}];[{ni + k}:v]format=rgba,{fx}[po{k}];[pv{k}][po{k}]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'" + tail)
        extra += ["-loop", "1", "-t", f"{DUR:.3f}", "-i", o["png"]]
        print(f"layer {o['png']} {t0:.2f}-{t1:.2f}", flush=True)
    for k, g in enumerate(graphics_of(cfg, ed)):
        tail = f",fade=t=out:st={fo:.3f}:d=0.3,format=yuv420p[vout]"
        fc = fc.replace(tail, f"[gv{k}];[{ni + len(lay) + k}:v]setpts=PTS-STARTPTS+{g['t0']:.3f}/TB[gg{k}];"
                        f"[gv{k}][gg{k}]overlay=0:{g['top']}:eof_action=pass:enable='between(t,{g['t0']:.3f},{g['t0'] + g['dur']:.3f})'" + tail)
        extra += ["-i", g["mov"]]
    out = cfg.get("out", "out.mp4")
    # two pass at a bitrate that lands under max_mb (E1: SendUserFile limit; pipeline passes MAX_MAIL_MB, 25)
    mb = float(cfg.get("max_mb", 28.5))
    vk = int(min(6000, mb * 1e6 * 8 / DUR / 1000 - 160))
    base = ["ffmpeg", "-y", "-v", "error", "-i", "work/zoomed.mkv", "-i", "work/voice.wav", "-i", "work/music.wav"] + extra + ["-filter_complex", fc,
            "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-b:v", f"{vk}k", "-maxrate", f"{int(vk * 1.9)}k", "-bufsize", f"{vk * 3}k",
            "-preset", os.environ.get("MAMA_RENDER_PRESET") or "medium", "-profile:v", "high", "-r", str(FPS),
            "-passlogfile", "work/p2", "-t", f"{DUR:.3f}"]
    hd = hd_name(out)
    if os.path.exists(hd): os.remove(hd)   # never leave the full quality file of an older render beside a new out.mp4
    if os.environ.get("MAMA_HD") == "0":
        run(base + ["-pass", "1", "-an", "-f", "null", os.devnull])
    else:
        # E28: the full quality file (constant quality, no mail limit) comes out of the first pass, which draws every
        # frame anyway; only its encoding is extra. mom downloads it in "Moji videi" (D24).
        first = list(base); first[first.index(fc)] = fc + ";[vout]split[vmail][vhd]"; first[first.index("[vout]")] = "[vmail]"
        k = first.index("[aout]"); del first[k - 1:k + 1]
        run(first + ["-pass", "1", "-an", "-f", "null", os.devnull,
                     "-map", "[vhd]", "-map", "[aout]", "-c:v", "libx264", "-crf", str(HD_CRF), "-preset", "veryfast", "-profile:v", "high",
                     "-r", str(FPS), *AAC, "-b:a", "192k", "-t", f"{DUR:.3f}", "-movflags", "+faststart", hd])
        print(f"full quality {hd} {os.path.getsize(hd) / 1e6:.1f} MB", flush=True)
    print("pass 1 done", flush=True)
    # Under its own name only when it is whole: a power cut in this pass left half a video that looked finished to the worker.
    part = out + ".part.mp4"
    run(base + ["-pass", "2", *AAC, "-b:a", "128k", "-movflags", "+faststart", part])
    os.replace(part, out)
    print(f"DONE {out} {DUR:.2f}s {os.path.getsize(out) / 1e6:.1f} MB", flush=True)


def get_cv2():
    """Haar face/eye cascades: the preinstalled OpenCV 5 lacks them, so use a private 4.x copy."""
    import importlib
    try:
        import cv2
        if hasattr(cv2, "CascadeClassifier"): return cv2
    except ImportError: pass
    tgt = os.path.expanduser("~/.cache/cv4")
    if not os.path.isdir(os.path.join(tgt, "cv2")):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", tgt, "--no-deps", "opencv-python-headless==4.10.0.84"], check=True)
    for m in [m for m in sys.modules if m == "cv2" or m.startswith("cv2.")]: del sys.modules[m]
    sys.path.insert(0, tgt); importlib.invalidate_caches()
    import cv2
    return cv2


FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def fontsdir():
    """The fonts folder as an ffmpeg filter option value; a Windows drive colon needs two backslash escapes."""
    p = FONTS.replace("\\", "/")
    return p[:1] + "\\\\:" + p[2:] if len(p) > 1 and p[1] == ":" else p


def assfilter():
    """Captions with the bundled Inter; fontsdir lets libass find it without a system font install."""
    return f"ass=work/subs.ass:fontsdir={fontsdir()}"


def font(style):
    """E7: Inter ships in server/editor/fonts, so Windows needs no fc-match and Linux no font install."""
    local = os.path.join(FONTS, f"Inter-{style}.ttf")
    if os.path.exists(local):
        return local
    return subprocess.run(["fc-match", f"Inter:style={style}", "-f", "%{file}"], capture_output=True, text=True).stdout


def yunet(cv2):
    """YuNet face detector with 5 landmarks (eyes, nose, mouth corners); model fetched once from opencv_zoo."""
    p = os.path.expanduser("~/.cache/yunet/yunet.onnx")
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        import urllib.request
        urllib.request.urlretrieve("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
                                   "face_detection_yunet/face_detection_yunet_2023mar.onnx", p)
    return cv2.FaceDetectorYN.create(p, "", (320, 320), 0.8)


def frame(src, t):
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                          capture_output=True).stdout


HOOK_GAP, HOOK_LOWEST = 10, 1300     # E29: output pixels under her chin, and the lowest top of the hook


LABEL_UP = 88      # E40: "PROBAVA 1/4" stands this far above the hook when there is little room under her chin


def hook_below(y, box, sw, sh, label=False):
    """E29: the top of the hook, moved down when it would lie on her chin; never moved up. E40: with room for the label."""
    k = max(W / sw, H / sh); chin = (box[1] + box[3]) * k - (sh * k - H) / 2
    return int(round(min(max(y, chin + HOOK_GAP + (LABEL_UP if label else 0)), max(y, HOOK_LOWEST))))


def clear_chin(cfg):
    """E29: Hermes chooses the hook, code measures her chin on the cover frame. No clear face: the hook stays."""
    it = cfg.get("intro")
    if not it: return
    label = next((t for t in it.get("tags") or [] if cfg.get("series") and t.get("text") == cfg["series"]), None)
    try:
        cv2 = get_cv2(); det = yunet(cv2)
        img = cv2.imdecode(np.frombuffer(frame(cfg["src"], cfg["start"]), np.uint8), cv2.IMREAD_COLOR)
        det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
        if f is None: return
        y = it.get("y", 860); new = hook_below(y, f[0][:4], img.shape[1], img.shape[0], bool(label))
    except Exception as exc:  # noqa: BLE001 - the check must never stop a render
        print(f"hook: her chin was not measured ({exc})"); return
    if new != y:
        it["y"] = new; print(f"hook moved from {y} to {new}: {'the series label' if label else 'it'} lay on her chin")
        if label: label["y"] = new - LABEL_UP


CARD_H = 256       # height of the booking card, book_card_png


def card_place(top, faces):
    """E36: where the booking card stands without lying on a face. faces: [(top, bottom)] in output pixels while it shows.
    The wanted place first, then the usual one at the bottom, then under the banner; the wanted one when all are taken."""
    free = lambda y: not any(a < y + CARD_H and b > y for a, b in faces)
    return next((y for y in (top, 1355, 450) if free(y)), top)


def clear_card(cfg, ed):
    """E36: card_top 450 is for a plate at the bottom and no face in the picture. Code looks whether that is so."""
    if cfg.get("card_style", "book") != "book" or not getattr(ed, "iv", None): return
    try:
        cv2 = get_cv2(); det = yunet(cv2); faces = []
        for t in np.linspace(ed.card_t + 0.5, max(ed.card_t + 0.5, ed.DUR - 0.4), 4):
            src = next((s + t - ed.remap(s) for s, e in ed.iv if ed.remap(s) <= t <= ed.remap(e) + 1e-6), None)
            if src is None: continue
            img = cv2.imdecode(np.frombuffer(frame(cfg["src"], src), np.uint8), cv2.IMREAD_COLOR)
            sh, sw = img.shape[:2]; det.setInputSize((sw, sh)); _, f = det.detect(img)
            if f is None: continue
            k = max(W / sw, H / sh); off = (sh * k - H) / 2
            faces += [(b[1] * k - off, (b[1] + b[3]) * k - off) for b in f if b[2] * k > 120]
    except Exception as exc:  # noqa: BLE001 - the check must never stop a render
        print(f"card: her face was not measured ({exc})"); return
    top = cfg.get("card_top", 1355); new = card_place(top, faces)
    if new != top:
        cfg["card_top"] = new; print(f"booking card moved from {top} to {new}: it lay on her face")


def face_scan(cfg, step=0.25):
    """Every kept moment: face box + smile proxy (mouth corner width / eye distance; wider = bigger smile).

    The default reads all frames from one ffmpeg decode instead of spawning it for every quarter second.
    Set MAMA_BATCH_FRAMES=0 for the old serial behaviour, kept as a fallback if a source cannot be decoded.
    """
    cv2 = get_cv2(); det = yunet(cv2); ed = Edit(cfg); out = []
    batch = os.environ.get("MAMA_BATCH_FRAMES", "1") != "0"
    for s, e in ed.iv:
        if batch:
            info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height", "-of", "csv=p=0", cfg["src"]],
                                  capture_output=True, text=True).stdout.strip().split(",")
            if len(info) != 2:
                raise RuntimeError(f"cannot probe source {cfg['src']}")
            sw, sh = map(int, info)
            proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}",
                                     "-i", cfg["src"], "-vf", f"fps={1 / step}", "-f", "rawvideo",
                                     "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            i = 0
            while True:
                raw = proc.stdout.read(sw * sh * 3)
                if len(raw) < sw * sh * 3:
                    break
                t = s + i * step
                img = np.frombuffer(raw, np.uint8).reshape(sh, sw, 3)[:, :, ::-1].copy()
                det.setInputSize((sw, sh)); _, faces = det.detect(img)
                if faces is not None:
                    f = faces[0]
                    ratio = np.linalg.norm(f[12:14] - f[10:12]) / np.linalg.norm(f[6:8] - f[4:6])
                    _, encoded = cv2.imencode(".png", img)
                    out.append((float(ratio), float(t), encoded.tobytes(), tuple(int(v) for v in f[:4])))
                i += 1
            proc.stdout.close()
            proc.wait()
            if proc.returncode:
                raise RuntimeError(f"ffmpeg failed while extracting candidate frames ({proc.returncode})")
        else:
            for t in np.arange(s, e, step):
                png = frame(cfg["src"], t)
                if not png: continue
                img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
                det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
                if f is None: continue
                f = f[0]; ratio = np.linalg.norm(f[12:14] - f[10:12]) / np.linalg.norm(f[6:8] - f[4:6])
                out.append((float(ratio), float(t), png, tuple(int(v) for v in f[:4])))
    return out


CUT_LOOK = (0.35, 0.08)          # E23: seconds before the end of a piece and after the start of the next one
CUT_GROW, CUT_SHRINK, CUT_SHIFT = 1.30, 0.70, 0.22


def scene_changes(cfg):
    """Seconds of src where another shot begins: the pieces of `assemble`, or the joined clips (work/clips.json)."""
    made = [p["at"] for p in assembled(cfg)["pieces"]]
    if made: return made
    try: return [c["s"] for c in json.load(open("work/clips.json", encoding="utf-8"))] if os.path.basename(cfg["src"]) == "src.mp4" else []
    except (OSError, ValueError, KeyError, TypeError): return []


def judge_cut(at, seen, mw, mx, scene=False):
    """Why the faces around one cut look wrong (missing, much bigger or smaller, far off her place), else empty.
    A shot of a bowl from above has no face on either side, and where another shot begins one side may have none: neither
    is a reach for the camera. A face that is there and then gone within one shot still is."""
    if not any(seen): return ""
    if scene: at, seen = zip(*[(t, f) for side in (slice(0, 2), slice(2, 4)) if any(seen[side]) for t, f in zip(at[side], seen[side])])
    for t, f in zip(at, seen):
        if f is None: return f"bez lica na {t:.2f}"
        if f["w"] > CUT_GROW * mw: return f"lice {f['w'] / mw:.1f}x veće na {t:.2f}"
        if f["w"] < CUT_SHRINK * mw: return f"lice {f['w'] / mw:.1f}x manje na {t:.2f}"
        if abs(f["cx"] - mx) > CUT_SHIFT: return f"lice pomaknuto na {t:.2f}"
    return ""


def cut_faces(cfg):
    """E23: her face just before and just after every real cut, in code. A reach for the lens, a lean toward it or
    a hand in front of her shows as a face that is missing, much bigger or far off its usual place; a vision question
    over a sheet of all cuts missed exactly this 3 of 3 times (BUILD_LOG 14 Dec). Writes work/cuts.json, prints the
    cuts that look wrong. The usual face is the median over the kept video, so her framing of the day is the norm."""
    cv2 = get_cv2(); det = yunet(cv2); iv = as_made(cfg); src = cfg["src"]

    def face(t):
        png = frame(src, t)
        if not png: return None
        img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        k = 540 / img.shape[1]; img = cv2.resize(img, (540, int(img.shape[0] * k)))
        det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
        if f is None: return None
        x, y, w, h = (float(v) / img.shape[1] for v in f[0][:4])
        return {"w": round(w, 3), "cx": round(x + w / 2, 3), "cy": round(y * img.shape[1] / img.shape[0] + h * img.shape[1] / img.shape[0] / 2, 3)}

    pieces = [(s, e) for s, e in iv if e - s > 0.3]
    norm = [f for f in (face(s + (e - s) * q) for s, e in pieces for q in (0.25, 0.75)) if f]
    if not norm:
        print("cuts: no face found, E23 not measured"); return {}
    mw = float(np.median([f["w"] for f in norm])); mx = float(np.median([f["cx"] for f in norm]))
    out, there = [], 0.0; scenes = scene_changes(cfg)
    for a, b in zip(iv, iv[1:]):
        there += a[1] - a[0]                                        # b begins at this second of the finished video
        if b[0] - a[1] <= 0.5 / FPS: continue                       # a zoom change, no time removed
        at = [a[1] - CUT_LOOK[0], a[1] - CUT_LOOK[1], b[0] + CUT_LOOK[1], b[0] + CUT_LOOK[0]]
        seen = [face(max(cfg["start"], min(cfg["end"], t))) for t in at]
        why = judge_cut(at, seen, mw, mx, any(at[0] - 0.2 <= t <= at[3] + 0.2 for t in scenes))
        out.append({"src": round(b[0], 2), "out": round(there, 2), "faces": seen, "why": why})
    res = {"median_w": round(mw, 3), "median_cx": round(mx, 3), "cuts": out}
    json.dump(res, open("work/cuts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [c for c in out if c["why"]]
    print(f"cuts: {len(out)} checked, {len(bad)} wrong" + "".join(f"\n  CUT at {c['out']:.2f} (src {c['src']:.2f}): {c['why']}" for c in bad))
    return res


# ---------------------------------------------------------------- E48: she finishes
CLOSING, STILL, BUSY = 15.0, 2.0, 2.5     # seconds of a clip's end that are looked at; how long she may stand still after her last word or
#                                           move; and how much the picture moves when she does something (a bite 9, gestures under 2)


def stir(src, a, b):
    """How much the picture moves, ten times a second from a to b: the mean change of a grey picture of 72x128, over 0.3 s."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0, a):.3f}", "-t", f"{b - a:.3f}", "-i", src, "-vf", "fps=10,scale=72:128",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    f = np.frombuffer(r[:len(r) // 9216 * 9216], np.uint8).reshape(-1, 9216).astype(np.float32)
    return np.convolve(np.pad(np.abs(np.diff(f, axis=0)).mean(1), 1, "edge"), np.ones(3) / 3, "valid") if len(f) > 3 else np.zeros(0)


def reach(m):
    """Where in m (`stir`, up to the end of a recording) she begins to reach for the camera: the beginning of the last big movement, the
    one she stops it with. Seen in 11 of 11 recordings of hers. None when she stops it without one."""
    if len(m) < 20: return None
    calm, tail = float(np.median(m)), max(0, len(m) - 40); k = tail + int(np.argmax(m[tail:])); top = float(m[k])
    if top < max(1.0, 2.5 * calm): return None
    while k and m[k - 1] > calm + 0.15 * (top - calm): k -= 1
    return k


def closing(src, faces):
    """E48: where each clip really ends, into work/closing.json: `reach`, the second at which she reaches for the camera, `end`, just
    before it, or 2 s after her last word or move when she only stands there, and `busy`, where she does something without a word (she
    tastes, drinks, shows). `faces`: the seconds in which her face is seen. The tasting of the fruit cake was recorded and not shown:
    the last word Whisper understood came before it, and the video ended a second after that word."""
    try: clips = [(c["s"], c["e"]) for c in json.load(open("work/clips.json", encoding="utf-8"))]
    except (OSError, ValueError, KeyError, TypeError): clips = [(0.0, json.load(open("work/regions.json", encoding="utf-8"))["duration"])]
    L, out = heard(src), []; talk = [(w["s"], w["e"]) for w in spoken_words("work/tr.json")]
    if L is not None:
        import word_times
        talk += word_times.spoken(L)
    for s, e in clips:
        a = max(s, e - CLOSING); m = stir(src, a, e - 0.1); k = reach(m); grab = e if k is None else a + k * 0.1
        last = max([y for x, y in talk if s <= x < grab - 0.1] or [s]); grab = min(max(grab, last), e)      # later "words" are her hand on the camera
        big, busy = [i for i in range(len(m)) if m[i] >= BUSY and a + i * 0.1 < grab], []
        for i in big:
            if busy and i - busy[-1][1] <= 3: busy[-1][1] = i
            else: busy.append([i, i])
        busy = [[round(a + x * 0.1, 2), round(a + y * 0.1 + 0.1, 2)] for x, y in busy if y - x >= 2]
        done = max([last] + [y for _, y in busy]); shot = [t for t in faces if a <= t < grab]
        out.append({"s": s, "e": e, "said": round(float(last), 2), "reach": round(float(grab), 2), "busy": busy,
                    "end": round(float(max(last + 0.3, min(grab - 0.15, done + STILL))), 2), "face": bool(len(shot) >= 2 * max(0.5, grab - a))})
    json.dump(out, open("work/closing.json", "w", encoding="utf-8"), indent=1)
    for c in out: print(f"kraj snimke {c['s']:.1f}-{c['e']:.1f}: zadnja riječ {c['said']}, poseže za kamerom {c['reach']}, video može do {c['end']}")
    return out


def spoken_words(path):
    """The words of a transcript she really says: without those the second model does not hear (`timed` leaves them a `p` next to nothing;
    of a small word like "i" a low one says nothing) and without what Whisper invents."""
    real = lambda w: w.get("p", 1) >= 0.1 or len(re.sub(r"\W", "", w["w"])) < 4
    return [w for seg in json.load(open(path, encoding="utf-8")) if seg["words"] and not invented(seg["words"]) for w in seg["words"] if real(w)]


def busy_at(cfg):
    """The seconds of cfg's src in which she does something without a word at the end of a clip where her face is seen."""
    try: spans = [b for c in json.load(open("work/closing.json", encoding="utf-8")) if c["face"] for b in c["busy"]]
    except (OSError, ValueError, KeyError, TypeError): return []
    if not assembled(cfg)["pieces"]: return spans if os.path.basename(cfg["src"]) == "src.mp4" else []
    there = [[from_source(cfg, a), from_source(cfg, b)] for a, b in spans]
    return [x for x in there if None not in x and x[1] > x[0]]


def candidates(cfg):
    """work/candidates.png: 24 face crops (widest mouth first, plus the moments after her last word), labelled with
    source seconds. LOOK at it and put 3 frames where she clearly SMILES (eyes too) into cfg thumb_times."""
    from PIL import Image, ImageDraw, ImageFont
    import io
    scan = face_scan(cfg); last = json.load(open("work/regions.json", encoding="utf-8"))["regions"]
    last_word = max(e for s, e in last if e <= cfg["end"])
    tail = [r for r in scan if r[1] > last_word + 0.1][:4]
    picks = list(tail)
    for r in sorted(scan, key=lambda r: -r[0]):
        if len(picks) >= 24: break
        if all(abs(r[1] - p[1]) >= 0.75 for p in picks): picks.append(r)
    fnt = ImageFont.truetype(font("Bold"), 22); G = Image.new("RGB", (220 * 6, 240 * 4))
    for i, (ratio, t, png, (x, y, w, h)) in enumerate(picks):
        im = Image.open(io.BytesIO(png)).convert("RGB"); p = int(w * 0.35)
        im = im.crop((max(0, x - p), max(0, y - p), x + w + p, y + h + p // 2)).resize((220, 240))
        ImageDraw.Draw(im).text((6, 4), f"{t:.2f}", font=fnt, fill="yellow", stroke_width=2, stroke_fill="black")
        G.paste(im, ((i % 6) * 220, (i // 6) * 240))
    G.save("work/candidates.png"); print("work/candidates.png  (first 4 tiles = after her last word)")
    try: closing(cfg["src"], [r[1] for r in scan])
    except Exception as exc:  # noqa: BLE001 - then the video ends by Hermes' eye, as before
        print(f"kraj snimke nije izmjeren: {exc}")


def thumbs(cfg, n=3):
    """Catchy 9:16 covers from frames where she SMILES: cfg thumb_times (chosen by looking at candidates.png);
    fallback = widest mouth frames. Face in the upper third, hook text BELOW the chin (never over the mouth),
    everything inside the centre 4:5 area so profile grids do not crop it. Writes work/thumb_1..n.png."""
    import io
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
    cv2 = get_cv2(); det = yunet(cv2); src = cfg["src"]
    times = cfg.get("thumb_times") or [r[1] for r in sorted(face_scan(cfg), key=lambda r: -r[0])]
    picks = []
    for t in times:
        if any(abs(t - p[0]) < 1.0 for p in picks): continue
        png = frame(src, t); img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        det.setInputSize((img.shape[1], img.shape[0])); _, f = det.detect(img)
        if f is None: continue
        picks.append((t, png, tuple(int(v) for v in f[0][:4])))
        if len(picks) == n: break
    title = cfg.get("thumb_title", cfg.get("title", "")); sub = cfg.get("thumb_sub", cfg.get("subtitle", ""))
    for k, (t, png, (fx, fy_, fw, fh)) in enumerate(picks, 1):
        im = Image.open(io.BytesIO(png)).convert("RGB"); SW, SH = im.size
        c = max(W / SW, H / SH, 0.20 * H / fh)              # face about 20% of the height, never smaller than cover
        im = im.resize((int(SW * c), int(SH * c)), Image.LANCZOS)
        cx, cy = (fx + fw / 2) * c, (fy_ + fh / 2) * c        # face centre -> x middle, y at 27%
        x0 = int(min(max(0, cx - W / 2), im.width - W)); y0 = int(min(max(0, cy - 0.27 * H), im.height - H))
        im = im.crop((x0, y0, x0 + W, y0 + H))
        chin = (fy_ + fh) * c - y0
        im = ImageEnhance.Contrast(im).enhance(1.08); im = ImageEnhance.Color(im).enhance(1.12)
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        top = int(max(chin + 70, 760))
        if cfg.get("thumb_image"):
            # topic photo (e.g. measuring tape around a waist) as background, her smiling face in a ringed circle
            r = int(0.85 * max(fw, fh) * c); fcy = int(cy - y0)
            face = im.crop((W // 2 - r, fcy - r, W // 2 + r, fcy + r)).resize((340, 340), Image.LANCZOS)
            bg = Image.open(cfg["thumb_image"]).convert("RGB"); BW, BH = bg.size; cb = max(W / BW, H / BH)
            bg = bg.resize((int(BW * cb), int(BH * cb)), Image.LANCZOS)
            foc = cfg.get("thumb_image_focus", 0.5)              # vertical position of the subject in the photo, 0..1
            bx = (bg.width - W) // 2; by = int(min(max(0, foc * bg.height - 0.45 * H), bg.height - H))
            im = ImageEnhance.Color(bg.crop((bx, by, bx + W, by + H))).enhance(1.1)
            m = Image.new("L", (340, 340), 0); ImageDraw.Draw(m).ellipse((0, 0, 339, 339), fill=255)
            ImageDraw.Draw(im).ellipse((W // 2 - 182, 300 - 12, W // 2 + 182, 300 + 352), fill="white")
            im.paste(face, (W // 2 - 170, 300), m)
            top = 1080
        grad = np.clip((np.arange(H) - (top - 120)) / 300, 0, 1) * 175
        mask = Image.fromarray(np.repeat(grad[:, None], W, 1).astype(np.uint8))
        im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, mask)
        d = ImageDraw.Draw(im)
        words_ = title.split(); size = 150
        while True:
            f = ImageFont.truetype(font("Black"), size); lines, cur = [], ""
            for w in words_:
                test = (cur + " " + w).strip()
                if d.textlength(test, font=f) <= 960 or not cur: cur = test
                else: lines.append(cur); cur = w
            lines.append(cur)
            if (len(lines) <= 2 and max(d.textlength(l, font=f) for l in lines) <= 960) or size <= 80: break
            size -= 6
        y = top
        for l in lines:
            d.text((W / 2, y), l, font=f, fill="white", anchor="mt", stroke_width=max(6, size // 16), stroke_fill="black"); y += size * 1.08
        if sub:
            fs = ImageFont.truetype(font("ExtraBold"), 52)
            while d.textlength(sub, font=fs) > 900: fs = ImageFont.truetype(font("ExtraBold"), fs.size - 2)
            tw = d.textlength(sub, font=fs); y += 26
            d.rounded_rectangle((W / 2 - tw / 2 - 28, y, W / 2 + tw / 2 + 28, y + fs.size + 34), 22, fill=(62, 142, 65))
            d.text((W / 2, y + 17), sub, font=fs, fill="white", anchor="mt"); y += fs.size + 34
        fb = ImageFont.truetype(font("ExtraBold"), 40)
        d.text((W / 2, min(1580, y + 50)), cfg.get("card", "nutricentarzg.com"), font=fb, fill="white", anchor="mt", stroke_width=3, stroke_fill="black")
        im.save(f"work/thumb_{k}.png"); print(f"work/thumb_{k}.png  frame {t:.2f}s  text block ends y={int(y)} (keep < 1635)")


# ---------------------------------------------------------------- E47: what stands on the screen is what she says
def misquoted(L, said, shown):
    """[(start, end, on the screen, what she says), ...]. said: the words of the transcript in the video, shown: the captions, both
    [[word, start, end], ...] on her voice. A caption may be written better than she says it ("modlu" for "modu"), but a word she does not
    say, one she does say that is missing, or one in the wrong place fits the sound worse than what the transcript has there."""
    import difflib, word_times as wt
    bare = lambda ws: [wt.letters_of(w[0]) for w in ws]; text = lambda ws: " ".join(w[0] for w in ws)
    ways = [x for x in difflib.SequenceMatcher(None, bare(said), bare(shown), autojunk=False).get_opcodes() if x[0] != "equal"]
    time = lambda i1, i2, j1, j2: (min(w[1] for w in said[i1:i2] + shown[j1:j2]), max(w[2] for w in said[i1:i2] + shown[j1:j2]))
    runs = []                                               # places that lie at most two words apart are one: a word that moved is two
    for _, i1, i2, j1, j2 in ways:
        if runs and i1 - runs[-1][1] <= 2 and j1 - runs[-1][3] <= 2 and time(i1, i2, j1, j2)[0] - time(*runs[-1])[1] < 1.0: runs[-1][1], runs[-1][3] = i2, j2
        else: runs.append([i1, i2, j1, j2])
    out = []
    for i1, i2, j1, j2 in runs:
        lo, hi = time(i1, i2, j1, j2)                       # with the word before and the one after, but not across a pause
        beside = lambda ws, i, j: ws[i - (i > 0 and ws[i - 1][2] > lo - 1.0):j + (j < len(ws) and ws[j][1] < hi + 1.0)]
        a, b = beside(said, i1, i2), beside(shown, j1, j2)
        lo, hi = min(w[1] for w in a + b) - 0.1, max(w[2] for w in a + b) + 0.1; part = L[max(0, int(lo / wt.STEP)):int(hi / wt.STEP) + 1]
        alike = lambda x, y: difflib.SequenceMatcher(None, x, y, False).ratio()
        same = alike("".join(bare(said[i1:i2])), "".join(bare(shown[j1:j2]))) >= 0.8                     # "nije mamurluk" for "nijemamo ruk"
        spelled = i2 - i1 == j2 - j1 and all(alike(x, y) >= 0.5 for x, y in zip(bare(said[i1:i2]), bare(shown[j1:j2])))
        worse = wt.fit_words(part, [w[0] for w in a]) - wt.fit_words(part, [w[0] for w in b])
        if worse > MISQUOTED * (4 if same else 2.5 if spelled else 1): out.append((lo + 0.1, hi - 0.1, text(b), text(a)))
    return out


MISQUOTED = 8.0     # log probability by which the transcript has to fit better; two and a half times as much for the same words in
#                     better spelling ("modlu" for "modu" costs 10, "kutiji" for "koti" 17), four times when nearly every letter is the same ("nije mamurluk" for
#                     "nijemamo ruk" 29; "suhe sastojke pomiješamo" for "pomiješamo suhe sastojke" 263)


def unshown(ed, said):
    """[(start, end, text), ...]: sentences she says that are not in the video, in seconds of src.mp4. Not those Hermes dropped on purpose
    (`drop`), and not a sentence she says once more in the video: of two takes one goes."""
    import difflib, word_times as wt
    cut, pieces = [[float(a), float(b)] for a, b in ed.c.get("drop") or []], assembled(ed.c)["pieces"]
    there = lambda t: from_source(ed.c, t) if pieces else t
    shown = [wt.letters_of(w[0]) for w in ed.timed]; out = []
    for u in wt.sentences([[w["w"], w["s"], w["e"]] for w in said]):
        ws = [said[k] for k in u]; at = [there((w["s"] + w["e"]) / 2) for w in ws]; size = [len(wt.letters_of(w["w"])) for w in ws]
        lost = sum(n for t, n in zip(at, size) if t is None or not any(a <= t <= b for a, b in ed.iv))
        if lost < 0.6 * sum(size) or sum(size) < 6 or any(t is not None and a <= t <= b for t in at for a, b in cut): continue
        w = [wt.letters_of(x["w"]) for x in ws]; n = len(w)
        if max((difflib.SequenceMatcher(None, w, shown[i:i + n + 1], autojunk=False).ratio() for i in range(max(1, len(shown) - n + 1))), default=0) >= 0.6: continue
        out.append((round(ws[0]["s"], 1), round(ws[-1]["e"], 1), " ".join(x["w"] for x in ws)))
    return out


def ends_early(ed):
    """(now, should be) in seconds of src.mp4 when something she says or does at the end comes after the end of the video (E48), else None.
    Not when she only stands there for a second more, and only when little of the recording is left: after a good take there may be a
    whole second one."""
    pieces, at = assembled(ed.c)["pieces"], ed.iv[-1][1]
    if pieces:
        p = next((p for p in reversed(pieces) if p["at"] < at - 0.02), pieces[-1]); at = p["s"] + (at - p["at"]) * p["speed"]
    try: c = next(c for c in json.load(open("work/closing.json", encoding="utf-8")) if c["s"] <= at <= c["e"] + 0.05)
    except (OSError, ValueError, KeyError, TypeError, StopIteration): return None
    left, done = c["end"] - at, max([c["said"]] + [b for _, b in c["busy"]])
    if not c["face"] or done < at + 0.3 or left > CLOSING: return None
    if not pieces and any(float(b) > at + 0.5 * left for a, b in ed.c.get("drop") or []): return None
    return round(at, 1), c["end"]


def compare(ed):
    """E47 to E49, into work/said.json: `text`, captions that are not what she says; `left_out`, sentences of hers that are not in the
    video; `end`, when it stops before she does. `plan` prints them for Hermes, the gate reads them before the render."""
    clock = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"; res = {"text": [], "left_out": [], "end": None}
    try:
        base = "work/tr_src.json" if assembled(ed.c)["pieces"] and os.path.exists("work/tr_src.json") else "work/tr.json"
        res["left_out"] = [{"s": a, "e": b, "text": t} for a, b, t in unshown(ed, spoken_words(base))]
        if (e := ends_early(ed)): res["end"] = {"now": e[0], "should": e[1]}
        L = heard(ed.c["src"])
        if L is not None and ed.exact:
            kept = lambda s, e: any(a <= (s + e) / 2 <= b for a, b in ed.iv)
            said = [[w["w"], w["s"], w["e"]] for w in spoken_words("work/tr.json") if kept(w["s"], w["e"])]
            res["text"] = [{"at": clock(ed.remap(a)), "src": round(a, 2), "shown": x, "said": y} for a, b, x, y in
                           misquoted(L, said, [w for w in ed.timed if kept(w[1], w[2])])]
    except Exception as exc:  # noqa: BLE001 - a check that breaks must not cost her the video
        print(f"titlovi i govor nisu uspoređeni: {exc}")
    json.dump(res, open("work/said.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for x in res["text"]: print(f"NOT WHAT SHE SAYS at {x['at']} (src {x['src']}): on screen \"{x['shown'] or '(nothing)'}\", she says \"{x['said'] or '(nothing)'}\"")
    for x in res["left_out"]: print(f"NOT IN THE VIDEO (src.mp4 {x['s']} to {x['e']}): \"{x['text']}\"")
    if res["end"]: print(f"ENDS TOO EARLY: at {res['end']['now']} s of src.mp4, she finishes at {res['end']['should']}")
    return res


def write_timeline(ed, card):
    """E4: the plan as data. work/plan.json maps every kept source interval to its place in the output
    (the review page and the worker translate "fix at 0:23" into source seconds with it), and
    work/captions.json holds every word with its output time after the fixes. Writes files only; the
    render is unchanged."""
    segs, acc = [], 0.0
    for s, e in ed.iv:
        segs.append({"src_s": round(s, 3), "src_e": round(e, 3), "out_s": round(acc, 3), "out_e": round(acc + e - s, 3)})
        acc += e - s
    json.dump({"duration": round(ed.DUR, 3), "cuts": ed.cuts, "card": round(card, 3),
               "intro_end": round(getattr(ed, "intro_T", 0.0), 3), "camera_noise": getattr(ed, "reg_log", []),
               "segments": segs}, open("work/plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump([{"w": w, "s": round(s, 3), "e": round(e, 3)} for w, s, e in ed.TW],
              open("work/captions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    compare(ed)


def as_made(cfg):
    """[[start, end], ...] of the source in the finished video, as the last mix wrote them down. A correction since may move the cuts a
    new Edit would make, but not those of the video that is looked at."""
    try:
        return [[x["src_s"], x["src_e"]] for x in json.load(open("work/plan.json", encoding="utf-8"))["segments"]]
    except (OSError, ValueError, KeyError): return Edit(cfg).iv


def sync_offsets(cfg):
    """E15 lip sync check of the finished video: per kept interval of at least 2 s, the offset in ms of the output audio
    against the source audio (5 ms envelope, the source padded to its own timestamps). Negative = voice late.
    Video frames are exact by construction (cuts on the frame grid)."""
    iv, at = as_made(cfg), 0.0; out = cfg.get("out", "out.mp4")

    def env(src, af):
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af", af, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                         capture_output=True).stdout, np.float32)
        n = len(a) // 80; return np.log10(np.sqrt((a[:n * 80].reshape(n, 80) ** 2).mean(1)) + 1e-6)
    O = env(out, "highpass=f=200"); S = env(cfg["src"], "aresample=async=1:first_pts=0,highpass=f=200"); res = []
    for s, e in iv:
        o0 = at + 0.1; at += e - s                       # where this part begins in the finished video
        if e - s < 2: continue
        n = int((e - s - 0.2) * 200); o = O[int(o0 * 200):int(o0 * 200) + n]; b = int((s + 0.1) * 200)
        if len(o) < n or b - 30 < 0 or b + 30 + n > len(S): continue
        res.append(max(range(-30, 31), key=lambda L: np.corrcoef(o, S[b + L:b + L + n])[0, 1]) * 5)
    return res


def captions_off(cfg):
    """E44: the finished video as the viewer hears it. For every word on screen how many ms it comes after her voice, minus: before
    it. {} without the second model, or when it recognises hardly anything. Nothing measured this before, and the first two videos
    Hermes made alone went out with captions half a second away from her voice."""
    try:
        said = json.load(open("work/captions.json", encoding="utf-8")); L = heard(cfg.get("out", "out.mp4"))
        if L is None or len(said) < 10: return {}
        import word_times
        got = word_times.place(L, [w["w"] for w in said], word_times.letters(), [w["s"] for w in said])
        off = [(round((w["s"] - g[0] + word_times.LATE) * 1000), w["w"]) for w, g in zip(said, got) if g and g[2] > word_times.SURE]
        if len(off) < max(10, len(said) / 2): return {}
        far = sorted((x for x in off if abs(x[0]) > 250), key=lambda x: -abs(x[0])); silent, run = [], []
        for w, g in [*zip(said, got), (None, None)]:         # three words in a row that nobody hears: sped up, muted, or never said (E47)
            if w and (g is None or g[2] < word_times.UNHEARD): run.append(w["w"]); continue
            if len(run) >= 3 and len("".join(run)) >= 12: silent.append(" ".join(run))
            run = []
        return {"median_ms": float(np.median([x for x, _ in off])), "words": len(off), "far": len(far), "worst": [f"{w} {x}" for x, w in far[:5]],
                "shown": len(said), "silent": silent}
    except Exception as exc:  # noqa: BLE001 - a measurement must never cost her the video
        print(f"titlovi i glas nisu izmjereni: {exc}"); return {}


def sync(cfg):
    """Prints the per interval offsets and the median; within 15 ms is OK, otherwise the voice_advance to set
    before re-running render with mix_only. Also writes work/sync.json, which the gate reads (E15, E44)."""
    res = sync_offsets(cfg); med = float(np.median(res)) if res else 0.0
    os.makedirs("work", exist_ok=True); caps = captions_off(cfg)
    json.dump({"offsets_ms": res, "median_ms": med, "intervals": len(res), "captions": caps,
               "voice_advance": round(advance_of(cfg) - med / 1000, 3)}, open("work/sync.json", "w", encoding="utf-8"))
    if caps: print(f"captions vs voice (ms, negative = caption early): median {caps['median_ms']:.0f}, {caps['far']} of {caps['words']} words more than 250 off {caps['worst']}; "
                   f"{caps['shown'] - caps['words']} of {caps['shown']} not recognised" + "".join(f"\n  NOBODY SAYS \"{t}\"" for t in caps["silent"]))
    print(f"voice vs lips per interval (ms, negative = voice late): {res}\nmedian {med:.0f} ms" + ("  OK" if abs(med) <= 15 else
          f"  -> set voice_advance {advance_of(cfg) - med / 1000:.3f} and re-run render with mix_only"))


def sheets_of(src, outdir="work"):
    """E12: the start and end contact sheets of any video, so the gate judges the video it is about to send and
    not the raw source (after a segments cut the raw tail is her hand reaching for the phone, which never made it
    into the delivery).

    The end sheet covers the last 15 s, not the last 5: Jure saw a jetrica ending where she gets up and walks to
    the lens, and her closing line comes after it. A five second window sailed past that walk."""
    os.makedirs(outdir, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout or 0)
    label = f"{outdir}/label.ttf"  # forward slash: a Windows backslash breaks ffmpeg's filter parser
    if not os.path.exists(label):
        import shutil
        shutil.copy(os.path.join(FONTS, "Inter-Bold.ttf"), label)
    for name, ss, t, fps, tile in [("start", 0, 4, 5, "10x2"), ("end", max(0, dur - 15), 15, 2, "10x3")]:
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(t), "-i", src, "-vf",
             f"fps={fps},scale=120:-1,drawtext=text='%{{pts\\:hms}}':x=3:y=3:fontsize=13:fontcolor=yellow:fontfile={label}:"
             f"box=1:boxcolor=black,tile={tile}",
             "-frames:v", "1", f"{outdir}/sheet_{name}.png"])
    print(f"{src}: {dur:.2f}s, contact sheets {outdir}/sheet_start.png {outdir}/sheet_end.png")


def plan(cfg):
    ed = Edit(cfg); card = ed.subs(); clear_card(cfg, ed)
    for l in getattr(ed, "reg_log", []): print("camera noise:", l)
    for r, idx in sorted(ed.groups.items()):
        print(f"{ed.REG[r][0]:6.2f}-{ed.REG[r][1]:6.2f}", " ".join(ed.words[k][0] for k in idx))
    toggles = sum(1 for a, b in zip(ed.zs, ed.zs[1:]) if a != b)
    print(f"\n{ed.cuts} cuts, {ed.DUR:.2f}s, card from {card:.2f}s, zoom toggles {toggles}")
    write_timeline(ed, card)
    graphics_of(cfg, ed, draw=False)
    # preview: a source frame near the card time with all overlays
    t_src = next((s + (card - ed.remap(s)) for s, e in ed.iv if ed.remap(s) <= card <= ed.remap(e)), cfg["start"])
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_src + 0.5:.2f}", "-i", cfg["src"], "-frames:v", "1", "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setpts=PTS-STARTPTS+{card + 0.5:.2f}/TB,{assfilter()},scale=360:-1", "work/preview.png"])
    if cfg.get("card_style", "book") == "book":    # E13: booking card on the preview
        from PIL import Image
        book_card_png(cfg, "work/book_card.png"); im = Image.open("work/preview.png").convert("RGBA")
        im.alpha_composite(Image.open("work/book_card.png").resize(im.size)); im.save("work/preview.png")
    print("preview: work/preview.png")
    if cfg.get("name_tag", NAME_TAG):              # E13: name tag on a frame just after the intro (approximate source time)
        name_tag_png(cfg, "work/name_tag.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cfg['start'] + getattr(ed, 'intro_T', 0.0) + 1:.2f}", "-i", cfg["src"], "-i", "work/name_tag.png",
             "-frames:v", "1", "-filter_complex", f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[b];[b][1:v]overlay=0:0,scale=540:-1",
             "work/name_tag_preview.png"])
        print("name tag: work/name_tag_preview.png (must sit below the captions and clear of her face)")
    if cfg.get("intro"):   # first frame = what platforms show as the cover
        clear_chin(cfg); intro_png(cfg, "work/intro.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cfg['start']:.2f}", "-i", cfg["src"], "-i", "work/intro.png", "-frames:v", "1", "-filter_complex",
             f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[b];[b][1:v]overlay=0:0,scale=540:-1", "work/first_frame.png"])
        print(f"intro until {ed.intro_T:.2f}s; first frame (= cover): work/first_frame.png")


def _piece(p):
    """One assemble piece. Accepted shapes:

    [s, e]                                        the talk at 1x
    {"talk": [s, e], "insert": {"src", "from", "to", "hflip"}}   E18: picture from another clip, sound from the talk
    {"talk": [s, e], "speed": 2.5}                E10: the piece plays 2.5x, its sound time-stretched quieter
    {"talk": [s, e], "whole": true}               E9: no pause is taken out of it (she pours, stirs, shows); sped is always whole
    "mute": true on any of them                   E38: its sound is silence (somebody coughs over a shot of the plate); the music stays

    Camera clips are mirrored (E14), so an insert is mirrored by default; pass hflip: false for footage that is not.
    """
    if isinstance(p, (list, tuple)):
        return {"talk": [float(p[0]), float(p[1])], "insert": None, "speed": 1.0, "whole": False, "mute": False}
    talk = p.get("talk") or [p.get("s"), p.get("e")]
    if not talk or talk[0] is None:
        raise SystemExit(f"piece bez vremena: {p}")
    return {"talk": [float(talk[0]), float(talk[1])], "insert": p.get("insert"),
            "speed": float(p.get("speed") or 1.0), "whole": bool(p.get("whole")) or float(p.get("speed") or 1.0) != 1.0,
            "mute": bool(p.get("mute"))}


def _atempo(f: float) -> str:
    """atempo takes 0.5 to 2.0 per instance in older builds; chain it for the faster pieces."""
    parts, left = [], f
    while left > 2.0:
        parts.append("atempo=2.0")
        left /= 2.0
    parts.append(f"atempo={left:.6f}")
    return ",".join(parts)


def spare_speech(pieces, said, before=0.3, after=0.5):
    """E49: only work without words is sped up. Where she speaks inside a sped piece, that part runs at her own pace, whole: "Dodajemo
    naše suho voće" was played five times too fast together with the orange she squeezed before it."""
    out = []
    for p in pieces:
        s, e = p["talk"]; talk = []
        for w in said if p["speed"] != 1.0 and not p["mute"] else []:
            if not s < (w["s"] + w["e"]) / 2 < e or not re.search("[aeiou]", w["w"].lower()): continue      # "khm" is a cough, not a word
            a, b = max(s, w["s"] - before), min(e, w["e"] + after)
            if talk and a - talk[-1][1] < 1.0 * p["speed"]: talk[-1][1] = max(b, talk[-1][1])    # what is left between would flash by
            else: talk.append([a, b])
        if not talk: out.append(p); continue
        at = s
        for a, b in talk:
            if a - at < 0.5 * p["speed"]: a = at                                                  # the same at its two ends
            if e - b < 0.5 * p["speed"]: b = e
            if a > at: out.append({**p, "talk": [at, a]})
            out.append({**p, "talk": [a, b], "speed": 1.0, "whole": True}); at = b
            print(f"ubrzano {s:.1f}-{e:.1f}: od {a:.1f} do {b:.1f} ona govori, taj dio ostaje normalne brzine")
        if e > at: out.append({**p, "talk": [at, e]})
    return out


def assemble(base, out, segs):
    """Several clips / reordered parts: base has src.mp4 + work/ from analyze (clips joined first). Builds out/src.mov
    from source pieces in play order and shifts the transcript and regions (no re-transcription).

    A piece may carry an insert (E18) or a speed (E10). A sped piece is shorter: its words and regions are divided
    by the factor and the captions follow, which is what the approved jetrica video does with nine pieces at 2x to
    5x. Its sound is time stretched and dropped to 0.4, because the noise of work done fast is not worth hearing.

    E9: when out lies inside base (the pipeline: `assemble . asm`), the shifted transcript goes straight into base/work,
    always made from the untouched one (work/tr_src.json), so running it twice is safe and nothing is copied by hand."""
    base, out = os.path.normpath(base), os.path.normpath(out)
    os.makedirs(f"{out}/work", exist_ok=True)
    inside = os.path.abspath(out).startswith(os.path.abspath(base) + os.sep)
    first = f"{base}/work/tr_src.json"                      # the transcript of src.mp4; work/tr.json may be an earlier cut of it
    pieces = spare_speech([_piece(p) for p in segs], spoken_words(first if inside and os.path.exists(first) else f"{base}/work/tr.json"))
    outs, parts = [], []
    # One ffmpeg per piece, then joined without encoding again. All pieces in one filter graph open the source once per
    # piece, and a recipe with 51 of them was killed for memory on an 8 GB machine (24 Dec 2026).
    for k, piece in enumerate(pieces):
        s, e = piece["talk"]
        dur, speed, insert = e - s, piece["speed"], piece["insert"]
        n = round((dur / speed) * FPS)          # whole frames, so the joined pieces never drift
        outs.append(n / FPS)
        fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        ins, a = ["-ss", f"{s}", "-t", f"{dur + 0.2 * speed}", "-i", f"{base}/src.mp4"], 0
        pace = f"setpts=(PTS-STARTPTS)/{speed:.6f}," if speed != 1.0 else "setpts=PTS-STARTPTS,"
        flip = ""
        if insert:
            if abs((insert["to"] - insert["from"]) - dur) > 0.06:
                raise SystemExit(f"umetak {insert['from']}..{insert['to']} traje {insert['to'] - insert['from']:.2f}s, "
                                 f"a govor pod njim {dur:.2f}s; moraju biti jednaki")
            flip = "hflip," if insert.get("hflip", True) else ""
            ins, a = ["-ss", f"{insert['from']}", "-t", f"{dur + 0.2}", "-i", insert["src"]] + ins, 1
        slow = f"{_atempo(speed)},volume=0.4," if speed != 1.0 else ""
        if piece["mute"]: slow += "volume=0,"
        part = f"{out}/work/piece_{k:03d}.mov"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y"] + ins + ["-filter_complex",
             f"[0:v]{fit},{flip}{pace}fps={FPS},tpad=stop_mode=clone:stop=4,format=yuv420p,trim=end_frame={n},setpts=PTS-STARTPTS[v];"
             f"[{a}:a]aresample=48000:async=1,aformat=sample_fmts=fltp:channel_layouts=stereo,{slow}apad,atrim=end_sample={n * 48000 // FPS},asetpts=PTS-STARTPTS[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-bf", "0", "-r", str(FPS),
             "-video_track_timescale", "15360", "-c:a", "pcm_s16le", part])
        parts.append(part)
    with open(f"{out}/work/pieces.txt", "w", encoding="utf-8") as f:
        f.write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/work/pieces.txt", "-c", "copy", f"{out}/src.mov"])
    for p in parts: os.remove(p)
    if inside:
        import shutil
        for n in ("tr", "regions"):
            if not os.path.exists(f"{base}/work/{n}_src.json"): shutil.copyfile(f"{base}/work/{n}.json", f"{base}/work/{n}_src.json")
    old = "_src" if inside else ""
    tr = json.load(open(f"{base}/work/tr{old}.json", encoding="utf-8")); rg = json.load(open(f"{base}/work/regions{old}.json", encoding="utf-8"))
    said = [w for seg in tr for w in seg["words"]]
    words, regs, off, made, whole = [], [], 0.0, [], []
    spans = [p["talk"] for p in pieces]
    for k, piece in enumerate(pieces):
        s, e = piece["talk"]
        speed = piece["speed"]
        conv = (lambda t: (t - s) / speed + off)
        for w in [] if piece["mute"] else said:
            mid = (w["s"] + w["e"]) / 2
            here = s <= mid <= e
            if not here and not any(a <= mid <= b for a, b in spans):
                # a word on the edge whose middle fell just outside: it is heard here, so it is written here
                here = min(e, w["e"]) - max(s, w["s"]) >= 0.1
            if here:
                a, b = max(0.0, conv(w["s"])), conv(w["e"])
                if speed != 1.0: a, b = max(off, a), min(off + outs[k], b)
                words.append({**w, "s": a, "e": max(a + 0.02, b)})
        for a, b in [] if piece["mute"] else rg["regions"]:
            a2, b2 = max(a, s), min(b, e)
            if b2 - a2 > 0.1:
                regs.append([conv(a2), conv(b2)])
        made.append({"s": s, "e": e, "speed": speed, "at": round(off, 4), "dur": round(outs[k], 4), **({"mute": True} if piece["mute"] else {})})
        if piece["whole"]: whole.append([round(off, 4), round(off + outs[k], 4)])
        off += outs[k]
    for home in [out] + ([base] if inside else []):
        json.dump([{"text": "", "words": words}], open(f"{home}/work/tr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump({**rg, "regions": regs, "duration": off}, open(f"{home}/work/regions.json", "w", encoding="utf-8"))
        src = os.path.join(os.path.relpath(out, base), "src.mov") if home == base and inside else "src.mov"
        json.dump({"src": src.replace(os.sep, "/"), "pieces": made, "whole": whole}, open(f"{home}/work/assemble.json", "w", encoding="utf-8"))
    if inside and (L := heard(f"{base}/src.mp4")) is not None: heard(f"{out}/src.mov", known=heard_in_pieces(L, made))
    sped = sum(1 for p in pieces if p["speed"] != 1.0)
    umetaka = sum(1 for p in pieces if p["insert"])
    print(f"{out}: {off:.2f}s, {len(words)} words, {umetaka} umetaka, {sped} ubrzanih; "
          f"use {out}/src.mov, start 0, end {off:.2f}")


def join(out, clips, hflip=()):
    """Phone clips in play order -> one 1080x1920 30 fps source. Each clip's video is trimmed to whole frames and its audio put on
    the clip's own clock, then trimmed or padded to exactly that length, so audio never drifts ahead of the lips. A clip
    without sound gets silence.
    E14, E32: hflip holds the places (from 1) of the clips to mirror back: her phone records mirrored with the front camera
    and right with the back one, so one video can have both. True means every clip."""
    ins, fc, t, at = [], [], 0.0, []
    for i, f in enumerate(clips):
        n = int(re.findall(r"frame=\s*(\d+)", subprocess.run(["ffmpeg", "-i", f, "-vf", f"fps={FPS}", "-an", "-f", "null", "-"],
                                                              capture_output=True, text=True).stderr)[-1])
        st = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time", "-of", "csv=p=0", f],
                            capture_output=True, text=True).stdout.strip().split(",")[0]
        d = n / FPS; ins += ["-i", f]
        sound = f"[{i}:a]" if re.fullmatch(r"-?[\d.]+", st) else "anullsrc=r=48000:cl=stereo,"        # no sound track, or one without a start
        # E41: where the phone lost some sound the rest is stretched (at most 400 samples a second, nobody hears it) until every
        # sample is at its own time again; the start of the sound is part of that. After this, samples and seconds are one thing.
        fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,{'hflip,' if hflip is True or i + 1 in (hflip or ()) else ''}fps={FPS},"
                  f"trim=end_frame={n},setpts=PTS-STARTPTS[v{i}];{sound}aresample=48000:async=400:first_pts=0,aformat=channel_layouts=stereo,"
                  f"asetpts=N/SR/TB,atrim=end={d:.6f},apad=whole_dur={d:.6f},asetpts=N/SR/TB[a{i}]")
        print(f"{t:8.2f}  {os.path.basename(f)}  ({d:.2f}s)"); at.append({"n": i + 1, "name": os.path.basename(f), "s": round(t, 3), "e": round(t + d, 3)}); t += d
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=1[v][a]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16",
         "-preset", "veryfast", *AAC, "-b:a", "256k", out])
    home = os.path.join(os.path.dirname(os.path.abspath(out)), "work"); os.makedirs(home, exist_ok=True)       # `closing` asks where each clip ends
    json.dump(at, open(os.path.join(home, "clips.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{out}: {t:.2f}s (clip start times above)")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "analyze": analyze(arg)
    elif cmd == "sheets": sheets_of(arg, sys.argv[3] if len(sys.argv) > 3 else "work")  # E12
    elif cmd == "join":   # E14: --hflip turns every clip back, E32: --hflip=1,5 only those
        fl = [x for x in sys.argv[2:] if x.startswith("--hflip")]; a = [x for x in sys.argv[2:] if x not in fl]
        join(a[0], a[1:], [int(n) for n in fl[0].split("=")[1].split(",")] if fl and "=" in fl[0] else bool(fl))
    elif cmd == "assemble":   # the pieces as text, or a json file that has them (decision.json: its "segments")
        what = json.load(open(sys.argv[4], encoding="utf-8")) if sys.argv[4].endswith(".json") else json.loads(sys.argv[4])
        assemble(arg, sys.argv[3], what["segments"] if isinstance(what, dict) else what)
    else:
        cfg = json.load(open(arg, encoding="utf-8"))
        {"plan": plan, "render": render, "thumbs": thumbs, "candidates": candidates, "sync": sync, "cuts": cut_faces,
         "compare": lambda c: compare(Edit(c))}[cmd](cfg)
