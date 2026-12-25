"""Decision D24: the finished video comes back to her app. The watcher calls her once and never interrupts, the
download lands in a tidy folder, shadow mode holds until Jure lets it through, the full quality file is kept."""
import datetime as dt
import json
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "client"), str(ROOT / "server"), str(Path(__file__).parent)]

from mama_uploader import config, finished, sound, ui, videos  # noqa: E402
from pipeline import changes, db, versions  # noqa: E402
from test_client_videos import Resp, make  # noqa: E402
from test_moji_videi import client, env  # noqa: E402,F401

DAY = dt.date(2026, 12, 22)
BABY = {"id": "J1", "title": "ZAMISLITE BEBU KOJA SPAVA CIJELU NOĆ", "kind": "single", "name": "", "part": None}


# ---------------------------------------------------------------- folders and names

def test_a_video_gets_a_folder_with_the_date_and_the_title(tmp_path):
    d = finished.folder_for(tmp_path / "v", tmp_path, BABY, DAY)
    assert d.name == "2026-12-22 Zamislite bebu koja spava cijelu noć" and d.is_dir()
    assert finished.file_name(BABY, 1) == "Zamislite bebu koja spava cijelu noć.mp4"
    later = finished.folder_for(tmp_path / "v", tmp_path, {**BABY, "title": "NOVI NASLOV"}, dt.date(2027, 1, 5))
    assert later == d, "version 2 goes beside version 1, on another day and under a new title too"
    assert finished.file_name({**BABY, "title": "NOVI NASLOV"}, 2) == "Novi naslov (verzija 2).mp4"


def test_every_part_of_a_series_goes_to_the_folder_of_the_series(tmp_path):
    s = {"id": "S", "kind": "series", "name": "Probava", "title": "DRUGI MOZAK", "part": [2, 4]}
    assert finished.folder_for(tmp_path / "v", tmp_path, s, DAY).name == "2026-12-22 Serijal Probava"
    assert finished.file_name(s, 1) == "2 od 4 Drugi mozak.mp4"


def test_two_videos_with_one_title_do_not_share_a_folder_and_a_deleted_one_comes_back(tmp_path):
    a = finished.folder_for(tmp_path / "v", tmp_path, BABY, DAY)
    b = finished.folder_for(tmp_path / "v", tmp_path, {**BABY, "id": "J2"}, DAY)
    assert a != b and b.name.endswith("(2)")
    a.rmdir()
    assert finished.folder_for(tmp_path / "v", tmp_path, BABY, DAY).is_dir()


@pytest.mark.parametrize("title, name", [
    ("ŠTO MLADE TJERA U OČAJ?", "Što mlade tjera u očaj"), ("OMEGA 3/6: DA ILI NE?", "Omega 3 6 da ili ne"),
    ("VITAMIN B12 I DNK", "Vitamin B12 i DNK"), ("AUX", "aux video"), ("...", "")])
def test_names_are_ones_windows_accepts(title, name):
    got = finished.clean(finished.sentence(title))
    assert got.lower() == name.lower() and not set(got) & set('\\/:*?"<>|')
    assert finished.file_name({"title": title}, 1).endswith(".mp4")


def test_a_long_title_is_cut_at_a_word():
    s = finished.clean("riječ " * 40)
    assert len(s) <= finished.MAX_NAME and s.endswith("riječ")


# ---------------------------------------------------------------- the download

def test_the_download_is_whole_or_not_there(tmp_path):
    r = Resp(data=b"full quality")
    r.headers = {"Content-Length": "12"}
    v = make(tmp_path, {"/v1/videos/J/v/1/download": r})
    seen = []
    p = v.download("J", 1, tmp_path / "x" / "a.mp4", seen.append)
    assert p.read_bytes() == b"full quality" and seen
    short = Resp(data=b"full")
    short.headers = {"Content-Length": "12"}
    v = make(tmp_path, {"/v1/videos/J/v/2/download": short})
    with pytest.raises(videos.VideosError, match="prekinuta"):
        v.download("J", 2, tmp_path / "x" / "b.mp4")
    assert [f.name for f in (tmp_path / "x").iterdir()] == ["a.mp4"], "nothing half written is left"


def test_the_app_saves_it_into_the_folder_jure_chose(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token="T", finished_dir=str(tmp_path / "Moja mapa")))
    r = Resp(data=b"hd")
    r.headers = {"Content-Length": "2"}
    api._videos = make(tmp_path, {"/v1/videos/J1": Resp(body={**BABY, "shown": 1}), "/v1/videos/J1/v/1/download": r})
    got = api.video_download("J1", 1)
    assert got["ok"] and got["folder"].endswith("Zamislite bebu koja spava cijelu noć")
    assert (tmp_path / "Moja mapa" / got["folder"] / got["file"]).read_bytes() == b"hd"
    assert finished.base("") == Path.home() / "Videos" / "Gotovi videi"


