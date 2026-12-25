#!/usr/bin/env python3
"""E22: small graphics under her captions, drawn by HyperFrames from six fixed templates.

Hermes only fills in a template (kind, words, the second she says them); this file decides where it sits, how long it
stays and how it moves, so every video looks like the last one. Each graphic is a transparent clip of a few seconds
that the editor lays over the finished picture (mama_video.mix). A graphic never stops a video: when one breaks a
rule, or Node or HyperFrames is missing, the video goes out without it and work/graphics.json says why.

config.json: "graphics": [ ... at most 3 ... ], every "t" in seconds of the config's src
  {"kind": "list",    "items": [{"t": 17.9, "text": "fermentirano", "icon": "jar"}, ... 2 to 4]}
  {"kind": "compare", "left": {"t": 5.0, "big": "37 g", "text": "čipsa", "icon": "chips"}, "right": {...}, "sign": "="}
  {"kind": "number",  "t": 12.0, "big": "200", "unit": "kcal", "text": "u 37 g čipsa"}
  {"kind": "tip",     "t": 40.0, "text": "Što svježije, to bolje"}
  {"kind": "warn",    "t": 55.0, "text": "Otežano disanje: hitna pomoć"}
  {"kind": "steps",   "items": [{"t": 30.0, "text": "Probiotik za mamu"}, {"t": 34.0, "text": "Isti ritam svaki dan"}, ... 2 to 4]}

    python gfx.py install                everything it needs: npm ci here, the browser, then doctor (Windows and Linux)
    python gfx.py doctor                 can this machine draw graphics?
    python gfx.py demo <folder>          one of each kind, to look at
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "editor" / "fonts"
VERSION = 4                     # change it when a template changes, so old clips are drawn again
W, H, TOP, FPS = 1080, 300, 1335, 30   # the band under the captions (they end at 1320) and above the app's buttons
MAX = 3
KINDS = ("list", "compare", "number", "tip", "warn", "steps")
SIGNS = ("=", "≠", ">", "<", "vs")
HOLD = 1.2                      # seconds a graphic stays complete at the very least
BROKEN = set("ÄÅäåĹĺĽľŒœŚśŤťżŻˇ˝†‡")   # the same signs as the editor's broken_letters: UTF-8 read as cp1250
INK, CREAM, GREEN, ORANGE = "#173a28", "#fbf8f1", "#3e8e41", "#e2681e"

L = f'fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {   # our own line drawings, viewBox 0 0 140 120
    "jar": f'<rect x="38" y="30" width="64" height="80" rx="14" fill="#dfeccb"/><path d="M50 62q10-12 20 0t20 0M48 80q11-12 22 0t22 0M52 97q9-10 18 0t18 0" {L}/><rect x="38" y="30" width="64" height="80" rx="14" {L}/><rect x="44" y="10" width="52" height="18" rx="5" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>',
    "salami": f'<rect x="14" y="44" width="84" height="42" rx="21" fill="#b4473a"/><circle cx="102" cy="65" r="26" fill="#d9705f"/><g fill="#fbe3d6"><circle cx="94" cy="56" r="4.5"/><circle cx="109" cy="60" r="4.5"/><circle cx="98" cy="74" r="4.5"/><circle cx="112" cy="76" r="3.5"/></g><path d="M84 44H35a21 21 0 0 0 0 42H84" {L}/><circle cx="102" cy="65" r="26" {L}/>',
    "fish": f'<path d="M14 62C36 28 78 28 100 58L128 36V88L100 66C78 96 36 96 14 62Z" fill="#a9cbd8"/><path d="M14 62C36 28 78 28 100 58L128 36V88L100 66C78 96 36 96 14 62Z" {L}/><path d="M52 44q10 18 0 36" {L}/><circle cx="35" cy="56" r="4.5" fill="{INK}"/>',
    "wine": f'<path d="M45 44C44 66 56 76 70 76S96 66 95 44Z" fill="#8e2f45"/><path d="M47 12C38 48 48 76 70 76S102 48 93 12Z" {L}/><path d="M70 76V108M50 108H90" {L}/>',
    "bread": f'<path d="M26 100V56C10 44 24 18 48 22H92C116 18 130 44 114 56V100Z" fill="#dda85c"/><path d="M26 100V56C10 44 24 18 48 22H92C116 18 130 44 114 56V100Z" {L}/><path d="M50 46l12 16M72 46l12 16" {L}/>',
    "apple": f'<path d="M70 38C50 22 24 36 28 68C31 94 50 110 70 102C90 110 109 94 112 68C116 36 90 22 70 38Z" fill="#c9483b"/><path d="M70 38C50 22 24 36 28 68C31 94 50 110 70 102C90 110 109 94 112 68C116 36 90 22 70 38Z" {L}/><path d="M70 38Q70 20 84 10" {L}/>',
    "leaf": f'<path d="M24 98C18 44 56 14 118 18C122 76 88 108 36 92Z" fill="#8fc26b"/><path d="M24 98C18 44 56 14 118 18C122 76 88 108 36 92Z" {L}/><path d="M20 108C44 76 66 56 94 40" {L}/>',
    "milk": f'<path d="M50 12H90V30L102 50V108H38V50L50 30Z" fill="#fff"/><rect x="38" y="62" width="64" height="26" fill="#a9cbd8"/><path d="M50 12H90V30L102 50V108H38V50L50 30ZM50 30H90M38 62H102M38 88H102" {L}/>',
    "egg": f'<path d="M70 12C94 12 108 52 108 74C108 96 92 108 70 108S32 96 32 74C32 52 46 12 70 12Z" fill="#fff"/><circle cx="70" cy="74" r="18" fill="#f2b632"/><path d="M70 12C94 12 108 52 108 74C108 96 92 108 70 108S32 96 32 74C32 52 46 12 70 12Z" {L}/><circle cx="70" cy="74" r="18" {L}/>',
    "cheese": f'<path d="M14 62L92 18C112 24 124 40 126 62V100H14Z" fill="#f2c84b"/><g fill="#d79f1e"><circle cx="46" cy="80" r="8"/><circle cx="80" cy="72" r="6"/><circle cx="104" cy="86" r="7"/></g><path d="M14 62L92 18C112 24 124 40 126 62V100H14ZM14 62H126" {L}/>',
    "nut": f'<path d="M34 46C34 20 106 20 106 46V52H34Z" fill="#7a5230"/><path d="M38 52H102C102 84 86 104 70 112C54 104 38 84 38 52Z" fill="#c99a5b"/><path d="M34 52V46C34 20 106 20 106 46V52ZM38 52C38 84 54 104 70 112C86 104 102 84 102 52M70 22V10" {L}/>',
    "water": f'<path d="M42 46H98L92 108H48Z" fill="#a9d3e6"/><path d="M36 14H104L94 108H46ZM41 46Q56 38 70 46T99 46" {L}/>',
    "oil": f'<path d="M58 56H82L92 70V108H48V70Z" fill="#d9b93a"/><path d="M60 10H80V34L92 56V108H48V56L60 34ZM60 24H80" {L}/>',
    "chips": f'<g fill="#f2b632"><path d="M18 70C22 40 78 36 92 60C82 84 32 94 18 70Z"/><path d="M50 92C56 64 108 58 124 82C112 106 62 112 50 92Z"/><path d="M52 40C60 16 108 12 122 34C112 54 64 60 52 40Z"/></g><path d="M18 70C22 40 78 36 92 60C82 84 32 94 18 70ZM50 92C56 64 108 58 124 82C112 106 62 112 50 92ZM52 40C60 16 108 12 122 34C112 54 64 60 52 40Z" {L}/>',
    "potato": f'<path d="M14 68C12 34 48 16 84 20C118 24 132 50 126 76C118 104 76 108 48 102C28 98 15 88 14 68Z" fill="#c99a5b"/><g fill="#7d5626"><circle cx="46" cy="54" r="5"/><circle cx="84" cy="42" r="4.5"/><circle cx="100" cy="74" r="5"/><circle cx="62" cy="82" r="4.5"/></g><path d="M14 68C12 34 48 16 84 20C118 24 132 50 126 76C118 104 76 108 48 102C28 98 15 88 14 68Z" {L}/>',
    "dot": "",        # no drawing: the tile carries its number, 1 to 4. Never a check mark: a list can be symptoms
    "clock": f'<circle cx="70" cy="62" r="46" fill="#fff"/><circle cx="70" cy="62" r="46" {L}/><g fill="{INK}"><circle cx="70" cy="25" r="4"/><circle cx="107" cy="62" r="4"/><circle cx="70" cy="99" r="4"/><circle cx="33" cy="62" r="4"/></g><path d="M70 36V62L90 76" {L}/>',
    "moon": f'<path d="M86 14A48 48 0 1 0 122 82A40 40 0 1 1 86 14Z" fill="#f2c84b"/><path d="M86 14A48 48 0 1 0 122 82A40 40 0 1 1 86 14Z" {L}/><path d="M112 20v14M105 27h14M120 46v10M115 51h10" {L}/>',
    "baby": f'<circle cx="70" cy="62" r="44" fill="#f6d3b8"/><circle cx="70" cy="62" r="44" {L}/><path d="M64 20q8-12 18-2" {L}/><path d="M48 58q7 7 14 0M78 58q7 7 14 0" {L}/><circle cx="70" cy="86" r="9" fill="#a9cbd8"/><circle cx="70" cy="86" r="9" {L}/>',
    "capsule": f'<g transform="rotate(-35 70 60)"><rect x="22" y="40" width="96" height="40" rx="20" fill="#fff"/><path d="M70 40H98a20 20 0 0 1 0 40H70Z" fill="#8fc26b"/><rect x="22" y="40" width="96" height="40" rx="20" {L}/><path d="M70 40V80" {L}/></g>',
    "bottle": f'<path d="M62 44V36Q62 30 66 28L70 12L74 28Q78 30 78 36V44Z" fill="#f2c84b"/><rect x="48" y="44" width="44" height="12" rx="4" fill="#8fc26b"/><path d="M52 56H88V104Q88 110 82 110H58Q52 110 52 104Z" fill="#fff"/><path d="M52 78H88V104Q88 110 82 110H58Q52 110 52 104Z" fill="#a9cbd8"/><path d="M62 44V36Q62 30 66 28L70 12L74 28Q78 30 78 36V44M48 44H92V56H48ZM52 56H88V104Q88 110 82 110H58Q52 110 52 104ZM60 70H70M60 86H70" {L}/>',
    "heart": f'<path d="M70 106C20 72 18 24 48 22C60 21 68 30 70 40C72 30 80 21 92 22C122 24 120 72 70 106Z" fill="#c9483b"/><path d="M70 106C20 72 18 24 48 22C60 21 68 30 70 40C72 30 80 21 92 22C122 24 120 72 70 106Z" {L}/>',
}
CHECK = '<path d="M34 64L60 90L108 34" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'
ALERT = '<path d="M70 26V74" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round"/><circle cx="70" cy="98" r="8" fill="#fff"/>'

CSS = f"""@font-face{{font-family:IB;src:url(fonts/Inter-Black.ttf)}}
@font-face{{font-family:IX;src:url(fonts/Inter-ExtraBold.ttf)}}
*{{margin:0;box-sizing:border-box}}html,body{{background:transparent}}body{{width:{W}px;height:{H}px;overflow:hidden}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;color:{INK}}}
.card{{position:absolute;top:27px;height:236px;background:{CREAM};border-radius:26px;box-shadow:0 10px 22px rgba(0,0,0,.3);text-align:center;font:28px IX}}
svg{{display:block;margin:20px auto 6px;width:182px;height:156px}}
.side svg{{position:absolute;left:18px;top:24px;margin:0;width:170px;height:146px}}.side .r{{position:absolute;right:26px;top:48px;text-align:right}}
.side b{{display:block;font:62px/1 IB}}.side .lab{{position:absolute;left:26px;right:26px;bottom:24px;font:36px/1 IX;text-align:right}}
#sign{{position:absolute;left:490px;top:95px;width:100px;height:100px;border-radius:50%;background:{INK};border:6px solid {CREAM};color:{CREAM};font:54px/82px IB;text-align:center}}
#num b{{font:124px/1 IB;color:{GREEN};font-variant-numeric:tabular-nums}}#num i{{font:52px/1 IX;font-style:normal;margin-left:14px}}#num p{{font:38px/1.1 IX;margin-top:14px}}
.no{{width:96px;height:96px;margin:24px auto 14px;border-radius:50%;background:{INK};color:{CREAM};font:54px/96px IB}}
.say{{display:flex;align-items:center;text-align:left;padding:0 44px 0 34px;gap:32px}}.badge{{flex:none;width:130px;height:130px;border-radius:50%}}.badge svg{{width:112px;height:96px;margin:17px auto}}
.say p{{font:46px/1.15 IX}}
.st{{position:absolute;inset:0;display:flex;align-items:center;gap:30px;padding:0 44px 0 34px;text-align:left}}
.st .badge{{flex:none;width:130px;height:130px;border-radius:50%;background:{GREEN};color:{CREAM};font:74px/130px IB;text-align:center}}
.st small{{display:block;font:26px/1 IX;color:{ORANGE};letter-spacing:3px;margin-bottom:12px}}.st p{{font:42px/1.15 IX}}"""


def esc(s) -> str:
    """Safe in HTML, and a short word (u, i, na) stays on the line of the word it leans on."""
    return html.escape(re.sub(r"\b(\w{1,2}) (?=\w)", "\\1\u00a0", str(s)))


def icon(name) -> str:
    return f'<svg class="in" viewBox="0 0 140 120">{ICONS[name]}</svg>' if name in ICONS else ""


def enter(sel: str, t: float, dx: int = 0) -> str:
    """The one entrance of the kit: the card grows out of its own place and settles without a bounce, its content comes
    a moment later. It is solid from the third frame on, so her shirt never shows through, and nothing is drawn line by
    line: an outline that arrived after its colour looked like a fault (Jure, 16 Dec)."""
    return (f'tl.fromTo("{sel}",{{scale:.55,y:34,x:{dx}}},{{scale:1,y:0,x:0,duration:.5,ease:"power4.out"}},{t:.3f})'
            f'.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:.07,ease:"none"}},{t:.3f})'
            f'.fromTo("{sel} .in",{{scale:.6}},{{scale:1,duration:.5,ease:"back.out(1.4)"}},{t + .07:.3f});')


def draw(g: dict, at: list[float]) -> tuple[str, str]:
    """(html, timeline) of one graphic; `at` is when each part appears, in seconds of the clip."""
    k = g["kind"]
    if k == "list":
        items, gap = g["items"], 20
        w = 232 if len(items) > 2 else 300
        x0 = (W - len(items) * w - (len(items) - 1) * gap) // 2
        drawn = all((it.get("icon") or "dot") != "dot" for it in items)     # drawings for all, or numbers for all

        def tile(i, it):
            longest = max(len(word) for word in it["text"].split())
            size = (28 if len(it["text"]) <= 12 else 23) if drawn else (31 if longest <= 10 else 25)
            top = icon(it["icon"]) if drawn else f'<div class="no in">{i + 1}</div>'
            return (f'<div class="card" id="k{i}" style="left:{x0 + i * (w + gap)}px;width:{w}px;font-size:{size}px;line-height:1.12">'
                    f'{top}{esc(it["text"])}</div>')
        # what is there always stands in the middle: the row makes room for the next one while it arrives
        body = '<div id="row" style="position:absolute;inset:0">' + "".join(tile(i, it) for i, it in enumerate(items)) + "</div>"
        shift = [(len(items) - 1 - i) * (w + gap) / 2 for i in range(len(items))]
        js = f'tl.set("#row",{{x:{shift[0]}}},0);'
        for i in range(1, len(items)):
            room = min([.6] + [b - at[i] for b in at[i + 1:i + 2]])
            js += (f'tl.fromTo("#row",{{x:{shift[i - 1]}}},{{x:{shift[i]},duration:{max(.1, room):.3f},ease:"power3.out",'
                   f'immediateRender:false}},{at[i]:.3f});')
        return body, js + "".join(enter(f"#k{i}", at[i], -(w + gap) // 4 if i else 0) for i in range(len(items)))
    if k == "compare":
        one = lambda i, s: (f'<div class="card side" id="k{i}" style="left:{48 if i == 0 else 576}px;width:456px">{icon(s.get("icon"))}'
                            f'<div class="r"><b>{esc(s["big"])}</b></div><div class="lab">{esc(s["text"])}</div></div>')
        sign = {"vs": "vs"}.get(g["sign"], g["sign"])
        body = f'<div id="first" style="position:absolute;inset:0">{one(0, g["left"])}</div>' + one(1, g["right"]) + f'<div id="sign"{" style=font-size:38px" if sign == "vs" else ""}>{esc(sign)}</div>'
        # the first one waits in the middle and makes room when the second is named
        move = max(at[0] + .3, at[1] - .12)
        return body, enter("#k0", at[0]) + enter("#k1", at[1]) + (
            f'tl.set("#first",{{x:264}},0);tl.fromTo("#first",{{x:264}},{{x:0,duration:.5,ease:"power3.out",immediateRender:false}},{move:.3f});'
            f'tl.fromTo("#sign",{{scale:.3,opacity:0}},{{scale:1,opacity:1,duration:.35,ease:"back.out(2)"}},{at[1] + .45:.3f});')
    if k == "number":
        n = re.sub(r"\s", "", str(g["big"]))
        body = (f'<div class="card" id="num" style="left:190px;width:700px;padding-top:34px"><b id="n">{esc(g["big"])}</b><i>{esc(g.get("unit", ""))}</i>'
                f'<p>{esc(g["text"])}</p></div>')
        js = enter("#num", at[0])
        if n.isdigit() and int(n) >= 10:
            js += (f'const o={{v:0}};tl.to(o,{{v:{int(n)},duration:.9,ease:"power2.out",onUpdate:()=>'
                   f'{{document.querySelector("#n").textContent=o.v>={int(n)}-.5?{json.dumps(str(g["big"]))}:Math.round(o.v)}}}},{at[0] + .1:.3f});')
        return body, js
    if k == "steps":
        # one card, one step at a time: what she just said stays big enough to read, and the counter says how far she is
        items, n = g["items"], len(g["items"])
        body = '<div class="card" id="steps" style="left:90px;width:900px">' + "".join(
            f'<div class="st" id="s{i}"><div class="badge in">{i + 1}</div><div><small>KORAK {i + 1}/{n}</small>'
            f'<p>{esc(it["text"])}</p></div></div>' for i, it in enumerate(items)) + "</div>"
        js = 'tl.set(".st",{opacity:0},0);' + enter("#steps", at[0]) + f'tl.set("#s0",{{opacity:1}},{at[0]:.3f});'
        for i in range(1, n):
            js += (f'tl.to("#s{i - 1}",{{y:-46,opacity:0,duration:.22,ease:"power2.in"}},{at[i]:.3f})'
                   f'.fromTo("#s{i}",{{y:46,opacity:0}},{{y:0,opacity:1,duration:.38,ease:"power3.out"}},{at[i] + .2:.3f})'
                   f'.fromTo("#s{i} .badge",{{scale:.6}},{{scale:1,duration:.45,ease:"back.out(1.6)"}},{at[i] + .2:.3f});')
        return body, js
    color, mark = (GREEN, CHECK) if k == "tip" else (ORANGE, ALERT)
    body = (f'<div class="card say" id="say" style="left:90px;width:900px"><div class="badge" style="background:{color}">'
            f'<svg class="in" viewBox="0 0 140 120">{mark}</svg></div><p>{esc(g["text"])}</p></div>')
    return body, enter("#say", at[0])


def page(g: dict, at: list[float], dur: float) -> str:
    body, js = draw(g, at)
    return (f'<!doctype html><html lang="hr"><head><meta charset="utf-8"><meta name="viewport" content="width={W}, height={H}">'
            f'<script src="gsap.min.js"></script><style>{CSS}</style></head><body><div id="root" data-composition-id="main" data-start="0" '
            f'data-duration="{dur:.3f}" data-width="{W}" data-height="{H}"><div id="all" style="position:absolute;inset:0">{body}</div></div>'
            f'<script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});{js}'
            f'tl.to("#all",{{scale:.88,y:34,transformOrigin:"50% 60%",duration:.26,ease:"power2.in"}},{dur - .27:.3f})'
            f'.to("#all",{{opacity:0,duration:.1,ease:"none"}},{dur - .11:.3f});tl.set({{}},{{}},{dur:.3f});'
            f'window.__timelines["main"]=tl;</script></body></html>')


# ---------------------------------------------------------------- the rules
def parts(g: dict) -> list[dict]:
    return g["items"] if g["kind"] in ("list", "steps") else [g["left"], g["right"]] if g["kind"] == "compare" else [g]


def texts(g: dict) -> list[str]:
    return [str(p.get(k, "")) for p in parts(g) for k in ("big", "unit", "text") if p.get(k)]


LIMIT = {"list": 16, "compare": 18, "number": 34, "tip": 58, "warn": 58, "steps": 40}


def wrong_shape(g) -> str:
    """Why this is not one of the five templates; empty when it is."""
    try:
        if g["kind"] not in KINDS:
            return f"nepoznata vrsta {g['kind']}"
        ps = parts(g)
        if g["kind"] in ("list", "steps") and not 2 <= len(ps) <= 4:
            return ("koraci imaju" if g["kind"] == "steps" else "nabrajanje ima") + " 2 do 4 stavke"
        if g["kind"] == "compare" and g.get("sign") not in SIGNS:
            return f"znak mora biti jedan od {' '.join(SIGNS)}"
        for p in ps:
            float(p["t"])
            if not str(p["text"]).strip() or len(str(p["text"])) > LIMIT[g["kind"]]:
                return f"tekst mora imati 1 do {LIMIT[g['kind']]} znakova: {p['text']}"
            if g["kind"] in ("compare", "number") and not 1 <= len(str(p["big"])) <= 7:
                return f"veliki tekst ima 1 do 7 znakova: {p['big']}"
            if BROKEN & set(str(p["text"]) + str(p.get("big", "")) + str(p.get("unit", ""))):
                return f"pokvarena slova (kodiranje): {p['text']}"
            if p.get("icon") and p["icon"] not in ICONS:
                return f"nema sličice {p['icon']}; ima: {', '.join(ICONS)}"
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return f"nepotpun zapis: {exc!r}"
    return ""


def not_hers(g: dict, said: str) -> str:
    """A graphic shows only what she says or wrote herself: every number, and most of the words."""
    said = said.lower()
    numbers = set(re.findall(r"\d+(?:[.,]\d+)?", said))
    for text in texts(g):
        for n in re.findall(r"\d+(?:[.,]\d+)?", text):
            if n not in numbers:
                return f"broj {n} nije izgovorila niti napisala"
    longer = [w for text in texts(g) for w in re.findall(r"[^\W\d_]{4,}", text.lower())]
    # the stem, because Croatian bends the end: riba, ribi; hrana, hrani
    known = [w for w in longer if re.search(rf"\b{re.escape(w[:3] if len(w) == 4 else w[:4])}", said)]
    if longer and len(known) < 0.6 * len(longer):
        return "riječi nisu njezine: " + ", ".join(w for w in longer if w not in known)
    return ""


def schedule(graphics: list, remap, said: str, free_from: float, free_to: float) -> tuple[list[dict], list[dict]]:
    """(what is drawn, what is left out and why). Times become output seconds; `free_from` is when the name tag has
    gone, `free_to` when the booking card comes: all three live in the same band."""
    good, out = [], []
    for i, g in enumerate(graphics if isinstance(graphics, list) else []):
        why = wrong_shape(g) or not_hers(g, said)
        if why:
            out.append({"graphic": i + 1, "why": why})
            continue
        when = [remap(float(p["t"])) for p in parts(g)]
        if when != sorted(when):
            out.append({"graphic": i + 1, "why": "dijelovi nisu redom kako ih govori"})
            continue
        good.append((when, i + 1, g))
    good.sort(key=lambda x: x[0][0])
    plan = []
    for n, (when, no, g) in enumerate(good):
        start = max(0.0, when[0] - 0.15)
        # steps show one item at a time, so only the last one still has to be read when the card leaves
        words = sum(len(t.split()) for t in (texts({"kind": "tip", "text": parts(g)[-1]["text"]}) if g["kind"] == "steps" else texts(g)))
        want = when[-1] + 0.45 + max(2.4, 0.38 * words + 0.9)
        stop = min([want, free_to - 0.1] + [x[0][0] - 0.25 for x in good[n + 1:n + 2]])
        why = ""
        if len(plan) == MAX:
            why = f"najviše {MAX} po videu"
        elif start < free_from:
            why = f"počinje na {start:.1f} s, a do {free_from:.1f} s tu stoji natpis s imenom"
        elif stop - when[-1] - 0.45 < HOLD:
            why = f"ne stane prije sljedeće grafike ili kartice (slobodno do {free_to:.1f} s)"
        if why:
            out.append({"graphic": no, "why": why})
            continue
        start, dur = round(start * FPS) / FPS, round((stop - start) * FPS) / FPS
        plan.append({"graphic": no, "t0": start, "dur": dur, "at": [round(max(0.05, w - start), 3) for w in when], "g": g})
    return plan, sorted(out, key=lambda o: o["graphic"])


# ---------------------------------------------------------------- HyperFrames
def node_bin() -> str:
    """The Node that pip put next to this Python (nodejs-wheel, the same on Windows and Linux), else the system's."""
    try:
        from nodejs_wheel import executable
        root = Path(executable.ROOT_DIR)
        exe = root / "node.exe" if os.name == "nt" else root / "bin" / "node"
        if exe.exists():
            return str(exe)
    except ImportError:
        pass
    return shutil.which("node") or ""


