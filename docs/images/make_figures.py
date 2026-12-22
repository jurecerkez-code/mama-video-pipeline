#!/usr/bin/env python3
"""Draws the explanatory figures in docs/images as plain SVG (no dependencies).

    python docs/images/make_figures.py

roadmap.svg      the 8 phases as one line with step numbers and end to end tests
setup_map.svg    what is set up at mom's and what on Jure's side
test_map.svg     the handshakes between the parts and what each end to end test covers
mama_card.svg    printable card for mom (Croatian), 4 steps

pipeline.svg (the README hero) is hand drawn and not generated here.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent
GREEN, DARK, GREY, LIGHT, PALE, RED = "#3e8e41", "#1f2328", "#57606a", "#8c959f", "#e9f5ea", "#c0392b"
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, t, size=15, weight=400, fill=DARK, anchor="middle"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(t)}</text>'


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">'
            f'<rect width="{w}" height="{h}" rx="18" fill="#ffffff"/>{"".join(body)}</svg>\n')


# ------------------------------------------------------------------ roadmap
PHASES = [
    ("Safe", "data safe,", "build machine", "1 2", None),
    ("Editor", "renders old", "videos again", "3 to 7", None),
    ("Brain", "Hermes edits", "all 3 kinds", "8 to 12", None),
    ("Factory", "checked, sent,", "runs alone", "13 to 17", "E2E 1"),
    ("Door", "uploads,", "Tailscale", "18 19 20", "E2E 2 · 6"),
    ("App", "mom's app,", "real camera", "21 to 24", "E2E 3 · 4"),
    ("Mom", "server host,", "mom alone", "25 26 27", "E2E 5"),
    ("Live", "straight", "to mom", "28 29", None),
]
LATER = [("Publish", "posts on", "her profiles"), ("Learn", "weekly", "report")]


def roadmap():
    w, h, x0, dx, y = 1240, 450, 70, 112, 175
    b = [text(w / 2, 50, "Make it Safe, teach the Editor, give it a Brain, build the Factory,", 22, 800),
         text(w / 2, 80, "open the Door, ship the App, visit Mom, go Live. Later: Publish, Learn.", 22, 800),
         f'<line x1="{x0}" y1="{y}" x2="{x0 + dx * 7}" y2="{y}" stroke="{GREEN}" stroke-width="10" stroke-linecap="round"/>',
         f'<line x1="{x0 + dx * 7}" y1="{y}" x2="{x0 + dx * 9}" y2="{y}" stroke="{LIGHT}" stroke-width="6" stroke-dasharray="10 8"/>']
    for i, (name, l1, l2, steps, e2e) in enumerate(PHASES):
        x = x0 + dx * i
        big = i in (6, 7)
        b.append(f'<circle cx="{x}" cy="{y}" r="{29 if big else 25}" fill="#ffffff" stroke="{GREEN if not big else DARK}" stroke-width="7"/>')
        b.append(text(x, y + 7, str(i), 20, 800, GREEN if not big else DARK))
        b.append(text(x, y + 60, name, 20, 800))
        b.append(text(x, y + 84, l1, 13, 400, GREY))
        b.append(text(x, y + 101, l2, 13, 400, GREY))
        b.append(f'<rect x="{x - 52}" y="{y + 116}" width="104" height="28" rx="14" fill="{PALE}"/>')
        b.append(text(x, y + 135, steps, 14, 700, GREEN))
        if e2e:
            b.append(f'<rect x="{x - 46}" y="{y - 76}" width="92" height="26" rx="6" fill="{DARK}"/>')
            b.append(text(x, y - 58, e2e, 13, 700, "#ffffff"))
            b.append(f'<line x1="{x}" y1="{y - 50}" x2="{x}" y2="{y - 29}" stroke="{DARK}" stroke-width="2"/>')
    for k, (name, l1, l2) in enumerate(LATER):
        x = x0 + dx * (8 + k)
        b.append(f'<circle cx="{x}" cy="{y}" r="22" fill="#ffffff" stroke="{LIGHT}" stroke-width="5" stroke-dasharray="6 5"/>')
        b.append(text(x, y + 7, str(8 + k), 18, 800, LIGHT))
        b.append(text(x, y + 60, name, 20, 800, LIGHT))
        b.append(text(x, y + 84, l1, 13, 400, LIGHT))
        b.append(text(x, y + 101, l2, 13, 400, LIGHT))
        b.append(text(x, y + 135, "if mom wants", 13, 700, LIGHT))
    xm = x0 + dx * 6
    b.append(text(xm, y + 172, "Christmas trip", 14, 700, RED))
    b.append(text(50, h - 26, "Black boxes: end to end tests (TESTING.md). Numbers in green: steps, as in python tools/next.py and BUILD_GUIDE.md. Grey: later phases.", 13, 400, GREY, "start"))
    return svg(w, h, b)


# ------------------------------------------------------------------ setup map
def card(x, y, w, h, title, lines, when):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#ffffff" stroke="#d0d7de" stroke-width="2"/>',
           text(x + 18, y + 30, title, 17, 800, DARK, "start")]
    for k, l in enumerate(lines):
        out.append(f'<circle cx="{x + 24}" cy="{y + 55 + k * 22}" r="4" fill="{GREEN}"/>')
        out.append(text(x + 36, y + 60 + k * 22, l, 14, 400, GREY, "start"))
    out.append(text(x + w - 16, y + 30, when, 13, 700, GREEN, "end"))
    return out


def setup_map():
    w, h = 1240, 640
    b = [text(w / 2, 46, "What gets set up where", 24, 800),
         f'<rect x="30" y="80" width="560" height="520" rx="16" fill="{PALE}"/>',
         text(310, 115, "AT MOM'S  ·  Croatia  ·  once, Phase 6", 17, 800, GREEN),
         f'<rect x="650" y="80" width="560" height="520" rx="16" fill="#f3f4f6"/>',
         text(930, 115, "YOUR SIDE  ·  Phases 0 to 6", 17, 800, DARK)]
    b += card(50, 135, 520, 120, "Her laptop (Windows)", ["Tailscale, tag mama-laptop, key expiry off", "MamaUploader from a USB stick, starts with Windows", "at least 50 GB free, sleep after 30 min"], "Block 6.3")
    b += card(50, 270, 520, 98, "The camera (Pocket 3)", ["1080p, 9:16, 30 fps, normal colour", "microSD formatted in the camera"], "Block 6.3")
    b += card(50, 383, 520, 98, "Her mail", ["one test mail from the sender account", "marked not spam, sender in contacts"], "Block 6.3")
    b += card(50, 496, 250, 90, "The card", ["4 steps, Croatian", "next to her laptop"], "Block 6.3")
    b += card(320, 496, 250, 90, "Server (D8)", ["old laptop, if chosen", "bootstrap.sh, charger"], "Block 6.2")
    b += card(670, 135, 520, 142, "Build machine, then server host", ["your Windows laptop: build and test", "Linux parts proven in GitHub Actions", "server host (D8): bootstrap.sh, one prompt", "Tailscale tag video-server"], "0.2 to 6.1")
    b += card(670, 292, 520, 120, "Accounts", ["sender Gmail with app password", "Nebius key, vision model name", "Telegram bot, Healthchecks (optional)"], "Blocks 0.1, 3.3")
    b += card(670, 427, 520, 76, "Tailscale policy", ["2 tags, 1 rule: mom reaches only port 8787"], "Block 6.2")
    b += card(670, 518, 250, 68, "Your laptop", ["Windows side: the app"], "4.3 to 5.4")
    b += card(940, 518, 250, 68, "Your phone", ["Telegram notices"], "Block 3.3")
    b.append(f'<line x1="590" y1="340" x2="650" y2="340" stroke="{DARK}" stroke-width="3" stroke-dasharray="7 6"/>')
    b.append(text(620, 330, "8787", 13, 800, DARK))
    b.append(text(w / 2, 628, "Mom never sets up anything herself. Everything on her side is done once by you, in person or on a call.", 14, 400, GREY))
    return svg(w, h, b)


# ------------------------------------------------------------------ test map
PARTS = ["Camera", "App", "Inbox", "Worker", "Hermes", "Gate", "Mail"]
HANDSHAKES = ["H1 files", "H2 receipt", "H3 job", "H4 task", "H5 submit", "H6 send"]
E2E = [  # name, first part, last part, block, where
    ("E2E 1 Golden", 3, 6, "Block 3.3", "server"),
    ("E2E 2 Door", 2, 6, "Block 4.1", "folder from Windows"),
    ("E2E 6 Weekly self test", 2, 6, "Block 4.2", "every Sunday, on the host"),
    ("E2E 3 Stick", 1, 6, "Block 5.2", "USB stick as camera"),
    ("E2E 4 Camera", 0, 6, "Block 5.3", "real Pocket 3, your laptop"),
    ("E2E 5 Mom", 0, 6, "Block 6.3", "mom alone, at home"),
]


def test_map():
    w, h, x0, dx, y = 1240, 620, 95, 175, 140
    b = [text(w / 2, 46, "Every handshake is tested alone, then end to end", 24, 800)]
    for i, p in enumerate(PARTS):
        x = x0 + dx * i
        b.append(f'<rect x="{x - 62}" y="{y - 32}" width="124" height="64" rx="12" fill="{DARK if p == "Hermes" else "#ffffff"}" stroke="{DARK}" stroke-width="2"/>')
        b.append(text(x, y + 6, p, 18, 800, "#ffffff" if p == "Hermes" else DARK))
        if i < len(HANDSHAKES):
            xm = x + dx / 2
            b.append(f'<line x1="{x + 62}" y1="{y}" x2="{x + dx - 66}" y2="{y}" stroke="{LIGHT}" stroke-width="3"/>')
            b.append(f'<circle cx="{xm}" cy="{y}" r="15" fill="{GREEN}"/>')
            b.append(text(xm, y + 5, HANDSHAKES[i].split()[0], 11, 800, "#ffffff"))
            b.append(text(xm, y + 40, HANDSHAKES[i].split()[1], 13, 600, GREEN))
    yy = 240
    for k, (name, a, z, blk, where) in enumerate(E2E):
        ya = yy + k * 58
        xa, xz = x0 + dx * a - 62, x0 + dx * z + 62
        col = GREEN if "Weekly" in name else DARK
        b.append(f'<rect x="{xa}" y="{ya}" width="{xz - xa}" height="34" rx="17" fill="{col}" opacity="0.92"/>')
        b.append(text(xa + 16, ya + 23, name, 15, 800, "#ffffff", "start"))
        b.append(text(xz - 16, ya + 23, f"{blk} · {where}", 13, 500, "#ffffff", "end"))
    b.append(text(w / 2, h - 22, "Green dots: handshake tests (contract tests, TESTING.md). Bars: what each end to end test covers, and the block where it first passes.", 14, 400, GREY))
    return svg(w, h, b)


# ------------------------------------------------------------------ mom's card
def mama_card():
    w, h = 794, 1123  # A4 at 96 dpi, prints well
    steps = [
        ("Snimi video", ["Kao i uvijek, s kamerom."]),
        ("Spoji kameru u laptop", ["Kabel u kameru i u laptop.", "Na kameri dodirni: Prijenos datoteka."]),
        ("Odaberi i pošalji", ["Jedan video, Serijal ili Recept.", "Tekst ili Word datoteka ako je imaš,", "pa Pošalji."]),
        ("Čekaj „Hvala ti, mama!”", ["Dok piše Ne vadi kameru, ne diraj ništa.", "Kad piše Hvala ti, mama: izvadi kameru,", "pa čekaj zvuk. Video stiže u Moji videi."]),
    ]
    b = [f'<rect x="0" y="0" width="{w}" height="150" rx="18" fill="{GREEN}"/>',
         text(w / 2, 82, "Novi video u 4 koraka", 46, 800, "#ffffff"),
         text(w / 2, 122, "nutricentarzg", 22, 600, "#e9f5ea")]
    y = 210
    for k, (title, lines) in enumerate(steps, 1):
        b.append(f'<circle cx="95" cy="{y + 20}" r="44" fill="{GREEN}"/>')
        b.append(text(95, y + 38, str(k), 52, 800, "#ffffff"))
        b.append(text(170, y + 22, title, 36, 800, DARK, "start"))
        for j, l in enumerate(lines):
            b.append(text(170, y + 64 + j * 32, l, 24, 400, GREY, "start"))
        y += 110 + 32 * len(lines)
    b.append(f'<rect x="50" y="{h - 150}" width="{w - 100}" height="100" rx="14" fill="{PALE}"/>')
    b.append(text(w / 2, h - 185, "Serijal ili recept snimi cijeli, pa tek onda spoji kameru.", 22, 700, GREEN))
    b.append(text(w / 2, h - 108, "Ako nešto ne radi: javi Juri.", 26, 800, DARK))
    b.append(text(w / 2, h - 72, "Snimke se ne gube: uvijek su na kameri ili na laptopu.", 22, 400, GREY))
    return svg(w, h, b)


if __name__ == "__main__":
    for name, fn in (("roadmap", roadmap), ("setup_map", setup_map), ("test_map", test_map), ("mama_card", mama_card)):
        (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print(f"docs/images/{name}.svg")