# ---------------------------------------------------------------- the watcher and the sound

class FakeApi:
    def __init__(self, items):
        self.items, self.free, self.opened, self.asked = items, True, [], 0
        self._videos = self

    def list(self):
        self.asked += 1
        return self.items

    def open_by_her(self):
        self.opened.append("her")

    def open_videos(self, fresh=None):
        if self.free:
            self.opened.append([v["id"] for v in fresh or []])
        return self.free


def test_she_is_called_once_and_only_when_she_is_free(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = FakeApi([{"id": "A", "version": 0, "status": "radim"}])
    w = ui.VideosWatcher(api)
    w.step(0)
    assert api.opened == [] and w.next == w.BUSY_S, "something is being made: ask every minute"
    api.items = [{"id": "A", "version": 0, "status": "zadrzan"}]
    w.step(w.next)
    assert api.opened == [] and w.next == 2 * w.BUSY_S, "Jure is looking at it: a minute after his yes she must hear it"
    api.items = [{"id": "A", "version": 1, "status": "gotov"}]
    api.free = False
    w.step(w.next)
    assert api.opened == [] and w.waiting, "she is sending: it waits, it is not lost"
    asked, api.free = api.asked, True
    w.step(w.next - 1)
    assert api.opened == [["A"]] and api.asked == asked, "shown as soon as she is free, without asking again"
    w.step(w.next)
    assert api.opened == [["A"]], "only once"
    assert w.next > w.BUSY_S * 3, "nothing in the making: every ten minutes"


def test_her_click_opens_the_window_also_while_the_server_keeps_the_other_watcher_waiting(tmp_path, monkeypatch):
    import threading
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api, asked, answer = FakeApi([]), threading.Event(), threading.Event()
    monkeypatch.setattr(api, "list", lambda: (asked.set(), answer.wait(20), [])[2])       # a server that is asleep
    slow = threading.Thread(target=lambda: ui.VideosWatcher(api).step(0), daemon=True)
    slow.start()
    assert asked.wait(5)
    videos.leave_signal(tmp_path)
    ui.IconWatcher(api).step()
    assert api.opened == ["her"] and slow.is_alive(), "at once, not when the server answers"
    answer.set(), slow.join(5)
    ui.IconWatcher(api).step()
    assert api.opened == ["her"], "one click opens it once"


def test_a_change_she_sends_while_the_server_answers_is_not_forgotten(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = FakeApi([{"id": "A", "version": 2, "status": "gotov"}])
    w = ui.VideosWatcher(api)
    monkeypatch.setattr(api, "list", lambda: (w.poke(), setattr(api, "asked", api.asked + 1), api.items)[2])
    w.step(0)
    asked = api.asked
    w.step(1)
    assert api.asked == asked + 1, "it asks again at once, not in ten minutes"


def test_a_version_she_brought_back_herself_does_not_call_her(tmp_path):
    videos.new_versions(tmp_path, [{"id": "A", "version": 2, "status": "gotov"}])
    videos.mark_seen(tmp_path, "A", 3)
    assert videos.new_versions(tmp_path, [{"id": "A", "version": 3, "status": "gotov"}]) == []


def test_the_ready_sound_is_a_short_file_and_a_missing_player_never_breaks_the_app():
    with wave.open(str(ROOT / "client/ui/ready.wav")) as w:
        assert 1 < w.getnframes() / w.getframerate() < 4
    assert sound.play_ready(ROOT / "nema") in (True, False)


# ---------------------------------------------------------------- shadow mode and the full quality file

def test_in_shadow_mode_she_waits_for_jure_and_in_auto_she_does_not(client, env):  # noqa: F811
    c, mine, _ = client
    (versions.root(env["job"]) / "released.json").unlink()
    v = c.get("/v1/videos", headers=mine).json()["videos"][0]
    assert (v["status"], v["version"], v["title"]) == ("zadrzan", 0, "")
    for url in ("", "/v/1/video", "/v/1/download", "/v/1/cover"):
        assert c.get(f"/v1/videos/01MOJ{url}", headers=mine).status_code == 404
    assert c.post("/v1/videos/01MOJ/changes", headers=mine, json={"version": 1, "items": []}).status_code == 404
    versions.release(env["job"])
    assert c.get("/v1/videos", headers=mine).json()["videos"][0]["status"] == "gotov"
    (versions.root(env["job"]) / "released.json").unlink()
    con = db.connect(env["data"])
    con.execute("UPDATE jobs SET mode='auto'")
    con.commit()
    assert c.get("/v1/videos", headers=mine).json()["videos"][0]["version"] == 1


def test_a_video_in_the_making_shows_its_step(client, env):  # noqa: F811
    c, mine, _ = client
    con = db.connect(env["data"])
    db.set_state(con, "01MOJ", "hermes")
    v = c.get("/v1/videos", headers=mine).json()["videos"][0]
    assert (v["status"], v["step"], v["step_text"]) == ("radim", 3, "Biram rezove i naslov")
    con.execute("INSERT INTO packages(id, device, manifest_json) SELECT '02DRUGI', device, manifest_json FROM packages")
    db.add_job(con, "02DRUGI", "auto")
    two = {v["id"]: (v["step"], v["step_text"]) for v in c.get("/v1/videos", headers=mine).json()["videos"]}
    assert two == {"01MOJ": (3, "Biram rezove i naslov"), "02DRUGI": (None, "Čeka na red")}, "one video at a time: the other says that it waits"
    db.set_state(con, "01MOJ", "done")
    assert [v["step_text"] for v in c.get("/v1/videos", headers=mine).json()["videos"] if v["id"] == "02DRUGI"] == ["Pripremam snimke"]


def test_every_working_state_has_a_step():
    from inbox import videos_routes as r
    assert set(r.WORKING) == set(r.STEPS) and set(r.STEPS.values()) == set(r.STEP_WORDS)


def test_the_full_quality_file_is_downloaded_and_kept_for_the_newest_versions(client, env):  # noqa: F811
    c, mine, _ = client
    j = env["job"]
    assert c.get("/v1/videos/01MOJ/v/1/download", headers=mine).content == b"video one", "no HD file: the mailed one"
    for k in (2, 3, 4):
        (j / "out.mp4").write_bytes(b"mail %d" % k)
        (j / "out_hd.mp4").write_bytes(b"hd %d" % k)
        versions.save(j, "x")
    assert c.get("/v1/videos/01MOJ/v/4/download", headers=mine).content == b"hd 4"
    assert [n for n in versions.numbers(j) if (versions.root(j) / f"v{n}" / "out_hd.mp4").exists()] == [3, 4]


def test_bringing_back_an_old_version_never_leaves_another_versions_full_quality_file(env):  # noqa: F811
    j = env["job"]
    (j / "out.mp4").write_bytes(b"two")
    (j / "out_hd.mp4").write_bytes(b"hd two")
    versions.save(j, "x")
    n = changes.restore(j, env["con"], 1)
    assert versions.best_file(j, n).read_bytes() == b"video one"


# ---------------------------------------------------------------- her download is her yes: older versions go (D25)

def three(env):
    j = env["job"]
    for k in (2, 3):
        (j / "out.mp4").write_bytes(b"mail %d" % k)
        versions.save(j, "x")
    return j


def test_downloading_the_newest_version_deletes_the_older_ones_and_keeps_what_was_corrected(client, env):  # noqa: F811
    c, mine, other = client
    j = three(env)
    assert c.post("/v1/videos/01MOJ/keep", headers=mine, json={"version": 2}).json() == {"deleted": []}, "not the newest"
    db.set_state(db.connect(env["data"]), "01MOJ", "rerender")
    assert c.post("/v1/videos/01MOJ/keep", headers=mine, json={"version": 3}).json() == {"deleted": []}, "one is being made"
    db.set_state(db.connect(env["data"]), "01MOJ", "done")
    assert c.post("/v1/videos/01MOJ/keep", headers=other, json={"version": 3}).status_code == 404
    assert versions.numbers(j) == [1, 2, 3]
    assert c.post("/v1/videos/01MOJ/keep", headers=mine, json={"version": 3}).json() == {"deleted": [1, 2]}
    assert versions.numbers(j) == [3] and c.get("/v1/videos/01MOJ/v/3/video", headers=mine).content == b"mail 3"
    assert [p.name for p in versions.root(j).rglob("*.mp4")] == ["out.mp4"]
    assert (versions.root(j) / "history" / "v1" / "decision.json").exists(), "what made it stays to learn from"
    (j / "out.mp4").write_bytes(b"mail 4")
    assert versions.save(j, "x") == 4, "the numbers go on, a number is never used twice"


def test_nothing_goes_when_the_newest_video_is_missing(env):  # noqa: F811
    j = three(env)
    (versions.root(j) / "v3" / "out.mp4").unlink()
    assert versions.keep_newest(j, 3) == [] and versions.numbers(j) == [1, 2, 3]


def test_on_her_laptop_one_file_stays_and_only_the_apps_own_files_go(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token="T", finished_dir=str(tmp_path / "V")))

    def server(title, n, data):
        r = Resp(data=data)
        r.headers = {"Content-Length": str(len(data))}
        api._videos = make(tmp_path, {"/v1/videos/J1": Resp(body={**BABY, "title": title, "shown": n,
                                                                  "versions": [{"n": k} for k in range(1, 3)][:max(n, api_max[0])]}),
                                      f"/v1/videos/J1/v/{n}/download": r})
        api._videos._post = lambda path, body: {"deleted": [1]}

    api_max = [1]
    server("STARI NASLOV", 1, b"one")
    first = api.video_download("J1", 1)
    folder = tmp_path / "V" / first["folder"]
    (folder / "moja biljeska.txt").write_text("x")
    api_max = [2]
    server("NOVI NASLOV", 2, b"two2")
    (tmp_path / "cache").mkdir(exist_ok=True)
    old = api._videos.cache / "J1_v1.mp4"
    old.parent.mkdir(exist_ok=True)
    old.write_bytes(b"x")
    got = api.video_download("J1", 2)
    assert got["deleted"] == [1] and not old.exists()
    assert sorted(p.name for p in folder.iterdir()) == ["Novi naslov.mp4", "moja biljeska.txt"]


def test_an_unreachable_server_never_spoils_her_download(tmp_path):
    v = make(tmp_path, {})

    def down(*a):
        raise videos.VideosError("x")
    v._post = down
    assert v.keep("J", 2) == []


# ---------------------------------------------------------------- clips from the laptop, a free comment at a second

def mp4(p: Path, seconds: int = 5) -> Path:
    import struct
    mvhd = struct.pack(">I4sIIIII", 28, b"mvhd", 0, 0, 0, 1000, seconds * 1000) + b"\0" * 80
    mvhd = struct.pack(">I", len(mvhd)) + mvhd[4:]
    p.write_bytes(struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd)
    return p


def test_videos_from_the_laptop_go_the_same_way_as_the_camera_and_are_never_wiped(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token="T"))
    assert api.get_start()["camera"] is False
    a, b = mp4(tmp_path / "VID_1.mp4"), mp4(tmp_path / "drugi.MOV")
    r = api.take_clips([str(a), str(b), str(a)])
    assert r["ok"] and r["start"]["camera"] and len(r["start"]["clips"]) == 2, "the same file twice is one clip"
    assert api._cam_clips == [], "the wipe works on _cam_clips: files from her laptop are never there"
    (tmp_path / "x.txt").write_text("x")
    bad = api.take_clips([str(tmp_path / "x.txt")])
    assert not bad["ok"] and bad["error"] and len(bad["start"]["clips"]) == 2


