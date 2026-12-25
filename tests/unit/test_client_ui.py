"""The "Moji videi" screens in a real browser (Block 7.2, D23): the panel offers only what is on screen, a change
leaves a mark on the timeline, the send reaches the done screen, in light and in soft dark, with no page error.
Skipped where Node, puppeteer-core (server/graphics, E22) or a Chrome is missing, as on a bare CI runner."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHROMES = [os.environ.get("CHROME", ""), "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell",
           shutil.which("chromium") or "", shutil.which("google-chrome") or ""]
CHROME = next((c for c in CHROMES if c and Path(c).exists()), None)
PUPPETEER = ROOT / "server/graphics/node_modules/puppeteer-core"


@pytest.mark.skipif(not (shutil.which("node") and CHROME and PUPPETEER.exists()), reason="no node, chrome or puppeteer-core")
def test_moji_videi_clicked_through_in_light_and_dark():
    r = subprocess.run(["node", str(ROOT / "tests/ui/moji_videi.js")], capture_output=True, text=True, timeout=180,
                       env={**os.environ, "CHROME": CHROME})
    assert r.returncode == 0, r.stdout + r.stderr
    res = json.loads(r.stdout.strip().splitlines()[-1])
    for theme in ("light", "dark"):
        t = res[theme]
        assert t["theme"] == theme and t["card"], "the fourth card shows when the laptop has a token"
        assert len(t["list"]) == 4
        assert t["at2"][0] == "Naslov" and "Zvuk" in t["at2"]
        assert t["at73"][:2] == ["Naslov", "Grafika"] and t["at40"][0] == "Naslov", "the title stands in the green box at the top all the time"
        assert t["at115"][0] == "Kraj videa" and "Naslov" not in t["at115"], "the end does not ask about the title"
        assert t["legend"][:4] == ["Naslov", "Grafika", "Slika proizvoda", "Kraj videa"]
        assert t["marks"] == 1 and t["chips"] == 2, "a timed change marks the timeline, the general note does not"
        assert t["typed"] == ["Pošalji promjene"] and t["moved"] == ["0:40 · samo upisano"], "what she typed counts without Dodaj"
        assert t["kept"] == 2 and t["shown"] == ["0:40 · samo upisano", "0:50 · Titl: \"Drugačije.\"", "još i ovo"], "also when she goes back to the list and in again"
        left = t["left"]
        assert left["cross"] == ["0:40 · drugo"] and left["closed"] == ["0:40 · zatvorila"] and left["older"] == ["0:40 · starije"]
        assert left["soundButton"] == ["Pošalji promjene"] and left["sound"] == left["back"] == ["0:40 · Zvuk: šušti"] and left["other"] == [], "each video keeps its own"
        assert left["loading"] == ["0:40 · dok se skida"] and left["loadingButton"] == ["Pošalji promjene"]
        assert left["playing"], "she reads that it is saved also when the video was playing meanwhile"
        assert t["cancel"] == ["Pošalji promjene"] and t["none"] == ["Preuzmi video"], "Odustani and × take it away"
        assert t["charging"] == ["charging", "videos", "video"] and "Transfer" in t["told"], "the camera only charges: she reads it wherever she is"
        assert "sat vremena" in t["sent"], "a general note goes to Hermes"
        assert t["scroll"] <= 0, "she never scrolls to reach a button"
        assert t["add"] == "Dodaj snimke s laptopa"
        assert len(t["comment"]) == 1 and "0:40" in t["comment"][0] and "ovdje slika" in t["comment"][0]
        assert t["main"] == ["Preuzmi video"] and t["mainChanged"] == ["Pošalji promjene"], "one main button at a time"
        assert "Slušam što govoriš · 2 od 4" in t["waiting"] and "Jure ga gleda" in t["waiting"]
        assert t["ready"] == "Video je gotov!" and t["focus"] == "ready-open"
        assert t["two"] == ["Videi su gotovi!", "Broj gotovih videa: 2"] and t["covers"] == 2, "the second part of a series does not hide the first one"
        assert t["again"] == "NASLOV", "what she has already closed is not counted again"
        assert t["saved"].startswith("Video je spremljen.") and "2026-12-22" in t["saved"]
        assert t["stays"], "another finished video never takes her away from the one she is changing"
        assert t["back"] == "Zatvori", "without the camera there is nothing to go back to"
        assert t["cancelled"] == "videos" and t["picked"] == "start", "a closed dialog leaves her where she was"
        assert t["toggled"] == ("dark" if theme == "light" else "light")
