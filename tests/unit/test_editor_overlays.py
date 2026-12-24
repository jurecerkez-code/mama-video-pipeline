"""E13: the name tag and the booking card are drawn as transparent 1080x1920 layers in the approved places.
Pure PIL with the fonts shipped in server/editor/fonts, no ffmpeg needed."""
import importlib.util
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL.Image")
EDITOR = Path(__file__).resolve().parents[2] / "server" / "editor" / "mama_video.py"


def editor():
    spec = importlib.util.spec_from_file_location("mama_video_e13", EDITOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def box(path):
    im = PIL.open(path)
    assert im.size == (1080, 1920) and im.mode == "RGBA"
    return im.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox()


def test_name_tag_sits_lower_left_below_the_captions(tmp_path):
    mv = editor()
    mv.name_tag_png({}, tmp_path / "tag.png")
    x0, y0, x1, y1 = box(tmp_path / "tag.png")
    assert x0 >= 40 and x1 < 1080 * 0.75, "lower left, not across the frame"
    assert y0 > 1330 and y1 <= 1635, "below the captions (bottom about 1320) and inside the centre 4:5 area"


def test_booking_card_default_and_moved_up(tmp_path):
    mv = editor()
    mv.book_card_png({}, tmp_path / "card.png")
    x0, y0, x1, y1 = box(tmp_path / "card.png")
    assert y0 >= 1340 and y1 <= 1635 and abs((x0 + x1) / 2 - 540) < 5
    mv.book_card_png({"card_top": 450}, tmp_path / "top.png")
    _, y0, _, y1 = box(tmp_path / "top.png")
    assert 440 <= y0 and y1 < 760, "card_top 450 puts it under the banner"


def test_texts_are_the_approved_ones():
    mv = editor()
    assert mv.NAME_TAG == ["Ružica Čerkez", "mag. ing. prehrambene tehnologije", "nutricionistica, fitoterapeutkinja"]
    assert mv.BOOK_CARD == ["Konzultacije o prehrani", "NARUČI SE", "nutricentarzg.com"]


def test_the_hook_never_lies_on_her_chin():
    """E29. Burnout, 22 Dec: Hermes wrote 1045, her chin was at 1129. The baby video was right and stays."""
    mv = editor()
    assert mv.hook_below(1045, (335, 722, 293, 406), 1080, 1920) == 1138
    assert mv.hook_below(1280, (347, 858, 290, 395), 1080, 1920) == 1280
    assert mv.hook_below(860, (167, 361, 146, 203), 540, 960) == 1138, "a smaller source, the same picture"
    assert mv.hook_below(900, (300, 1000, 300, 420), 1080, 1920) == mv.HOOK_LOWEST


def test_the_series_label_never_lies_on_her_mouth(monkeypatch):
    """E40. First series Hermes edited, 24 Dec: the hook at 1170 was right, "PROBAVA 1/4" above it lay on her chin (1143)."""
    import numpy as np
    mv, box = editor(), (493, 750, 272, 393)

    class Det:
        def setInputSize(self, _): pass
        def detect(self, _): return 1, np.array([box], float)

    class Cv2:
        IMREAD_COLOR = 1
        imdecode = staticmethod(lambda *_: np.zeros((1920, 1080, 3), np.uint8))
    monkeypatch.setattr(mv, "get_cv2", lambda: Cv2)
    monkeypatch.setattr(mv, "yunet", lambda _: Det())
    monkeypatch.setattr(mv, "frame", lambda *_: b"x")
    tag = {"text": "PROBAVA 1/4", "x": 540, "y": 1060}
    cfg = {"src": "a", "start": 0, "series": "PROBAVA 1/4", "intro": {"y": 1170, "tags": [tag]}}
    mv.clear_chin(cfg)
    assert cfg["intro"]["y"] == 1241 and tag["y"] == 1153, "the label starts 10 px under her chin, the hook under the label"
    alone = {"src": "a", "start": 0, "intro": {"y": 1170, "tags": []}}
    mv.clear_chin(alone)
    assert alone["intro"]["y"] == 1170