def test_a_comment_at_a_second_goes_to_hermes_with_the_second_and_the_words(env):  # noqa: F811
    from pipeline import review
    r = changes.submit(env["job"], env["con"], 1, [{"kind": "comment", "t": 10.5, "text": "prikaži sliku bebe"}])
    assert r["how"] == "hermes"
    line = [x for x in review.task_lines(env["job"], 2) if "[comment]" in x][0]
    assert "0:10" in line and "Čak" in line and "prikaži sliku bebe" in line


def test_the_window_gets_videos_over_http_with_ranges_and_nothing_else(tmp_path, monkeypatch):
    """The window's page is http, so a file:// address stays an empty frame on Windows (22 Dec 2026)."""
    import requests
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token="T"))
    api._videos = make(tmp_path, {"/v1/videos/J1": Resp(body={**BABY, "shown": 1, "versions": [{"n": 1}]}),
                                  "/v1/videos": Resp(body={"videos": [{"id": "J1", "version": 1}]}),
                                  "/v1/videos/J1/v/1/cover": Resp(data=b"png"),
                                  "/v1/videos/J1/v/1/video": Resp(data=b"0123456789")})
    src, cover = api.video_open("J1")["src"], api.videos_list()["videos"][0]["cover"]
    assert src.startswith("http://127.0.0.1:") and cover.startswith("http://127.0.0.1:")
    whole = requests.get(src)
    assert whole.content == b"0123456789" and whole.headers["Content-Type"] == "video/mp4"
    part = requests.get(src, headers={"Range": "bytes=4-6"})
    assert part.status_code == 206 and part.content == b"456" and part.headers["Content-Range"] == "bytes 4-6/10"
    assert requests.get(src, headers={"Range": "bytes=-2"}).content == b"89"
    assert requests.get(src, headers={"Range": "bytes=50-"}).status_code == 416
    (tmp_path / "client.toml").write_text("secret")
    base = src.rsplit("/", 1)[0]
    for bad in (base + "/..%2Fclient.toml", src.rsplit("/", 2)[0] + "/wrong/" + src.rsplit("/", 1)[1], base + "/"):
        assert requests.get(bad).status_code == 404
