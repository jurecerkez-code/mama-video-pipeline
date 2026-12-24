"""Is every word on the screen real Croatian? (D26, Jure: a misspelled word must never go out.)

Whisper writes sounds: on 22 Dec 2026 the fruit cake transcript had "izpekao", "razliđih", "znaći", "šljve" and "horovu".
Letters and probabilities did not show it, a dictionary does. Two readers:

- `unknown`: the Croatian dictionary (hunspell with hr_HR, installed by server/deploy/install.sh). A word that is not in it,
  not in her script, not in words_hr.txt and not confirmed by Hermes in `checked_words` goes back to Hermes.
  A machine without hunspell (Jure's Windows laptop) skips this reader.
- `misspelt`: a few spellings that are wrong in every Croatian word ("podkožno", "izpekao", "obtužilo"). Works everywhere.
- `misheard`: the model reads the captions once as a text and names words that make no sense there ("lišće" over a bowl of
  seeds). It is an opinion: Hermes must answer it once, it never holds a video by itself.
- `screen`: the model reads the title, the line under it, the boxes and the cards beside what she says: a claim without her
  condition, a card torn out of a sentence in the wrong case. An opinion too.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from . import llm

OWN = Path(__file__).with_name("words_hr.txt")
WORD = re.compile(r"[A-Za-zČĆĐŠŽčćđšž]+")


def own_words() -> tuple[set[str], tuple[str, ...]]:
    """(whole words, beginnings) from words_hr.txt."""
    try:
        lines = OWN.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set(), ()
    items = [w.lower() for ln in lines if not ln.startswith("#") for w in ln.split()]
    return {w for w in items if not w.endswith("*")}, tuple(w[:-1] for w in items if w.endswith("*"))


def _known(accept: set[str]):
    whole, starts = own_words()
    ok = {a.lower() for a in accept} | whole
    return lambda w: w.lower() in ok or w.lower().startswith(starts)


# d, z and b before p, t and k are written t, s and p (potkožno, ispekao, optužilo). "podtekst" and "podkast" are right.
MISSPELT = re.compile(r"^(?:(?:po|na|o|pre)d(?:p|k(?!ast))|(?:i|ra|be|u)z[pkt]|obt)", re.I)


def misspelt(texts: list[str], accept: set[str]) -> list[str]:
    ok = {a.lower() for a in accept}
    return list(dict.fromkeys(w for t in texts for w in WORD.findall(t) if len(w) > 5 and MISSPELT.match(w) and w.lower() not in ok))


def learned(data: Path) -> set[str]:
    """Words Hermes confirmed in a video mom took home: right for good, so nobody is asked about them again."""
    try:
        return set((data / "known_words.txt").read_text(encoding="utf-8").split())
    except OSError:
        return set()


def learn(data: Path, confirmed: list[str]) -> None:
    new = {w.lower() for x in confirmed for w in WORD.findall(str(x)) if len(w) > 1}
    have = learned(data)
    if new - have:
        (data / "known_words.txt").write_text("\n".join(sorted(have | new)) + "\n", encoding="utf-8")


def available() -> bool:
    exe = shutil.which("hunspell")
    if not exe:
        return False
    r = subprocess.run([exe, "-i", "utf-8", "-d", "hr_HR", "-l"], input="kuća\n", capture_output=True, text=True, encoding="utf-8")
    return r.returncode == 0


def unknown(texts: list[str], accept: set[str]) -> list[str]:
    """Words of these texts that the dictionary does not know, in the order they appear, each once."""
    exe = shutil.which("hunspell")
    fine = _known(accept)
    seen: dict[str, str] = {}
    for t in texts:
        for w in WORD.findall(t):
            if len(w) > 1 and not fine(w):
                seen.setdefault(w.lower(), w)
    if not exe or not seen:
        return []
    # lower case first: captions are upper case on screen and a sentence starts with a capital
    r = subprocess.run([exe, "-i", "utf-8", "-d", "hr_HR", "-l"], input="\n".join(seen) + "\n", capture_output=True,
                       text=True, encoding="utf-8")
    if r.returncode != 0:
        return []
    bad = set(r.stdout.split())
    if bad:   # a name is in the dictionary only with its capital letter (Ružica, Zagreb)
        named = subprocess.run([exe, "-i", "utf-8", "-d", "hr_HR", "-l"], input="\n".join(b.capitalize() for b in bad) + "\n",
                               capture_output=True, text=True, encoding="utf-8")
        bad = {b for b in bad if b.capitalize() in set(named.stdout.split())}
    return [seen[w] for w in seen if w in bad]


PROMPT = """You proofread the captions of a Croatian video made by speech recognition. A nutritionist talks about food.
Name only words that were probably heard wrong: a word that is not Croatian, or a real word that makes no sense in its sentence.
Never name style, word order, dialect grammar, punctuation or a word that is unusual but fits. An empty list is a good answer.

Captions:
{text}

JSON: {{"words": [{{"word": "exactly as in the captions", "should_be": "...", "why": "short, Croatian"}}]}}"""


def misheard(text: str, accept: set[str], env: dict) -> list[dict]:
    """The model's doubts, at most 6: only words that really are in the text and that nobody confirmed."""
    here = {w.lower() for w in WORD.findall(text)}
    fine = _known(accept)
    d = llm.ask(PROMPT.format(text=text), env, lambda d: d["words"] + [])
    out = []
    for x in d["words"]:
        w, to = str(x.get("word", "")).strip(".,:;?!\"„“ "), str(x.get("should_be", "")).strip(".,:;?!\"„“ ")
        if w and to and w.lower() != to.lower() and w.lower() in here and not fine(w):
            out.append({"word": w, "should_be": to, "why": str(x.get("why", ""))[:120]})
    return out[:6]


SCREEN = """A Croatian nutritionist made a video. SAID is what she says in it. SHOWN are the texts written on the picture: the
title, the line under it, boxes and cards. Name only texts of SHOWN that are wrong in one of these two ways:
1. Meaning: it gives a number or a claim that she does not say, or it leaves out her condition, so it is no longer true.
   She says "our brain, once we take away the water, is 60 % fat"; "Mozak se sastoji od 60 % masnoća" is then wrong and
   "60 % suhe tvari mozga je mast" is right.
2. Form: a card or a box that stands alone was torn out of her sentence in the wrong case: "lisnatom tijestu" must be
   "lisnato tijesto", "spolne hormone" must be "spolni hormoni". An amount keeps its genitive: "150 g brašna" is right.
Never name taste, style, length, word order or a title that only makes the viewer curious. An empty list is a good answer.

SAID:
{said}

SHOWN:
{shown}

JSON: {{"texts": [{{"text": "exactly one line of SHOWN", "should_be": "Croatian, as short as the old one", "why": "short, Croatian"}}]}}"""


def screen(said: str, shown: list[str], env: dict) -> list[dict]:
    """The model's doubts about the texts on the picture, at most 6, only about texts that really are there."""
    lines = list(dict.fromkeys(" ".join(s.split()) for s in shown if s and re.search(r"[^\W\d_]{3}", s)))
    if not lines:
        return []
    d = llm.ask(SCREEN.format(said=said, shown="\n".join(lines)), env, lambda d: d["texts"] + [])
    here, out = {x.lower(): x for x in lines}, []
    for x in d["texts"]:
        old, new = " ".join(str(x.get("text", "")).split()), " ".join(str(x.get("should_be", "")).split())
        if old.lower() in here and new and new.lower() != old.lower():
            out.append({"text": here[old.lower()], "should_be": new, "why": str(x.get("why", ""))[:160]})
    return out[:6]