def command() -> list[str]:
    """node and the pinned HyperFrames of this folder; raises with what is missing."""
    node = node_bin()
    if not node:
        raise RuntimeError("Node nije instaliran")
    pkg = HERE / "node_modules" / "hyperframes" / "package.json"
    if not pkg.exists():
        raise RuntimeError("HyperFrames nije instaliran (npm ci u server/graphics)")
    b = json.loads(pkg.read_text(encoding="utf-8"))["bin"]
    return [node, str(pkg.parent / (b if isinstance(b, str) else b["hyperframes"]))]


def environment() -> dict:
    e = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1", "CI": "1"}
    if node_bin():      # HyperFrames starts helpers of its own with plain "node"
        e["PATH"] = str(Path(node_bin()).parent) + os.pathsep + e.get("PATH", "")
    return e


def private_cache(home: Path | None = None) -> None:
    """HyperFrames takes no browser from a cache folder that others may write to, and a fresh Ubuntu makes ~/.cache exactly like
    that (umask 002): a new server had no graphics at all, with one warning in a long log (tried in a VM, 25 Dec 2026)."""
    if os.name == "nt":
        return
    for d in ((home or Path.home()) / ".cache", (home or Path.home()) / ".cache" / "hyperframes"):
        d.mkdir(mode=0o755, exist_ok=True)
        if (mode := d.stat().st_mode) & 0o022:
            d.chmod(mode & ~0o022)


