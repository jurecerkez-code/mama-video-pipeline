#!/usr/bin/env python3
"""Draws the printable card for mom as plain SVG (no dependencies).

    python docs/images/make_figures.py

pipeline.svg (the picture in the README) is hand drawn and not generated here.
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


# ------------------------------------------------------------------ mom's card
def mama_card():
    w, h = 794, 1123  # A4 at 96 dpi, prints well
    steps = [
        ("Snimi video", ["Kao i uvijek, s kamerom."]),
        ("Upali kameru i spoji je", ["Kabel ide u kameru i u laptop.", "Na ekranu kamere dodirni Transfer."]),
        ("Pošalji", ["Jedan video, Serijal ili Recept.", "Dodaj tekst ako ga imaš, pa Pošalji.", "Kad piše „Hvala ti, mama!”, izvadi kameru."]),
        ("Kad čuješ zvuk, video je gotov", ["Pogledaj ga, pa pritisni Preuzmi video.", "Nešto ne valja? Zaustavi video na tom mjestu,",
                                            "napiši što treba, pa Pošalji promjene."]),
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
    (OUT / "mama_card.svg").write_text(mama_card(), encoding="utf-8")
    print("docs/images/mama_card.svg")
