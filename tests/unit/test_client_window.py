"""Client logic behind the window (decision D13): greeting, files, manifest. No pywebview needed."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))

from mama_uploader import demo, files, greeting, package  # noqa: E402

UX = (ROOT / "docs/UX_COPY_HR.md").read_text(encoding="utf-8")
SCHEMA = json.loads((ROOT / "contracts/manifest.schema.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("hm,expected", [("05:00", "Dobro jutro"), ("08:30", "Dobro jutro"), ("10:59", "Dobro jutro"),
                                         ("11:00", "Bok"), ("14:00", "Bok"), ("17:59", "Bok"),
                                         ("18:00", "Dobra večer"), ("21:15", "Dobra večer"), ("04:59", "Dobra večer")])
def test_greeting_follows_the_clock(hm, expected):
    h, m = map(int, hm.split(":"))
    assert greeting.greeting(dt.datetime(2026, 12, 24, h, m)) == expected


def test_question_is_fixed_for_a_day_and_moves_on_the_next():
    d = dt.date(2026, 12, 24)
    assert greeting.question(d) == greeting.question(d)
    seen = [greeting.question(d + dt.timedelta(days=i)) for i in range(5)]
    assert sorted(seen) == sorted(greeting.QUESTIONS)
    assert greeting.question(d + dt.timedelta(days=1)) != greeting.question(d)


def test_every_text_in_the_window_is_in_the_ux_copy():
    for q in greeting.QUESTIONS:
        assert q in UX
    for g in ("Dobro jutro", "Bok", "Dobra večer"):
        assert g in UX
    assert files.UNREADABLE in UX
    for status in ("Kopiram snimke na laptop", "Šaljem", "Provjeravam da je sve stiglo"):
        assert status in UX and status in (ROOT / "client/mama_uploader/demo.py").read_text(encoding="utf-8")
    html = (ROOT / "client/ui/index.html").read_text(encoding="utf-8")
    for text in ("Jedan video", "Sve snimke postaju jedan video.", "Serijal", "Više dijelova, svaki svoj video.",
                 "Recept", "Kuhanje, korak po korak.", "Tekst, ako ga imaš", "Ime serijala",
                 "Tekstovi za sve dijelove, ako ih imaš", "Želim sama povezati", "Koji tekst ide uz koji dio?",
                 "Dijelovi su poredani kako si ih snimala.", "Ime recepta", "Recept, ako ga imaš",
                 "Ne vadi kameru i ne zatvaraj laptop.", "Javit ću ti kad bude gotovo. 🙏",
                 "Možeš izvaditi kameru. Video stiže ovdje, čut ćeš zvuk kad bude gotov.", "U redu",
                 "Zalijepi ili napiši tekst", "Povuci Word datoteku ovdje ili", "Odaberi datoteku", "Pošalji", "Natrag"):
        assert text in html, text
        assert text in UX, text


def test_the_page_answers_every_call_from_python_and_every_ending_has_its_words():
    """Python calls app.<name>() blind (evaluate_js): a name the page does not have would leave her on the old screen."""
    py = (ROOT / "client/mama_uploader/ui.py").read_text(encoding="utf-8")
    js = (ROOT / "client/ui/app.js").read_text(encoding="utf-8")
    exposed = re.search(r"window\.app = \{(.*?)\};", js, re.S)[1]
    called = set(re.findall(r'(?:_js\(|_say\(|screen, what = )"(\w+)"', py))
    assert {"progress", "done", "offline", "lowDisk", "notCopied", "charging", "reset"} <= called
    for name in called:
        assert re.search(rf"\b{name}\b", exposed), f"app.{name} is not in the page"
    html = (ROOT / "client/ui/index.html").read_text(encoding="utf-8")
    for text in ("Na kameri dodirni Transfer", "Dodirni red u kojem piše Transfer, to je prijenos. Snimke su onda ovdje.", "Samo punim kameru",
                 "Snimke nisu kopirane do kraja", "Izvadi kabel, spoji kameru ponovno i pošalji još jednom.",
                 "Čim se veza vrati, šaljem ih, ne moraš ništa raditi."):
        assert text in html and text in UX, text
    for text in ("Ovaj laptop nije spojen na server, zato javi Juri.", "Od ovih snimaka je video već napravljen, čeka te u Mojim videima.",
                 "Ove snimke su već stigle prije, na tom videu se već radi."):
        assert text in js and text in UX, text
    for text in re.findall(r'"error": "([^"]+)"', py):
        assert text in UX, text


@pytest.mark.parametrize("n,nom,gen", [(1, "1 snimka", "od 1 snimke"), (3, "3 snimke", "od 3 snimke"),
                                       (5, "5 snimaka", "od 5 snimaka"), (8, "8 snimaka", "od 8 snimaka"),
                                       (12, "12 snimaka", "od 12 snimaka"), (21, "21 snimka", "od 21 snimke")])
def test_croatian_counts(n, nom, gen):
    assert greeting.clips_label(n) == nom and greeting.of_clips(n) == gen


def test_only_word_and_text_files_are_taken(tmp_path):
    ok = tmp_path / "Histamin.docx"; ok.write_bytes(b"PK\x03\x04 fake docx")
    txt = tmp_path / "skripta.TXT"; txt.write_text("tekst")
    pdf = tmp_path / "x.pdf"; pdf.write_bytes(b"%PDF")
    empty = tmp_path / "prazno.txt"; empty.write_text("")
    assert files.check(ok)["size"] > 0 and "error" not in files.check(txt)
    assert files.check(pdf)["error"] == files.UNREADABLE
    assert files.check(empty)["error"] == files.UNREADABLE
    assert files.check(tmp_path / "missing.docx")["error"] == files.UNREADABLE


def _clips():
    return [{k: c[k] for k in ("name", "size", "sha256", "recorded_at")} for c in demo.fake_clips(4)]


def test_single_with_text_and_file_matches_the_contract(tmp_path):
    f = tmp_path / "Histamin.docx"; f.write_bytes(b"PK fake")
    m = package.build_manifest({"kind": "single", "scripts": ["  Ovo nije mamurluk.  "], "attachments": [{"path": str(f)}]},
                               _clips(), "mama-laptop", "0.1.0")
    jsonschema.validate(m, SCHEMA)
    assert m["kind"] == "single" and m["parts"] == 1 and m["scripts"] == ["Ovo nije mamurluk."]
    assert m["attachments"][0]["name"] == "Histamin.docx" and len(m["attachments"][0]["sha256"]) == 64
    assert "scripts_combined" not in m


def test_series_with_all_texts_at_once():
    m = package.build_manifest({"kind": "series", "name": "Probava", "parts": 4, "scripts": ["Dio 1 ... Dio 4 ..."],
                                "scripts_combined": True}, _clips(), "mama-laptop", "0.1.0")
    jsonschema.validate(m, SCHEMA)
    assert m["parts"] == 4 and m["scripts_combined"] is True and len(m["scripts"]) == 1


def test_series_linked_by_her_has_one_script_per_part(tmp_path):
    f = tmp_path / "dio2.docx"; f.write_bytes(b"PK fake")
    m = package.build_manifest({"kind": "series", "name": "Probava", "parts": 4, "scripts": ["a", "", "", "d"],
                                "scripts_combined": False, "attachments": [{"path": str(f), "part": 2}]},
                               _clips(), "mama-laptop", "0.1.0")
    jsonschema.validate(m, SCHEMA)
    assert m["scripts"] == ["a", "", "", "d"] and m["attachments"][0]["part"] == 2


def test_series_linked_with_wrong_number_of_texts_is_refused():
    with pytest.raises(ValueError):
        package.build_manifest({"kind": "series", "parts": 4, "scripts": ["a"], "scripts_combined": False},
                               _clips(), "mama-laptop", "0.1.0")


def test_recipe_and_ulid():
    m = package.build_manifest({"kind": "recipe", "name": "Leća s povrćem", "scripts": [""]}, _clips(), "mama-laptop", "0.1.0")
    jsonschema.validate(m, SCHEMA)
    assert m["name"] == "Leća s povrćem" and len(m["package_id"]) == 26
    assert package.ulid() != package.ulid()


def test_demo_send_reaches_100_and_counts_clips():
    seen = []
    demo.simulate_send(demo.fake_clips(8), seen.append, seconds=0.3)
    assert seen[-1]["percent"] == 100
    assert any(p["status"].startswith("Šaljem") and p["status"].endswith("od 8 snimaka") for p in seen)


def test_window_api_without_a_window(tmp_path, monkeypatch):
    from mama_uploader import ui
    monkeypatch.setattr(ui.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(ui.demo, "simulate_send", lambda clips, cb: cb({"percent": 100, "status": "x", "eta_min": 0}))
    api = ui.Api(demo.fake_clips(8), demo_mode=True)
    start = api.get_start()
    assert start["clips_label"] == "8 snimaka" and start["total_min"] >= 1 and start["greeting"] in ("Dobro jutro", "Bok", "Dobra večer")
    f = tmp_path / "Histamin.docx"; f.write_bytes(b"PK fake")
    calls = []
    api._js = lambda name, payload: calls.append((name, payload))
    api.on_drop({"dataTransfer": {"files": [{"name": "Histamin.docx", "pywebviewFullPath": str(f)}, {"name": "slika.jpg"}]}})
    added = calls[-1][1]
    assert calls[-1][0] == "addFiles" and added[0]["name"] == "Histamin.docx" and added[1]["error"] == files.UNREADABLE
    api._send({"kind": "single", "scripts": ["tekst"], "attachments": [{"path": str(f)}]})
    out = Path(calls[-1][1]["package"])
    assert calls[-1][0] == "done" and (out / "prilozi" / "Histamin.docx").exists()
    jsonschema.validate(json.loads((out / "manifest.json").read_text(encoding="utf-8")), SCHEMA)
    assert (ROOT / "client/ui/index.html").exists() and ui.ui_dir().name == "ui"


# ---------- Block 5.1: free space check before copying (screen E6)

def _camera(tmp_path, sizes=(1000, 2000)):
    cam = tmp_path / "DCIM"
    cam.mkdir()
    clips = []
    for i, size in enumerate(sizes):
        p = cam / f"DJI_{i:04d}.MP4"
        p.write_bytes(b"x" * size)
        clips.append({"name": p.name, "path": str(p), "size": size, "recorded_at": "2026-12-07T10:00:00", "duration_s": 5})
    return clips


def _real_api(tmp_path, monkeypatch, clips):
    from mama_uploader import config, ui
    videos = tmp_path / "Videos" / "Nutricentar"
    monkeypatch.setattr(ui.package, "videos_dir", lambda: videos)
    api = ui.Api(clips, demo_mode=False, cfg=config.Config(device_token="t"))
    calls = []
    api._js = lambda name, payload: calls.append(name)
    return api, calls, videos


def test_free_space_is_measured_on_the_drive_even_before_the_folder_exists(tmp_path):
    missing = tmp_path / "Videos" / "Nutricentar"
    assert package.free_bytes(missing) > 0
    assert package.has_room(missing, 0, margin=0)
    assert not package.has_room(missing, package.free_bytes(missing) + 1, margin=0)


def test_a_full_disk_is_recognised_on_linux_and_windows():
    import errno
    assert package.is_disk_full(OSError(errno.ENOSPC, "No space left on device"))
    win = OSError(errno.EINVAL, "disk full")
    win.winerror = 112
    assert package.is_disk_full(win)
    assert not package.is_disk_full(OSError(errno.ENOENT, "missing"))
    assert not package.is_disk_full(ValueError("x"))


def test_low_disk_shows_e6_before_anything_is_copied(tmp_path, monkeypatch):
    clips = _camera(tmp_path)
    api, calls, videos = _real_api(tmp_path, monkeypatch, clips)
    monkeypatch.setattr(package, "free_bytes", lambda folder: 2500)  # less than the clips plus the margin
    api._send({"kind": "single", "scripts": ["tekst"], "attachments": []})
    assert calls == ["lowDisk"]
    assert not videos.exists(), "nothing is copied"
    assert all(Path(c["path"]).exists() for c in clips), "nothing is deleted from the camera"


def test_a_disk_that_fills_up_during_the_copy_shows_e6_not_e5(tmp_path, monkeypatch):
    import errno
    clips = _camera(tmp_path)
    api, calls, _ = _real_api(tmp_path, monkeypatch, clips)

    def full(src, dest, on_bytes=None):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(package, "copy_verified", full)
    api._send({"kind": "single", "scripts": ["tekst"], "attachments": []})
    assert calls[-1] == "lowDisk", "E5 would say the clips are safe on the laptop, which is not true here"
    assert all(Path(c["path"]).exists() for c in clips)


def test_screen_e6_uses_the_ux_copy():
    html = (ROOT / "client/ui/index.html").read_text(encoding="utf-8")
    js = (ROOT / "client/ui/app.js").read_text(encoding="utf-8")
    for text in ("Laptop ima malo slobodnog mjesta", "Javi Juri. Snimke su i dalje na kameri."):
        assert text in UX and text in html, text
    assert 'id="lowdisk"' in html and "lowDisk" in js
