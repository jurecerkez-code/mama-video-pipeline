#!/usr/bin/env python3
"""E43: when exactly she says each word.

Whisper writes down what she says, but its times are a guess. In the first recipe Hermes edited alone the captions ran half a second
ahead of her voice, in places three (Jure saw it on 25 Dec 2026). So a second, small model listens too: it knows only letters, and hears
one every 20 ms. The words we already have are laid over the letters it heard, in order (forced alignment), and each of them gets the
time at which it is really said.

The model is classla/wav2vec2-xls-r-parlaspeech-hr, Croatian, the one WhisperX takes for Croatian (FACTS A10). It runs in CTranslate2,
which faster-whisper brings along, so nothing new is installed: `fetch` downloads it once from its authors (1.3 GB) and writes the
small fast form (320 MB), without PyTorch. Without the model everything works as before, with Whisper's times.

python3 word_times.py fetch     download it, when it is not there yet
python3 word_times.py check     load it and listen to a second of silence; prints "ok"
"""
import json, os, re, shutil, struct, sys
import numpy as np

REPO, REVISION = "classla/wav2vec2-xls-r-parlaspeech-hr", "a6075e0c9e0c49a533dc61876b1eafc6bc78de92"
STEP = 0.02          # one frame of the model
LATE = 0.05          # it is sure of a letter about 50 ms after the sound begins (measured on words after a pause, 25 Dec 2026)
TAIL = 0.08          # and lets go of the last one before the sound has died away
SURE = -2.5          # mean log probability of a word's letters; words that were said lie above -1,
UNHEARD = -4.0       # and words nobody said, or misheard, under this (the fruit cake: "Hvala što pratite kanal" -12, "izbjegao" -5.5)
REACH = 15.0         # how far from Whisper's time a word is looked for, in seconds
HOLD = 0.1           # what a frame of silence inside a word costs: a long vowel is cheap, four seconds are not
FREE, PULL = 2.0, 0.5   # the first two are free (over a mixer it was 3.4 s off), every further one has to be paid for by a better match


def folder():
    return os.environ.get("MAMA_ALIGN_MODEL") or os.path.join(os.path.expanduser("~"), ".cache", "mama-align")


def ready():
    return all(os.path.isfile(os.path.join(folder(), f)) for f in ("model.bin", "letters.json"))


# ---------------------------------------------------------------- the model, once
def _tensors(path):
    """The weights of a safetensors file: eight bytes for the length of the list, the list, then the numbers."""
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]; names = json.loads(f.read(n))
        out = {}
        for k, v in names.items():
            if k == "__metadata__": continue
            if v["dtype"] != "F32": raise ValueError(f"{k} is {v['dtype']}, expected F32")
            a, b = v["data_offsets"]; f.seek(8 + n + a)
            out[k] = np.frombuffer(bytearray(f.read(b - a)), np.float32).reshape(v["shape"])
    return out


