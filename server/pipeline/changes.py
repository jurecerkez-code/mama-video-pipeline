"""Mom's changes to a finished video, from "Moji videi" in her app (Block 7.2, decision D23).

Why it is built this way: a free text "change this" makes a model guess what she meant and redo decisions that were
fine. Her screen knows what is on the video at the second she paused (pipeline/timeline.py), so every change
arrives with its kind and its place. Changes the code can make exactly are made by code, without Hermes; only the
ones that need judgment go to a Hermes session, with the second and the words.

    kind       what she gives                         who changes it
    title      the new title                          code: title, intro.title, decision.json title
    captions   word indexes of a sentence, new text   code: a `fixes` entry from those words, at that place
    sound      music_loud | music_quiet | noise       code: music_lufs 3 dB down or up, or the strong voice chain
    graphic    n, remove                              code: that graphic leaves config and decision
    image      n, remove                              code: that overlay leaves config
    cut        word indexes of a sentence             code: a `drop` range (E34); Hermes when she also wrote something
    graphic    n, text                                Hermes: new words for a graphic must still be hers
    card, comment, general                            Hermes; a comment is her own words at a second

Only code changes and no Hermes kind: the job goes to state `rerender` (render, gate, mail, a new version; about
4 minutes when the music and text are the only change, since the render layers are kept 7 days, D20). Any Hermes
kind: the code changes are made first and the job goes to `revise` (D16). Limits from D19: at most
MAX_ROUNDS_PER_DAY rounds per video a day, only on the latest version, only when the job is finished.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

from . import corrections, db, review, versions

KINDS = ("title", "captions", "sound", "graphic", "image", "cut", "card", "comment", "general")
SOUND = ("music_loud", "music_quiet", "noise")
MUSIC_LUFS = -24.5          # the editor's default (editor MUSIC_LUFS; a test keeps them equal)
MUSIC_STEP_DB = 3.0
MAX_ROUNDS_PER_DAY = 3
MAX_TITLE = 40          # contracts/edit_decision.schema.json title maxLength; longer fails the gate


class ChangeError(ValueError):
    """A change that cannot be made; the text is shown to her as it is."""


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _dump(p: Path, d: dict) -> None:
    db.put(p, json.dumps(d, ensure_ascii=False, indent=1))


def is_code(item: dict) -> bool:
    k = item.get("kind")
    if k in ("title", "captions", "sound"):
        return True
    if k == "cut":      # exactly this sentence; with a wish written next to it Hermes reads the wish
        return not item.get("text")
    return k in ("graphic", "image") and item.get("choice") == "remove"


def check(item: dict, words: list[dict]) -> dict:
    """Validate one change from the screen and keep only the fields that mean something for its kind."""
    k = item.get("kind")
    if k not in KINDS:
        raise ChangeError(f"nepoznata vrsta izmjene: {k}")
    text = str(item.get("text") or "").strip()[:review.MAX_TEXT]
    out = {"kind": k, "text": text}
    if item.get("t") is not None:
        out["t"] = round(max(0.0, float(item["t"])), 2)
    if k == "title":
        if not text:
            raise ChangeError("upiši novi naslov")
        if len(text) > MAX_TITLE:
            raise ChangeError(f"naslov može imati najviše {MAX_TITLE} slova, a ovaj ima {len(text)}")
    elif k in ("captions", "cut"):
        i, j = (int(x) for x in item.get("words") or (-1, -1))
        if not (0 <= i <= j < len(words)):
            raise ChangeError("ne znam koje riječi misliš. Zaustavi video dok govoriš tu rečenicu")
        out["words"] = [i, j]
        out["said"] = " ".join(words[x]["w"] for x in range(i, j + 1))
        if k == "captions" and not text:
            raise ChangeError("upiši kako titl treba pisati")
        out.setdefault("t", round(words[i]["s"], 2))
    elif k == "sound":
        if item.get("choice") not in SOUND:
            raise ChangeError("odaberi što ne valja sa zvukom")
        out["choice"] = item["choice"]
    elif k in ("graphic", "image"):
        out["n"] = int(item.get("n") or 0)
        out["choice"] = "remove" if item.get("choice") == "remove" else "text"
        if out["choice"] == "text" and not text:
            raise ChangeError("napiši što treba pisati na grafici")
    elif k in ("card", "comment", "general") and not text:
        raise ChangeError("napiši što želiš promijeniti")
    if k == "comment":
        out.setdefault("t", 0.0)
    return out


def describe(c: dict) -> str:
    """One line in her words for the confirmation, the version note and Hermes' task."""
    k = c["kind"]
    if k == "title":
        return f'naslov: "{c["text"]}"'
    if k == "captions":
        return f'titl "{c["said"]}" → "{c["text"]}"'
    if k == "cut":
        return f'izreži: "{c["said"]}"' + (f" ({c['text']})" if c.get("text") else "")
    if k == "sound":
        what = {"music_loud": "glazba tiše", "music_quiet": "glazba glasnije", "noise": "jače očisti šum"}[c["choice"]]
        return f"zvuk: {what}" + (f" ({c['text']})" if c.get("text") else "")
    if k == "graphic":
        return f"grafika {c.get('n')}: " + ("makni je" if c["choice"] == "remove" else f'"{c["text"]}"')
    if k == "image":
        return f"slika {c.get('n')}: makni je"
    if k == "card":
        return f"kraj videa: {c['text']}"
    return c["text"]