def install() -> None:
    """The exact versions of package-lock.json, then HyperFrames' own browser when no path to one is set."""
    private_cache()
    node = Path(node_bin() or sys.exit("graphics: Node nije instaliran"))
    npm = next((p for p in (node.parent / "node_modules/npm/bin/npm-cli.js", node.parent.parent / "lib/node_modules/npm/bin/npm-cli.js")
                if p.exists()), None)
    npm_cmd = [str(node), str(npm)] if npm else [shutil.which("npm") or sys.exit("graphics: npm nije instaliran")]
    subprocess.run(npm_cmd + ["ci", "--no-audit", "--no-fund", "--omit=dev"], cwd=HERE, env=environment(), check=True)
    if not os.environ.get("HYPERFRAMES_BROWSER_PATH"):
        subprocess.run(command() + ["browser", "ensure"], cwd=HERE, env=environment(), check=True)


def doctor() -> bool:
    try:
        with tempfile.TemporaryDirectory() as t:
            render(page(DEMO[3], [0.1], 1.0), Path(t) / "x.mov")
        print("graphics: ok")
        return True
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"graphics: off, videos go out without them ({exc})")
        return False


def render(html_text: str, dest: Path, timeout: int = 300) -> None:
    """One transparent ProRes 4444 clip. The project lives in a temporary folder that is gone afterwards."""
    cmd = command()
    with tempfile.TemporaryDirectory(prefix="mama_gfx_") as tmp:
        d = Path(tmp)
        (d / "index.html").write_text(html_text, encoding="utf-8")
        shutil.copy(HERE / "node_modules" / "gsap" / "dist" / "gsap.min.js", d)
        (d / "fonts").mkdir()
        for f in ("Inter-Black.ttf", "Inter-ExtraBold.ttf"):
            shutil.copy(FONTS / f, d / "fonts")
        r = subprocess.run(cmd + ["render", "--format", "mov", "--fps", str(FPS), "--output", str(d / "o.mov"), "--quiet"],
                           cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           # its history and frame cache go with this folder, or they would grow with every video
                           env={**environment(), "HYPERFRAMES_HISTORY_ROOT": str(d / "h"), "HYPERFRAMES_EXTRACT_CACHE_DIR": str(d / "x")})
        if r.returncode or not (d / "o.mov").exists():
            raise RuntimeError("HyperFrames: " + ((r.stderr or r.stdout).strip()[-300:] or f"exit {r.returncode}"))
        fmt = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt", "-of", "csv=p=0",
                              str(d / "o.mov")], capture_output=True, text=True).stdout
        if not fmt.startswith("yuva"):
            raise RuntimeError(f"HyperFrames: slika nije prozirna ({fmt.strip()})")
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_suffix(".part")
        shutil.copy(d / "o.mov", part)
        os.replace(part, dest)