def convert(source, dest):
    """source: the folder with model.safetensors, config.json and vocab.json. CTranslate2's own converter needs PyTorch for this
    (a gigabyte); the weights only have to be put under their other names."""
    from ctranslate2.converters import utils
    from ctranslate2.specs import common_spec, wav2vec2_spec
    T = _tensors(os.path.join(source, "model.safetensors")); conf = json.load(open(os.path.join(source, "config.json"), encoding="utf-8"))
    letters = json.load(open(os.path.join(source, "vocab.json"), encoding="utf-8"))
    size = T["lm_head.weight"].shape[0]
    spec = wav2vec2_spec.Wav2Vec2Spec(conf["num_feat_extract_layers"], conf["num_hidden_layers"], conf["num_attention_heads"], size, False)
    e = spec.encoder

    def linear(s, name): s.weight, s.bias = T[name + ".weight"], T[name + ".bias"]
    def norm(s, name): s.gamma, s.beta = T[name + ".weight"], T[name + ".bias"]
    for i, layer in enumerate([e.feat_layer0, *e.feat_layer]):
        at = f"wav2vec2.feature_extractor.conv_layers.{i}."
        linear(layer.conv, at + "conv"); norm(layer.layer_norm, at + "layer_norm")
    norm(e.fp_layer_norm, "wav2vec2.feature_projection.layer_norm"); linear(e.fp_projection, "wav2vec2.feature_projection.projection")
    at = "wav2vec2.encoder.pos_conv_embed.conv."          # kept as length and direction (weight norm): multiplied out here
    g, v = T[at + "weight_g"], T[at + "weight_v"]
    e.pos_conv_embed.conv.weight = (v * (g / np.sqrt((v.astype(np.float64) ** 2).sum((0, 1), keepdims=True)))).astype(np.float32)
    e.pos_conv_embed.conv.bias = T[at + "bias"]
    norm(e.layer_norm, "wav2vec2.encoder.layer_norm")
    for i, layer in enumerate(e.layer):
        at = f"wav2vec2.encoder.layers.{i}."; three = [common_spec.LinearSpec() for _ in range(3)]
        for s, n in zip(three, "qkv"): linear(s, f"{at}attention.{n}_proj")
        utils.fuse_linear(layer.self_attention.linear[0], three); linear(layer.self_attention.linear[-1], at + "attention.out_proj")
        norm(layer.self_attention.layer_norm, at + "layer_norm")
        linear(layer.ffn.linear_0, at + "feed_forward.intermediate_dense"); linear(layer.ffn.linear_1, at + "feed_forward.output_dense")
        norm(layer.ffn.layer_norm, at + "final_layer_norm")
    linear(e.lm_head, "lm_head")
    names = [k for k, _ in sorted(letters.items(), key=lambda x: x[1])]
    spec.register_vocabulary((names + [f"<{i}>" for i in range(size)])[:size])
    spec.validate(); spec.optimize(quantization="int8")
    os.makedirs(dest, exist_ok=True); spec.save(dest)
    with open(os.path.join(dest, "letters.json"), "w", encoding="utf-8") as f:       # last: without it the model is not `ready`
        json.dump(letters, f, ensure_ascii=False)


def works():
    """It is there and it hears. After a power cut a file can stand there with nothing in it."""
    if not ready(): return False
    try: listen(np.zeros(16000, np.float32)); return True
    except Exception as exc: print(f"the model does not load, it is fetched again: {exc}"); return False    # noqa: BLE001


def fetch():
    """Nothing when it is there and works. What a broken off download left goes with the next one: it always has the same name."""
    if works(): return folder()
    from huggingface_hub import hf_hub_download
    dest = folder(); tmp = dest + ".part"; _loaded.clear(); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    try:
        for name in ("config.json", "vocab.json", "model.safetensors"):
            hf_hub_download(REPO, name, revision=REVISION, local_dir=tmp)
        convert(tmp, os.path.join(tmp, "small"))
        shutil.rmtree(dest, ignore_errors=True); os.replace(os.path.join(tmp, "small"), dest)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return dest


# ---------------------------------------------------------------- what it hears
_loaded = {}


def model():
    if "m" not in _loaded:
        import ctranslate2
        _loaded["m"] = ctranslate2.models.Wav2Vec2(folder(), device="cpu", compute_type="int8",
                                                   intra_threads=int(os.environ.get("WHISPER_THREADS") or min(8, os.cpu_count() or 2)))
    return _loaded["m"]


def letters():
    """The list of its letters: enough to lay words over what was heard, and 700 MB lighter than the model."""
    if "v" not in _loaded:
        with open(os.path.join(folder(), "letters.json"), encoding="utf-8") as f: _loaded["v"] = json.load(f)
    return _loaded["v"]


def listen(sound, window=8.0, beside=2.0):
    """sound: 16 kHz, one channel. The log probability of every letter in every frame, in windows that hear 2 s of what lies beside.
    Short ones: in 20 s with a mixer in them it did not hear the quiet sentence before the mixer, in 8 s it does."""
    import ctranslate2
    m = model(); n = int(np.ceil(len(sound) / 320)); out = None; w, c = int(window / STEP), int(beside / STEP)
    for a in range(0, n, w):
        b = min(n, a + w); x0, x1 = max(0, a - c), min(n, b + c)
        x = np.array(sound[x0 * 320:x1 * 320], np.float32)
        if len(x) < 400: x = np.pad(x, (0, 400 - len(x)))
        x = (x - x.mean()) / np.sqrt(x.var() + 1e-7)
        y = np.array(m.encode(ctranslate2.StorageView.from_array(np.ascontiguousarray(x[None, None])), to_cpu=True))[0]
        y = y - y.max(-1, keepdims=True); y = y - np.log(np.exp(y).sum(-1, keepdims=True))
        if out is None: out = np.full((n, y.shape[-1]), -12.0, np.float32); out[:, letters()["[PAD]"]] = 0.0
        part = y[a - x0:b - x0]; out[a:a + len(part)] = part
    return out