def confirm(dec: dict, text: str) -> None:
    """Words mom typed herself are right: the gate must not ask Hermes about them."""
    have = dec.setdefault("checked_words", [])
    have += [w for w in (x.strip("\"„“.,:;?!") for x in text.split()) if w and w not in have]


def sentence_range(job: Path, v: int, i: int, j: int) -> list[float]:
    """Seconds of the source from word i to word j of version v, with half of the air around them (at most 0.15 s): the
    editor gives the new pause the length its punctuation asks for."""
    words = _load(versions.root(job) / f"v{v}" / "captions.json")
    a, b = words[i], words[j]
    before = a["s"] - words[i - 1]["e"] if i else 0.3
    after = words[j + 1]["s"] - b["e"] if j + 1 < len(words) else 0.3
    s, e = versions.to_source(job, v, a["s"] + 0.01)["src"], versions.to_source(job, v, b["e"] - 0.01)["src"]
    if s is None or e is None or e <= s:
        raise ChangeError("ne mogu naći tu rečenicu u snimci. Napiši pod Općenito o videu što da izrežem")
    return [round(s - 0.01 - min(0.15, max(0.0, before / 2)), 3), round(e + 0.01 + min(0.15, max(0.0, after / 2)), 3)]


def _apply(job: Path, v: int, cfg: dict, dec: dict, c: dict) -> None:
    k = c["kind"]
    if k == "title":
        title = c["text"].upper()
        confirm(dec, title)
        cfg["title"] = dec["title"] = title
        if isinstance(cfg.get("intro"), dict):
            cfg["intro"]["title"] = title
    elif k == "captions":
        words = _load(versions.root(job) / f"v{v}" / "captions.json")
        i, j = c["words"]
        first = versions.to_source(job, v, words[i]["s"] + 0.01)["src"]
        fix = {"from": [w["w"] for w in words[i:j + 1]], "to": c["text"].split(),
               "why": f"mama, v{v} {review.clock(words[i]['s'])}"}
        if first is not None:
            fix["near"] = round(first, 2)        # this caption, and no other one with the same words
        cfg.setdefault("fixes", []).append(fix)
        confirm(dec, c["text"])
    elif k == "cut":
        cfg.setdefault("drop", []).append(sentence_range(job, v, *c["words"]))
    elif k == "sound":
        if c["choice"] == "noise":
            cfg["voice_clean"] = "strong"
        else:
            step = -MUSIC_STEP_DB if c["choice"] == "music_loud" else MUSIC_STEP_DB
            cfg["music_lufs"] = round(float(cfg.get("music_lufs", MUSIC_LUFS)) + step, 1)
    elif k == "graphic":
        gs = cfg.get("graphics") or []
        if 0 < c["n"] <= len(gs):
            gs.pop(c["n"] - 1)
            if isinstance(dec.get("graphics"), list) and c["n"] <= len(dec["graphics"]):
                dec["graphics"].pop(c["n"] - 1)
    elif k == "image":
        ov = cfg.get("overlays") or []
        if 0 < c["n"] <= len(ov):
            ov.pop(c["n"] - 1)


