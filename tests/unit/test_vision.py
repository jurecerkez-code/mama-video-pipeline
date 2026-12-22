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
                    {"answer": "no", "why": "clear"}, {"answer": "no", "why": "still"}, {"answer": "no", "why": "still"},
                    {"answer": "no", "why": "stays"}))
    monkeypatch.setattr(vision, "answer", lambda *_a, **_kw: next(replies))
    assert gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"}) == []

    monkeypatch.setattr(vision, "answer", lambda *_a, **_kw: {"answer": "no", "why": "no smile"})
    reasons = gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"})
    assert reasons and "cover" in reasons[0]


def _frames(job: Path) -> None:
    from PIL import Image
    (job / "work").mkdir(exist_ok=True)
    for name in ("first_frame.png", "preview.png", "sheet_start.png", "sheet_end.png"):
        Image.new("RGB", (100, 100), "blue").save(job / "work" / name)


def test_walking_out_of_the_frame_at_the_end_is_a_reason(tmp_path, monkeypatch):
    _frames(tmp_path)

    def answer(_path, question, _env):
        if "walk" in question:
            return {"answer": "yes", "why": "she turns away and leaves"}
        return {"answer": "yes" if "pleasant" in question else "no", "why": "ok"}

    monkeypatch.setattr(vision, "answer", answer)
    reasons = gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"})
    assert len(reasons) == 1 and "odlazi iz kadra" in reasons[0]


def test_sheets_older_than_the_video_are_refused_before_any_question(tmp_path, monkeypatch):
    import os
    out = tmp_path / "out.mp4"
    out.write_bytes(b"video")
    _frames(tmp_path)
    now = out.stat().st_mtime
    os.utime(tmp_path / "work" / "sheet_start.png", (now + 5, now + 5))
    old = now - 3600
    os.utime(tmp_path / "work" / "sheet_end.png", (old, old))
    asked = []
    monkeypatch.setattr(vision, "answer", lambda *a, **_kw: asked.append(a) or {"answer": "no", "why": "x"})
    monkeypatch.setattr(gate.subprocess, "run", lambda *_a, **_kw: None)
    reasons = gate.visual_reasons(tmp_path, {"NEBIUS_API_KEY": "test"})
    assert reasons == ["work/sheet_end.png je stariji od out.mp4: provjera bi gledala sirovu snimku, ne video"]
    assert asked == []


def test_the_vision_model_defaults_to_the_editing_model(monkeypatch, tmp_path):
    seen = {}

    def post(url, **kw):
        seen["model"] = kw["json"]["model"]
        return Reply('{"answer":"no","why":"clear"}')

    monkeypatch.setattr(vision.requests, "post", post)
    vision.answer(jpeg(tmp_path), "q", {"NEBIUS_API_KEY": "t", "LLM_TEXT_MODEL": "deepseek-ai/DeepSeek-V4.1-Flash-1017"})
    assert seen["model"] == "deepseek-ai/DeepSeek-V4.1-Flash-1017"
    vision.answer(jpeg(tmp_path), "q", {"NEBIUS_API_KEY": "t"})
    assert seen["model"] == vision.MODEL == "deepseek-ai/DeepSeek-V4.1-Flash-1017"


def test_a_title_change_is_not_judged_on_pictures_that_already_passed(tmp_path, monkeypatch):
    """22 Dec: the gate passed the baby video, her app changed only the title, and the model refused the same card frame."""
    import json
    _frames(tmp_path)
    plan = {"segments": [{"src_s": 1, "src_e": 9, "out_s": 0, "out_e": 8}], "card": 6.0}
    cfg = {"src": "src.mp4", "title": "NOVI"}
    v1 = tmp_path / "versions" / "v1"
    v1.mkdir(parents=True)
    (v1 / "plan.json").write_text(json.dumps(plan))
    (v1 / "config.json").write_text(json.dumps({**cfg, "title": "STARI"}))
    (tmp_path / "work" / "plan.json").write_text(json.dumps(plan))
    asked = []
    monkeypatch.setattr(vision, "answer", lambda p, q, _e: asked.append(Path(p).name) or {"answer": "no", "why": "x"})
    assert gate.visual_reasons(tmp_path, {}, cfg) == [] and asked == ["cover.png"], "only the new title is looked at"
    asked.clear()
    (tmp_path / "work" / "plan.json").write_text(json.dumps({**plan, "card": 7.0}))
    gate.visual_reasons(tmp_path, {}, cfg)
    assert len(asked) == 6, "another cut or card: everything is looked at again"