def written(logp, a, b, known=None):
    """What the model itself writes down between two seconds: letters only, no capitals and no commas, and it guesses too."""
    known = known or letters(); names = {v: k for k, v in known.items()}; blank = known["[PAD]"]; out, before = "", blank
    for k in logp[max(0, int(a / STEP)):int(b / STEP) + 1].argmax(-1).tolist():
        if k != before and k != blank: out += names.get(k, "") if len(names.get(k, "")) == 1 else ""
        before = k
    return " ".join(out.split())


# ---------------------------------------------------------------- words to letters
ONES = "nula jedan dva tri četiri pet šest sedam osam devet deset jedanaest dvanaest trinaest četrnaest petnaest šesnaest sedamnaest osamnaest devetnaest".split()
TENS = "- - dvadeset trideset četrdeset pedeset šezdeset sedamdeset osamdeset devedeset".split()
HUNDREDS = "- sto dvjesto tristo četiristo petsto šesto sedamsto osamsto devetsto".split()
UNITS = {"+": "plus", "g": "grama", "kg": "kilograma", "mg": "miligrama", "dag": "dekagrama", "dkg": "dekagrama", "ml": "mililitara",
         "dl": "decilitara", "l": "litra", "cm": "centimetara", "mm": "milimetara", "kcal": "kilokalorija", "cal": "kalorija", "°c": "stupnjeva",
         "°": "stupnjeva", "%": "posto", "min": "minuta", "h": "sati"}