def learn(job: Path, v: int, todo: list[dict]) -> None:
    """Every change she asks for goes into the notebook (corrections.py), so the same mistake can become a rule. A caption
    word she corrected is used from the next video on."""
    data = job.parents[1]
    for c in todo:
        pairs = corrections.swapped(c["said"], c["text"]) if c["kind"] == "captions" else []
        for heard, right in pairs:
            corrections.add(data, describe(c), "mama", job.name, v, c.get("t"), heard, right)
        if not pairs:
            corrections.add(data, describe(c), "mama", job.name, v, c.get("t"))


def rounds_today(job: Path) -> int:
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).isoformat(timespec="seconds")
    # One round is one "Pošalji promjene": all its items share one created stamp (submit below).
    return len({c.get("created") for c in review.comments(job) if c.get("by") == "mama" and c.get("created", "") >= since})


def submit(job: Path, con, version: int, items: list[dict]) -> dict:
    """Her "Pošalji promjene": store the changes, make the code ones, and hand the job to the worker.
    Returns {"next": version number, "how": "code" or "hermes", "lines": what will change}."""
    state = (db.get_job(con, job.name) or {}).get("state")
    if state not in review.REVISABLE:
        raise ChangeError("ovaj video se upravo radi. Promjene možeš poslati kad bude gotov")
    latest = versions.good(job)         # what she sees; one the gate stopped after it waits for Jure and is no business of hers
    if version != latest:
        raise ChangeError("ovo nije zadnja verzija. Otvori zadnju pa pošalji promjene")
    if rounds_today(job) >= MAX_ROUNDS_PER_DAY:
        raise ChangeError(f"danas su već poslane {MAX_ROUNDS_PER_DAY} runde promjena za ovaj video. Pošalji sutra")
    if not items:
        raise ChangeError("nema promjena za poslati")
    words = []
    try:
        words = _load(versions.root(job) / f"v{latest}" / "captions.json")
    except (OSError, ValueError):
        pass
    todo = [check(i, words) for i in items]
    gone = sum(c["words"][1] - c["words"][0] + 1 for c in todo if c["kind"] == "cut")
    if words and gone > 0.7 * len(words):
        raise ChangeError("to bi izrezalo gotovo cijeli video. Označi manje rečenica")
    if not (job / "src.mp4").exists():
        raise ChangeError("snimka ovog videa više nije na serveru, pa ga ne mogu ponovno složiti. Javi Juri")
    vdir = versions.root(job) / f"v{latest}"
    cfg, dec = _load(vdir / "config.json"), _load(vdir / "decision.json")
    # Asked for on the version she still sees, and the gate stopped what came of it: she waits for all of it, not only for today's
    items_all, target = review.comments(job), versions.latest(job) + 1
    before = [c for c in items_all if c["status"] == "sent" and c["version"] == latest and c.get("into", 0) > latest]
    for c in sorted(before + todo, key=lambda c: -int(c.get("n") or 0)):      # the last graphic first, or the numbers of the others move
        if is_code(c):
            _apply(job, latest, cfg, dec, c)
    hermes = [c for c in before + todo if not is_code(c)]
    layers = all((job / "work" / f).exists() for f in ("voice.wav", "zoomed.mkv"))
    if not hermes and layers and not any(c["kind"] == "cut" or (c["kind"] == "sound" and c["choice"] == "noise") for c in before + todo):
        cfg["mix_only"] = True   # titles, captions, graphics and music live in the final mix (editor `mix`, which sees whether the layers fit)
    else:
        cfg.pop("mix_only", None)
    _dump(job / "config.json", cfg)
    _dump(job / "decision.json", dec)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    for c in before:
        c["into"] = target
    base = max([int(x["id"][1:]) for x in items_all] or [0])
    for i, c in enumerate(todo, 1):
        items_all.append({**c, "id": f"c{base + i}", "version": latest, "t": c.get("t", 0.0), "created": now,
                          "status": "sent", "into": target, "by": "mama", "done_by": "code" if is_code(c) else "hermes",
                          "line": describe(c)})   # her words as she wrote them stay in text; line says the whole change
    review._write(job, items_all)
    how = "hermes" if hermes else "code"
    db.set_state(con, job.name, "revise" if hermes else "rerender", hold_reason=None, attempts=0, next_try_at=None)
    try:
        learn(job, latest, todo)
    except Exception as exc:  # noqa: BLE001 - the notebook is for later videos, her change is for this one (25 Dec 2026)
        print(f"{job.name}: ispravak nije zapisan u bilježnicu: {type(exc).__name__}: {exc}", flush=True)
    return {"next": target, "how": how, "lines": [describe(c) for c in todo]}