def job_text(job: Path) -> str:
    """What she wrote herself: scripts and attachments of this job, when there are any."""
    out = []
    try:
        out += json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8")).get("scripts") or []
    except (OSError, ValueError):
        pass
    out += [p.read_text(encoding="utf-8", errors="ignore") for p in (job / "package" / "prilozi").glob("*.txt")]
    return " ".join(out)


def layers(graphics: list, remap, said: str, free_from: float, free_to: float, work: Path = Path("work")) -> list[dict]:
    """[{"mov", "t0", "dur"}] for the editor. Draws what is not drawn yet, skips what cannot be drawn."""
    plan, out = schedule(graphics, remap, said + " " + job_text(work.parent), free_from, free_to)
    done = []
    for p in plan:
        text = page(p["g"], p["at"], p["dur"])
        mov = work / "gfx" / (hashlib.sha1(f"{VERSION}{text}".encode()).hexdigest()[:12] + ".mov")
        try:
            if not mov.exists():
                render(text, mov)
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            out.append({"graphic": p["graphic"], "why": str(exc)[:300]})
            continue
        done.append({"mov": mov.as_posix(), "t0": p["t0"], "dur": p["dur"], "graphic": p["graphic"], "kind": p["g"]["kind"]})
    work.mkdir(exist_ok=True)
    (work / "graphics.json").write_text(json.dumps({"drawn": done, "left_out": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


DEMO = [
    {"kind": "list", "items": [{"t": .2, "text": "fermentirano", "icon": "jar"}, {"t": .9, "text": "suhomesnato", "icon": "salami"},
                               {"t": 1.6, "text": "riba", "icon": "fish"}, {"t": 2.3, "text": "alkohol", "icon": "wine"}]},
    {"kind": "compare", "left": {"t": .2, "big": "37 g", "text": "čipsa", "icon": "chips"}, "right": {"t": 1.4, "big": "230 g", "text": "krumpira", "icon": "potato"}, "sign": "="},
    {"kind": "number", "t": .2, "big": "200", "unit": "kcal", "text": "u 37 g čipsa"},
    {"kind": "tip", "t": .2, "text": "Što svježije, to bolje"},
    {"kind": "warn", "t": .2, "text": "Otežano disanje: odmah hitna medicinska pomoć"},
    {"kind": "steps", "items": [{"t": .2, "text": "Probiotik za mamu i bebu"}, {"t": 1.8, "text": "Isti ritam svaki dan"},
                                {"t": 3.4, "text": "Mirna soba i mrak"}]},
    {"kind": "list", "items": [{"t": .2, "text": "san", "icon": "moon"}, {"t": .9, "text": "ritam", "icon": "clock"},
                               {"t": 1.6, "text": "beba", "icon": "baby"}, {"t": 2.3, "text": "probiotik", "icon": "capsule"}]}]

if __name__ == "__main__":
    if sys.argv[1:2] in (["doctor"], ["install"]):
        if sys.argv[1] == "install":
            try:
                install()
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                print(f"graphics: install failed ({exc})")
        sys.exit(0 if doctor() else 1)
    elif sys.argv[1:2] == ["demo"]:
        for i, g in enumerate(DEMO):
            at = [p["t"] for p in parts(g)]
            render(page(g, at, at[-1] + 2.6), Path(sys.argv[2]) / f"{i}_{g['kind']}.mov")
            print(g["kind"])
    else:
        print(__doc__)