def number(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    if n < 1000: return HUNDREDS[n // 100] + (" " + number(n % 100) if n % 100 else "")
    if n >= 1000000: return " ".join(ONES[int(c)] for c in str(n))
    k = n // 1000; few = k % 10 in (2, 3, 4) and k % 100 not in (12, 13, 14)
    head = "tisuću" if k == 1 else (number(k)[:-1] + "ije" if few and k % 10 == 2 else number(k)) + (" tisuće" if few else " tisuća")
    return head + (" " + number(n % 1000) if n % 1000 else "")


def letters_of(word, spelled=False):
    """The word the way the model writes it. It mostly writes numbers as digits, sometimes as words: `spelled` gives the second way."""
    w = word.lower().replace("½", " pola ")
    if spelled:
        bare = w.strip(".,:;?!()„“\"'")
        w = UNITS.get(bare, w)
        for sign in ("+", "°c", "°", "%"): w = w.replace(sign, f" {UNITS[sign]} ")
        w = re.sub(r"\d+", lambda m: f" {number(int(m.group()))} ", w)
    return " ".join(re.sub(r"[^a-z0-9čćđšž ]", "", w).split())


# ---------------------------------------------------------------- laying the words over it
def path(logp, tokens, about=None, blank=1, reach=REACH, inner=()):
    """The best way through the sound that says these letters in this order (CTC, Viterbi). For every letter its first and last
    frame and how sure the model is of it, or None. `about`: the second in which each letter is expected; it is looked for within
    `reach` of it, which keeps an hour of sound as quick as a minute, and a place far from it must match better: "malo" is found in
    many noises. `inner`: the letters after which their own word goes on; silence there costs, or half a word stays behind in a noise."""
    T, N = len(logp), len(tokens)
    if not N or T < N: return None
    tok = np.asarray(tokens); S = 2 * N + 1                        # blank, letter, blank, letter, ..., blank
    what = np.full(S, blank); what[1::2] = tok
    jump = np.zeros(S, bool); jump[3::2] = tok[1:] != tok[:-1]     # two different letters may stand side by side without a blank
    dear = np.zeros(S); dear[[2 * q + 2 for q in inner]] = HOLD
    lo, hi, want = np.zeros(T, int), np.full(T, S), None
    if about is not None:
        want = np.full(S, np.nan); want[1::2] = about
        far = lambda i, a, b: np.nan_to_num(PULL * np.maximum(0.0, np.abs(want[a:b] - i * STEP) - FREE))
        g = np.clip(np.maximum.accumulate(np.asarray(about, float)), 0, T * STEP); t = np.arange(T) * STEP
        lo = 2 * np.searchsorted(g, t - reach); hi = np.minimum(S, 2 * np.searchsorted(g, t + reach, "right") + 1)
        lo[0] = 0; hi[-1] = S
    best = np.full(S + 2, -np.inf); best[2] = logp[0, blank]; best[3] = logp[0, tok[0]]      # two empty places before the first
    came = []
    for i in range(1, T):
        a, b = lo[i], hi[i]
        stay, one, two = best[a + 2:b + 2], best[a + 1:b + 1], np.where(jump[a:b], best[a:b], -np.inf)
        k = np.where(one > stay, 1, 0).astype(np.uint8); m = np.maximum(stay, one)
        k[two > m] = 2; m = np.maximum(m, two) + logp[i, what[a:b]] - dear[a:b]
        if want is not None: m = m - far(i, a, b)
        best[:] = -np.inf; best[a + 2:b + 2] = m; came.append((a, k))
    s = S - 1 if best[S + 1] >= best[S] else S - 2
    if not np.isfinite(best[s + 2]): return None
    first, last, score, n = np.full(N, -1), np.full(N, -1), np.zeros(N), np.zeros(N)
    for i in range(T - 1, -1, -1):
        if s % 2:
            q = s // 2; first[q] = i; last[q] = max(last[q], i); score[q] += logp[i, tok[q]] - (far(i, s, s + 1)[0] if want is not None else 0); n[q] += 1
        if i:
            a, k = came[i - 1]; s -= int(k[s - a])
    return first, last, score / np.maximum(n, 1)


def place(logp, words, letters, about=None):
    """words as they are written -> [start, end, how sure, how many of its letters are heard clearly] of each, or None for one without a letter."""
    blank, gap = letters["[PAD]"], letters[" "]

    def once(spelled):
        tokens, owner, when = [], [], []
        for k, w in enumerate(words):
            said = letters_of(w, spelled)
            if not said: continue
            if tokens: tokens.append(gap); owner.append(-1); when.append(None if about is None else about[k])
            for c in said:
                if c in letters: tokens.append(letters[c]); owner.append(k if c != " " else -1); when.append(None if about is None else about[k])
        inner = [q for q in range(len(owner) - 1) if owner[q] >= 0 and owner[q] == owner[q + 1]]
        got = path(logp, tokens, None if about is None else when, blank, inner=inner)
        out = [None] * len(words)
        if got is None: return out
        first, last, score = got; owner = np.array(owner)
        for k in set(owner[owner >= 0].tolist()):
            at = np.flatnonzero(owner == k); a, b = first[at[0]], last[at[-1]] + 1; clear = np.flatnonzero(score[at] > SURE)
            if len(clear):          # letters it did not hear at an edge of the word lie anywhere: they stand 60 ms each beside the first it did
                a, b = max(a, first[at[clear[0]]] - 3 * clear[0]), min(b, last[at[clear[-1]]] + 1 + 3 * (len(at) - 1 - clear[-1]))
            out[k] = [float(a * STEP), float(b * STEP), float(score[at].mean()), len(clear) / len(at)]
        return out
    a = once(False)
    if any(letters_of(w) != letters_of(w, True) for w in words):
        a = [y if x is None or y is not None and y[2] > x[2] else x for x, y in zip(a, once(True))]
    return a


def sentences(words):
    """The places of the words, sentence by sentence; a pause of more than a second also ends one."""
    out, cur = [], []
    for k, (w, _, e) in enumerate(words):
        cur.append(k)
        if w[-1:] in ".?!" or k + 1 == len(words) or words[k + 1][1] - e > 1.0: out.append(cur); cur = []
    return out


def exact(logp, words, letters):
    """words: [[word, start, end], ...] with Whisper's times, in order. The same words where she says them, and for each how sure the
    model is that it was said (None: nothing to go by, as for "%"). A word it did not hear moves with its neighbours. None instead of
    the words when it recognised less than half of them: then the times stay what they were.

    A sentence nobody said takes the sound of its neighbours, which then look unsaid too. So the least likely one is set aside and
    the rest is laid over the sound again, until every sentence that is left was heard. Between two unlikely ones side by side the
    one goes without which the other is heard better. Only what lies near is laid again, or twenty minutes would take four."""
    def lay(part, near=None):
        here = [k for u in part for k in u]
        if not here: return {}, []
        lo, hi = 0, len(logp)
        if near: lo, hi = max(0, int((words[here[0]][1] - near) / STEP)), min(len(logp), int((words[here[-1]][2] + near) / STEP) + 1)
        g = place(logp[lo:hi], [words[k][0] for k in here], letters, [words[k][1] - lo * STEP for k in here])
        g = {k: x and [x[0] + lo * STEP, x[1] + lo * STEP, *x[2:]] for k, x in zip(here, g)}
        return g, [float(np.mean([g[k][2] for k in u if g[k]] or [0.0])) for u in part]

    def without(q):
        """got and mean when sentence q is not there: what lies within half a minute of it is laid again."""
        rest, m, t0, t1 = said[:q] + said[q + 1:], mean[:q] + mean[q + 1:], words[said[q][0]][1], words[said[q][-1]][2]
        i = next((i for i, u in enumerate(rest) if words[u[-1]][2] > t0 - 2 * REACH), len(rest))
        j = next((j for j in range(len(rest), 0, -1) if words[rest[j - 1][0]][1] < t1 + 2 * REACH), 0)
        g = {k: v for k, v in got.items() if k not in said[q]}
        if i >= j: return g, m
        again, new = lay(rest[i:j], REACH)
        return {**g, **again}, m[:i] + new + m[j:]
    said, score, aside = sentences(words), [None] * len(words), 0
    got, mean = lay(said)
    while said:
        for k, g in got.items(): score[k] = round(g[2], 1) if g else None
        worst = int(np.argmin(mean))
        if mean[worst] >= UNHEARD: break
        ways = [(q, *without(q)) for q in (worst - 1, worst, worst + 1) if 0 <= q < len(said) and mean[q] < SURE]
        near = lambda q, m: sum(m[max(0, worst - 1):worst + 2]) if len(ways) > 1 else 0
        q, got, mean = max(ways, key=lambda w: near(w[0], w[2])); said.pop(q); aside += 1
    if aside: got, _ = lay(said)                         # once more over everything: at the edges of a part a word can be cut in half
    for k, g in got.items(): score[k] = round(g[2], 1) if g else None
    got = [got.get(k) for k in range(len(words))]
    # A long word with most of its letters clear is heard too, when a few in the middle are swallowed ("i-jedimo" for "iscijedimo")
    sure = [k for k, g in enumerate(got) if g and (g[2] > SURE or g[2] > UNHEARD and g[3] >= 0.6 and len(letters_of(words[k][0])) >= 6)]
    if len(sure) < max(1, len(words) / 2): return None, score
    shift = {k: got[k][0] - LATE - words[k][1] for k in sure}; home = {k: n for n, u in enumerate(sentences(words)) for k in u}
    # A lone "u" is found in many sounds and costs little to carry far: it counts as heard only when it moved about as far as the
    # longer words beside it. In the fruit cake it once stood on the screen five seconds before "jaja dodajemo".
    long = [k for k in sure if len(letters_of(words[k][0])) > 2]
    beside = lambda k: [shift[q] for q in sorted(long, key=lambda q: (home[q] != home[k], abs(q - k)))[:3]]
    sure = [k for k in sure if len(letters_of(words[k][0])) > 2 or not long or abs(shift[k] - np.median(beside(k))) < 1.0]

    def moved(k):                                        # with the five nearest words that were heard, first those of its own sentence
        near = sorted(sure, key=lambda q: (home[q] != home[k], abs(words[q][1] - words[k][1])))[:5]
        own = [q for q in near if home[q] == home[k]]
        return float(np.median([shift[q] for q in own or near]))
    good, end, out, n = set(sure), len(logp) * STEP, [], len(words)
    for k, (w, s, e) in enumerate(words):
        a, b = (got[k][0] - LATE, got[k][1] + TAIL) if k in good else (s + moved(k), e + moved(k))
        if k not in good: a = max(a, b - 0.25 - 0.12 * len(w))     # Whisper gives the silence before a word to the word
        out.append([w, max(0.0, a), min(end, b)])
    free = np.ones(len(logp), bool)                      # she speaks, and no word that was heard stands there
    for q in good: free[max(0, int((out[q][1] - 0.2) / STEP)):int((out[q][2] + 0.2) / STEP) + 1] = False
    voice = spoken(logp, free, known=letters)
    for u in sentences(words):                           # a sentence it does not recognise ("Jako fino" with a full mouth) begins where that begins
        if good & set(u) or not voice: continue
        a = min((x for x, _ in voice), key=lambda x: abs(x - out[u[0]][1]))
        if abs(a - out[u[0]][1]) < 1.0:
            for q, by in [(q, a - LATE - out[u[0]][1]) for q in u]: out[q][1] = max(0.0, out[q][1] + by); out[q][2] = min(end, out[q][2] + by)
    k = 0
    while k < n:                                         # what was heard stays where it is, the others stand between, in order
        if k in good: k += 1; continue
        j = next((q for q in range(k, n) if q in good), n)
        lo, hi = out[k - 1][1] if k else 0.0, out[j][1] if j < n else end
        room = min(0.05, max(0.0, hi - lo) / (j - k + 1))
        for q in range(k, j): lo = out[q][1] = min(max(out[q][1], lo + room), hi - room * (j - q))
        k = j
    for k, w in enumerate(out):                          # and none over the next one
        w[1] = round(w[1], 3); w[2] = round(max(min(w[2], out[k + 1][1] if k + 1 < n else end), w[1] + 0.02), 3)
    return out, score


def doubled(words, score, again):
    """The places of words that stand there twice and were said once: a second hearing of the same seconds brought them once more.
    `again`: the places of the words that came from a second hearing; without one of them in the pair nothing goes, because she does say
    "dobro dobro". Not the short ones either: "u frižideru u kutiji"."""
    bare = [letters_of(w) for w in words]; out = set()
    for k, x in enumerate(score):
        if x is None or x >= UNHEARD or len(bare[k]) < 4: continue
        if any(q != k and bare[q] == bare[k] and score[q] is not None and score[q] > SURE and (k in again or q in again)
               for q in range(max(0, k - 4), min(len(words), k + 5))): out.add(k)
    return out


# ---------------------------------------------------------------- was it said at all
def fit(logp, text):
    """How well these letters fit this stretch of sound, over every way of laying them (CTC, forward): a log probability. Two texts for
    the same stretch are compared by it: "pomiješamo suhe sastojke" -10, "suhe sastojke pomiješamo" -273, on the same three seconds.
    The space between two words may be missing in what it hears ("pirovobrašno"), that costs nothing."""
    known, blank, gap = letters(), letters()["[PAD]"], letters()[" "]
    tok = [known[c] for c in text if c in known]; S = 2 * len(tok) + 1
    if not len(logp) or S > 2 * len(logp) + 1: return -1e6
    what = np.full(S, blank); what[1::2] = tok
    jump = np.zeros(S, bool); jump[2:] = (what[2:] != blank) & (what[2:] != what[:-2])
    after = np.array([2 * k + 3 for k, t in enumerate(tok[:-1]) if t == gap and k], int)      # the first letters of the words after a space
    other = what[after] != what[after - 4] if len(after) else None
    at = np.full(S, -np.inf); at[0] = logp[0, blank]
    if S > 1: at[1] = logp[0, what[1]]
    for row in logp[1:]:
        new = at.copy(); new[1:] = np.logaddexp(new[1:], at[:-1])
        two = np.full(S, -np.inf); two[2:] = at[:-2]; new = np.where(jump, np.logaddexp(new, two), new)
        if other is not None: new[after] = np.logaddexp(new[after], np.logaddexp(at[after - 3], np.where(other, at[after - 4], -np.inf)))
        at = new + row[what]
    return float(np.logaddexp(at[-1], at[-2])) if S > 1 else float(at[-1])


def fit_words(logp, words):
    """The same for words as they are written: numbers and units as digits or spoken, whichever fits better."""
    ways = {" ".join(x for x in (letters_of(w, spelled) for w in words) if x) for spelled in (False, True)}
    ways |= {t.replace("stupnjeva", "stupnjeva celzijusa") for t in ways if "°c" in " ".join(words).lower()}
    ways |= {" ".join(DIGITS.get(w, w) for w in t.split()) for t in ways}
    return max(fit(logp, t) for t in ways)


DIGITS = {number(n): str(n) for n in [*range(2, 21), *range(30, 100, 10), 100, 200]}      # it writes "9" where she says "devet"
DOUBT = 1.2          # how much worse, for a letter, four written words may fit than what the model wrote down itself before they are heard
#                      again. In two talks of hers (379 words) three places lie over it, two of them were wrong; in the fruit cake sixteen


def differs(logp, words, most=4):
    """[(first, last + 1, start, end), ...]: where the written words are not what is heard. words: [[word, start, end], ...] on her voice.
    Looked at in short pieces, or one wrong word drowns in a long sentence. With first == last + 1: she speaks and no word stands there."""
    out, k, end = [], 0, len(logp) * STEP
    cut = lambda a, b: logp[max(0, int(a / STEP)):int(b / STEP) + 1]
    while k < len(words):
        n = k + 1
        while n < len(words) and words[n][1] - words[n - 1][2] < 0.6: n += 1
        size = int(np.ceil((n - k) / np.ceil((n - k) / most)))             # five words are three and two, not four and one
        for i in range(k, n, size):
            j = min(n, i + size)
            # a letter shows LATE after its sound begins: between two words the border is that much later than the word, or the last letter
            # of the one before is taken for a word that is missing here
            a = max(words[i - 1][2] + 0.02 if i else 0.0, words[i][1] - 0.6); b = min(words[j][1] if j < len(words) else end, words[j - 1][2] + 0.5)
            if i and words[i][1] - words[i - 1][2] < 0.15: a = words[i][1] + LATE - STEP
            if j < len(words) and words[j][1] - words[j - 1][2] < 0.15: b = words[j][1] + LATE - 2 * STEP
            heard = written(logp, a, b)
            if (fit(cut(a, b), heard) - fit_words(cut(a, b), [w[0] for w in words[i:j]])) / max(4, len(heard)) > DOUBT: out.append((i, j, a, b))
        k = n
    free = np.ones(len(logp), bool)
    for _, a, b in words: free[max(0, int((a - 0.2) / STEP)):int((b + 0.2) / STEP) + 1] = False
    for a, b in spoken(logp, free): out.append((n := sum(w[1] < a for w in words), n, a, b))
    return sorted(out, key=lambda x: x[2])


def spoken(logp, where=None, pause=0.6, least=3, known=None):
    """[(start, end), ...] of what the model hears as speech, inside `where` (a True or False for every frame): at least three letters
    with no pause of 0.6 s between them. A mixer or a knife gives it one now and then."""
    known = known or letters(); sign = np.isin(logp.argmax(-1), [v for k, v in known.items() if len(k) == 1 and k != " "])
    if where is not None: sign &= where[:len(sign)]
    at = np.flatnonzero(sign); out = []
    for k in at:
        if out and k - out[-1][1] <= pause / STEP and (where is None or where[out[-1][1]:k].all()): out[-1][1] = k
        else: out.append([k, k])
    return [(float(a * STEP), float((b + 1) * STEP)) for a, b in out if len(written(logp, a * STEP, b * STEP, known).replace(" ", "")) >= least]


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "check"
    sys.stdout.reconfigure(errors="replace")          # a Windows window cannot print every folder name
    if what == "fetch": print(fetch())
    else:
        if not ready(): sys.exit(f"nema modela u {folder()}")
        listen(np.zeros(16000, np.float32)); print("ok")
