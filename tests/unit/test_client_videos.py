"""Block 7.2, decision D23, mom's side: "Moji videi" in her app. No pywebview and no server needed.

Tested as she uses it: the list and one video come from the server with her token, a video is copied once and
played from disk, a broken download leaves nothing half written, the cache stays small, her desktop shortcut
reaches the running app, a new version opens the window once, and both themes are readable (WCAG AA)."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))

from mama_uploader import config, ui, videos  # noqa: E402

CSS = (ROOT / "client/ui/app.css").read_text(encoding="utf-8")


class Resp:
    def __init__(self, status=200, body=None, data=b""):
        self.status_code, self.ok, self._body, self._data = status, status < 400, body, data

    def json(self):
        return self._body

    def iter_content(self, n):
        if isinstance(self._data, Exception):
            yield b"half"
            raise self._data
        yield self._data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Session:
    """Stands in for requests.Session: answers by path and remembers what was asked."""

    def __init__(self, routes):
        self.routes, self.headers, self.calls = routes, {}, []

    def get(self, url, **kw):
        self.calls.append(("GET", url, kw.get("params")))
        r = self.routes.get(url.split("http://srv")[1])
        if isinstance(r, Exception):
            raise r
        return r or Resp(404)

    def post(self, url, json=None, **kw):
        self.calls.append(("POST", url, json))
        return self.routes.get("POST " + url.split("http://srv")[1]) or Resp(404)


def make(tmp_path, routes):
    v = videos.Videos("http://srv/", "TOKEN", tmp_path / "cache")
    v.s = Session(routes)
    return v


def test_the_list_and_one_video_use_her_token_and_ask_for_the_version_shown(tmp_path):
    v = videos.Videos("http://srv", "TOKEN", tmp_path)
    assert v.s.headers["Authorization"] == "Bearer TOKEN"
    v = make(tmp_path, {"/v1/videos": Resp(body={"videos": [{"id": "J"}]}), "/v1/videos/J": Resp(body={"id": "J"})})
    assert v.list() == [{"id": "J"}]
    assert v.get("J", 2) == {"id": "J"} and v.s.calls[-1][2] == {"n": 2}


def test_a_video_is_copied_once_and_played_from_disk(tmp_path):
    v = make(tmp_path, {"/v1/videos/J/v/1/video": Resp(data=b"mp4 bytes")})
    p = v.local_video("J", 1)
    assert p.read_bytes() == b"mp4 bytes" and p.parent == tmp_path / "cache"
    v.local_video("J", 1)
    assert len([c for c in v.s.calls if c[1].endswith("/video")]) == 1, "the second open is from disk"


def test_a_broken_download_leaves_no_half_video_and_says_so_in_croatian(tmp_path):
    import requests
    v = make(tmp_path, {"/v1/videos/J/v/1/video": Resp(data=requests.ConnectionError("cut"))})
    with pytest.raises(videos.VideosError, match="prekinuta"):
        v.local_video("J", 1)
    v.clean()
    assert list((tmp_path / "cache").iterdir()) == []


def test_the_server_away_or_saying_no_gives_her_a_sentence_not_a_traceback(tmp_path):
    import requests
    v = make(tmp_path, {"/v1/videos": requests.ConnectionError("no route"),
                        "POST /v1/videos/J/changes": Resp(409, {"detail": "upiši novi naslov"})})
    with pytest.raises(videos.VideosError, match="Server se ne javlja"):
        v.list()
    with pytest.raises(videos.VideosError, match="upiši novi naslov"):
        v.send_changes("J", 1, [{"kind": "title"}])


def test_the_cache_keeps_only_the_last_videos(tmp_path):
    import os
    v = make(tmp_path, {})
    v.cache.mkdir()
    for i in range(videos.CACHE_KEEP + 3):
        p = v.cache / f"J{i}_v1.mp4"
        p.write_bytes(b"x")
        (v.cache / f"J{i}_v1.png").write_bytes(b"x")
        os.utime(p, (1000 + i, 1000 + i))
    v.clean()
    left = sorted(p.name for p in v.cache.glob("*.mp4"))
    assert len(left) == videos.CACHE_KEEP and "J0_v1.mp4" not in left and (v.cache / "J0_v1.png").exists(), "the list still shows its cover"
    for i in range(videos.COVERS_KEEP):
        (v.cache / f"N{i}_v1.png").write_bytes(b"x")
    v.clean()
    assert len(list(v.cache.glob("*.png"))) == videos.COVERS_KEEP, "covers used to stay for ever"


def test_her_desktop_shortcut_reaches_the_running_app_once(tmp_path):
    assert videos.take_signal(tmp_path) is False
    videos.leave_signal(tmp_path)
    assert videos.take_signal(tmp_path) is True and videos.take_signal(tmp_path) is False


def test_a_new_version_opens_the_window_once_and_installing_does_not_pop_up_old_ones(tmp_path):
    old = [{"id": "A", "version": 2, "status": "gotov"}]
    assert videos.new_versions(tmp_path, old) == [], "first run only remembers"
    assert videos.new_versions(tmp_path, old) == []
    working = [{"id": "A", "version": 2, "status": "radim"}, {"id": "B", "version": 1, "status": "zadrzan"}]
    assert videos.new_versions(tmp_path, working) == [], "a held or unfinished video is not announced"
    mailing = [{"id": "A", "version": 3, "status": "radim"}, {"id": "B", "version": 1, "status": "zadrzan"}]
    assert videos.new_versions(tmp_path, mailing) == [], "saved on the server, its mail still going out"
    done = [{"id": "A", "version": 3, "status": "gotov"}, {"id": "B", "version": 1, "status": "gotov"}]
    assert [v["id"] for v in videos.new_versions(tmp_path, done)] == ["A", "B"], "looked at too early, or while Jure had it: she still has to hear it"
    assert videos.new_versions(tmp_path, done) == []


def test_a_laptop_without_a_token_hides_moji_videi_and_the_theme_is_remembered(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token=""))
    assert api.get_start()["videos"] is False and api.videos_list()["ok"] is False
    assert api.get_start()["theme"] == "auto"
    api.set_theme("dark")
    assert ui.theme_get() == "dark" and ui.Api([], True, config.Config()).get_start()["theme"] == "dark"
    ui.theme_set("purple")
    assert ui.theme_get() == "auto"


def test_moji_videi_never_switches_screens_under_a_send_or_her_clips(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], True, config.Config(device_token="T"))
    seen = []

    class Window:
        def show(self):
            seen.append("show")

        def evaluate_js(self, code):
            pass

    api._window = Window()
    monkeypatch.setattr(api, "_to_front", lambda: seen.append("front"))
    monkeypatch.setattr(api, "_show", lambda fill: seen.append("videos"))
    api.open_videos([{"id": "A"}])
    assert seen == ["videos"]
    seen.clear(); api._clips = [{"time": "14:32"}]
    api.open_videos([{"id": "A"}])
    assert seen == [], "a new version found by the poll does not cover her clips"
    api.open_by_her()
    assert seen == ["show", "front"], "her own click brings the window forward, on her clips"
    seen.clear(); api._sending = True
    api.open_videos([{"id": "A"}])
    assert seen == []
    api.open_by_her()
    assert seen == ["show", "front"], "her click during a send shows the send again"


def test_her_icon_opens_the_window_at_any_time(tmp_path, monkeypatch):
    """Without the camera her videos, with the camera its clips (also after she closed the window on them), and a
    window that is already open is never moved to another screen."""
    from mama_uploader import detect
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    api = ui.Api([], False, config.Config(device_token="T"))
    calls = []
    api._window = type("W", (), {"show": lambda s: calls.append("front")})()
    monkeypatch.setattr(api, "_to_front", lambda: None)
    monkeypatch.setattr(api, "open_videos", lambda fresh=None: calls.append("videos"))
    monkeypatch.setattr(api, "camera_found", lambda clips: calls.append(("camera", clips)))
    api._cameras = type("C", (), {"cameras": {}})()
    api.open_by_her()
    api._cameras.cameras = {Path("E:/"): object()}
    monkeypatch.setattr(detect, "find_camera", lambda root, dev: type("Cam", (), {"clips": ["a"]})())
    api.open_by_her()
    api._visible = True
    api.open_by_her()
    assert calls == ["videos", ("camera", ["a"]), "front"]
    assert not api.idle(), "an update never restarts the app while she looks at it"


@pytest.mark.parametrize("args, first, asks", [([], True, True), ([], False, True), (["--videos"], False, True),
                                               (["--background"], True, False), (["--background"], False, False)])
def test_a_click_asks_for_the_window_and_windows_own_start_does_not(tmp_path, monkeypatch, args, first, asks):
    from mama_uploader import __main__ as m, single
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    monkeypatch.setattr(single, "first_instance", lambda *a: first)
    monkeypatch.setattr(videos, "nobody_takes_it", lambda d: False)       # the copy that runs is well
    ran = []
    monkeypatch.setattr(ui, "run", lambda **k: ran.append(k))
    monkeypatch.setattr("sys.argv", ["mama_uploader", *args])
    m.main()
    assert videos.take_signal(tmp_path) is asks and bool(ran) is first


def test_her_click_puts_right_a_program_that_stands_still(tmp_path, monkeypatch):
    """FACTS W11: a frozen program keeps its lock, so before 25 Dec only a restart of the laptop helped, and nobody would have told her."""
    from mama_uploader import __main__ as m, single
    monkeypatch.setattr(config, "app_dir", lambda: tmp_path)
    done, ran = [], []
    monkeypatch.setattr(single, "first_instance", lambda *a: "ended" in done)
    monkeypatch.setattr(single, "end_the_others", lambda: done.append("ended"))
    monkeypatch.setattr(videos, "FROZEN_AFTER_S", 0.1)
    monkeypatch.setattr(videos.nobody_takes_it, "__defaults__", (0.1,))
    monkeypatch.setattr(ui, "run", lambda **k: ran.append(k))
    monkeypatch.setattr("sys.argv", ["mama_uploader"])
    m.main()
    assert done == ["ended"] and len(ran) == 1 and videos.take_signal(tmp_path), "the new one opens the window she asked for"


@pytest.mark.parametrize("screen, window", [((1536, 824), (1320, 800)), ((1366, 728), (1320, 704)),
                                            ((1920, 1040), (1320, 900)), ((1280, 680), (1240, 679)), ((960, 600), (960, 600))])
def test_the_window_uses_her_screen_and_never_leaves_it(screen, window):
    assert ui.window_size(*screen) == window


# ---------------------------------------------------------------- the two themes are readable

def tokens(selector: str) -> dict:
    block = re.search(re.escape(selector) + r"\s*\{(.*?)\}", CSS, re.S).group(1)
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))


def lum(h: str) -> float:
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a: str, b: str) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("theme", [":root", ':root[data-theme="dark"]'])
def test_text_meets_wcag_aa_in_light_and_soft_dark(theme):
    t = {**tokens(":root"), **tokens(theme)}
    for fg, bg in (("ink", "paper"), ("ink", "surface"), ("ink", "paper-2"), ("ink", "paper-3"),
                   ("ink-2", "paper"), ("ink-2", "surface"), ("ink-2", "paper-2"),
                   ("accent-ink", "accent"), ("danger", "paper"), ("danger", "surface"), ("accent", "surface")):
        assert ratio(t[fg], t[bg]) >= 4.5, f"{theme} {fg} on {bg}: {ratio(t[fg], t[bg]):.2f}"
    for z in ("z-title", "z-graphic", "z-image", "z-card", "z-mark"):   # coloured zones on the track: 3:1 (WCAG 1.4.11)
        assert ratio(t[z], t["paper-2"]) >= 3.0, f"{theme} {z} on the track"


def test_soft_dark_is_never_pure_black_or_pure_white():
    t = tokens(':root[data-theme="dark"]')
    assert all(lum(t[k]) > lum("#0d0d0d") for k in ("paper", "paper-2", "surface"))
    assert lum(t["ink"]) < lum("#f7f7f7"), "off white text glares less on a dark ground"