def mail_restored(job: Path, con, env: dict | None = None) -> None:
    """The version she took back is mailed like any new one, but it is in her app either way: this is only the notice."""
    from . import config as pconfig, gate
    try:
        gate.mail(job, _load(job / "config.json"), dict(env if env is not None else pconfig.load()), con)
    except (RuntimeError, OSError) as exc:
        print(f"{job.name}: vraćena verzija nije poslana mailom: {exc}", flush=True)


def restore(job: Path, con, n: int) -> int:
    """"Vrati ovu verziju": version n becomes the newest version again. That is also an answer to one the gate has stopped."""
    state = (db.get_job(con, job.name) or {}).get("state")
    if state not in review.REVISABLE:
        raise ChangeError("ovaj video se upravo radi. Pričekaj da bude gotov")
    if not (versions.root(job) / f"v{n}" / "out.mp4").exists() or versions.meta(job, n).get("held"):
        raise ChangeError(f"verzija {n} ne postoji")
    if n == versions.good(job):
        raise ChangeError("to je već zadnja verzija")
    stay(job, state)
    put_back(job, n)
    v = versions.save(job, f"vraćena verzija {n}", by="mama")
    db.set_state(con, job.name, "done", only_if="held", hold_reason=None, attempts=0, next_try_at=None)
    return v


def stay(job: Path, state: str | None) -> None:
    """The last good version stands: what the gate stopped after it is forgotten, and with it what was asked for it."""
    n = versions.good(job)
    versions.forget_stopped(job, state)
    review.drop(job, after=n)


def put_back(job: Path, n: int) -> None:
    """The files of version n are the job's own again."""
    src = versions.root(job) / f"v{n}"
    (job / "out_hd.mp4").unlink(missing_ok=True)   # an old version may have no full quality file (E28)
    for name in ("out.mp4", "out_hd.mp4", "config.json", "decision.json"):
        if (src / name).exists():
            shutil.copy2(src / name, job / name)
    (job / "work").mkdir(exist_ok=True)
    try:
        same_cuts = _load(src / "plan.json").get("segments") == _load(job / "work" / "plan.json").get("segments")
    except (OSError, ValueError):
        same_cuts = False
    if not same_cuts:
        # The kept layers (voice.wav, zoomed.mkv) were cut for another version: a fast mix on them would put this
        # version's captions on the wrong speech. Without them the next change renders in full.
        for name in ("voice.wav", "zoomed.mkv"):
            (job / "work" / name).unlink(missing_ok=True)
    for name in ("plan.json", "captions.json", "graphics.json", "audio.json", "first_frame.png"):
        if (src / name).exists():
            shutil.copy2(src / name, job / "work" / name)
