"""Independent visual questions for the gate, not guided by Hermes' decision text."""
from __future__ import annotations

import base64
import io
import json
import re
import time
from pathlib import Path

import requests

MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"  # sees images on Nebius (FACTS H15)


class VisionUnavailable(RuntimeError):
    """The gate must hold a video rather than pretend an image was checked."""


class NoAnswer(VisionUnavailable):
    """The key is there and the model did not answer three times: wait and ask again, Hermes did nothing wrong."""


class KeyRefused(NoAnswer):
    """HTTP 401, 402 or 403: the wait goes on by itself, but Jure hears at once that the key or the account is the problem."""


def image_payload(path: Path) -> str:
    """One JPEG capped at 960 px: enough for face and overlay judgments, less repeated image context."""
    from PIL import Image      # here, so the inbox runs on a machine without Pillow
    im = Image.open(path).convert("RGB")
    im.thumbnail((960, 960))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def answer(path: Path, question: str, env: dict) -> dict:
    """Expect {"answer": "yes"|"no", "why": "..."} from the OpenAI-compatible Nebius endpoint."""
    key = env.get("NEBIUS_API_KEY")
    if not key:
        raise VisionUnavailable("NEBIUS_API_KEY nedostaje za slikovnu provjeru")
    body = {
        "model": env.get("LLM_VISION_MODEL") or env.get("LLM_TEXT_MODEL") or MODEL,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": question + ' Return only JSON {"answer": "yes" or "no", "why": "short reason"}.'},
            {"type": "image_url", "image_url": {"url": image_payload(path)}},
        ]}],
        "max_tokens": 4000,  # reasoning models think first (DeepSeek used 400 to 700 tokens on one frame); small limits truncate them

        "temperature": 0,
    }
    base = (env.get("NEBIUS_BASE_URL") or "https://api.tokenfactory.nebius.com/v1/").rstrip("/")
    last = None
    for attempt in range(3):
        try:
            r = requests.post(base + "/chat/completions", json=body,
                              headers={"Authorization": "Bearer " + key}, timeout=60)
            if r.status_code in (429, 500, 502, 503, 529):
                last = f"vision API HTTP {r.status_code}"
                if attempt == 0:
                    time.sleep(4)
                continue
            if r.status_code in (401, 402, 403):
                raise KeyRefused(f"Nebius odbija ključ ili račun (HTTP {r.status_code}); pogledaj stanje na tokenfactory.nebius.com")
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", text, re.S)
            parsed = json.loads(m.group(0) if m else text)
            if parsed.get("answer") not in ("yes", "no"):
                raise ValueError("expected yes or no")
            return parsed
        except (requests.RequestException, KeyError, IndexError, ValueError, TypeError,
                json.JSONDecodeError, AttributeError) as exc:
            last = str(exc)[:220]
            if attempt == 0:
                time.sleep(1)
    raise NoAnswer("slikovna provjera nije dobila valjan odgovor: " + str(last))
