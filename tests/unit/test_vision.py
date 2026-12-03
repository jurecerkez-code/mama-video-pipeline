"""Independent image checks: compact images, yes/no answers, and a hold instead of a silent skip."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
from pipeline import gate, vision  # noqa: E402


class Reply:
    def __init__(self, text):
        self.status_code = 200
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return {"choices": [{"message": {"content": self.text}}]}


def jpeg(tmp_path):
    from PIL import Image
    p = tmp_path / "frame.png"
    Image.new("RGB", (1080, 1920), "pink").save(p)
    return p


def test_valid_yes_no_json_and_small_image(monkeypatch, tmp_path):
    seen = {}

    def post(url, **kw):
        seen["body"] = kw["json"]
        return Reply('```json\n{"answer":"yes","why":"smiling"}\n```')

    monkeypatch.setattr(vision.requests, "post", post)
    result = vision.answer(jpeg(tmp_path), "Is she smiling?", {"NEBIUS_API_KEY": "test"})
    assert result["answer"] == "yes"
    content = seen["body"]["messages"][0]["content"]
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_no_key_is_a_hold_not_a_pass(tmp_path):
    with pytest.raises(vision.VisionUnavailable, match="NEBIUS_API_KEY"):
        vision.answer(jpeg(tmp_path), "anything", {})


def test_http_529_is_retried_then_reported(monkeypatch, tmp_path):
    class Busy:
        status_code = 529
        text = "busy"

    def post(*_a, **_kw):
        return Busy()

    monkeypatch.setattr(vision.requests, "post", post)
    monkeypatch.setattr(vision.time, "sleep", lambda _: None)
    with pytest.raises(vision.VisionUnavailable, match="529"):
        vision.answer(jpeg(tmp_path), "anything", {"NEBIUS_API_KEY": "test"})


def test_visual_gate_passes_good_answers_and_rejects_bad_cover(tmp_path, monkeypatch):
    for name in ("first_frame.png", "preview.png", "sheet_start.png", "sheet_end.png"):
        (tmp_path / "work").mkdir(exist_ok=True)
        from PIL import Image
        Image.new("RGB", (100, 100), "blue").save(tmp_path / "work" / name)
    replies = iter(({"answer": "yes", "why": "ok"}, {"answer": "no", "why": "clear"},
                    {"answer": "no", "why": "clear"}, {"answer": "no", "why": "still"}, {"answer": "no", "why": "still"}))
    monkeypatch.setattr(vision, "answer", lambda *_a, **_kw: next(replies))
    assert gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"}) == []

    monkeypatch.setattr(vision, "answer", lambda *_a, **_kw: {"answer": "no", "why": "no smile"})
    reasons = gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"})
    assert reasons and "cover" in reasons[0]
