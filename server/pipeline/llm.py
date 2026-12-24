"""Text questions to the pipeline's own model on Nebius (FACTS H15), answered as JSON. Only transcript and script text
is ever sent (AGENTS.md, Security). Pictures go through vision.py.

Used where a rule in code cannot decide and a whole Hermes session would be too much: which clips belong to which part of
a series (series.py) and a last reading of the captions (words.py)."""
from __future__ import annotations

import json
import re
import time

import requests

from .vision import MODEL


class ModelUnavailable(RuntimeError):
    """No key, or no valid answer after three tries."""


def ask(prompt: str, env: dict, valid=lambda d: True, tries: int = 3, wait: float = 4) -> dict:
    """The model's JSON object for this prompt. `valid` may raise ValueError with what is wrong; the model hears it once more."""
    key = env.get("NEBIUS_API_KEY")
    if not key:
        raise ModelUnavailable("NEBIUS_API_KEY nedostaje")
    base = (env.get("NEBIUS_BASE_URL") or "https://api.tokenfactory.nebius.com/v1/").rstrip("/")
    messages = [{"role": "user", "content": prompt + "\n\nReturn only one JSON object, nothing else."}]
    last = ""
    for attempt in range(tries):
        try:
            r = requests.post(base + "/chat/completions", headers={"Authorization": "Bearer " + key}, timeout=180,
                              json={"model": env.get("LLM_TEXT_MODEL") or MODEL, "messages": messages,
                                    "max_tokens": 8000, "temperature": 0})
            if r.status_code in (429, 500, 502, 503, 529):
                last = f"HTTP {r.status_code}"
                time.sleep(wait)
                continue
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"] or ""
        except (requests.RequestException, KeyError, IndexError, ValueError, TypeError) as exc:
            last = str(exc)[:200]
            time.sleep(wait if attempt < tries - 1 else 0)
            continue
        try:
            m = re.search(r"\{.*\}", text, re.S)
            d = json.loads(m.group(0) if m else text)
            if not isinstance(d, dict):
                raise ValueError("expected a JSON object")
            valid(d)
            return d
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            last = str(exc)[:200]
            messages = messages[:1] + [{"role": "assistant", "content": text[:4000]},
                                       {"role": "user", "content": f"That answer cannot be used: {last}. Answer again, only the JSON object."}]
    raise ModelUnavailable("model nije dao valjan odgovor: " + last)
