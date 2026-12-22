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
