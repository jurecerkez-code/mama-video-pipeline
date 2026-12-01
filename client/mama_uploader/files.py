"""Files mom attaches to a text field: dropped or chosen (decision D13). Only .docx and .txt."""
from __future__ import annotations

from pathlib import Path

ALLOWED = (".docx", ".txt")
MAX_BYTES = 20_000_000  # same limit as manifest.schema.json attachments.size
DIALOG_FILTER = ("Word ili tekst (*.docx;*.txt)",)
UNREADABLE = "Ovu datoteku ne mogu pročitati. Dodaj Word datoteku ili zalijepi tekst."


def check(path: str | Path) -> dict:
    """Return {name, path, size} for a usable file, or {name, error} with the text mom sees."""
    p = Path(path)
    name = p.name
    if p.suffix.lower() not in ALLOWED or not p.is_file():
        return {"name": name, "error": UNREADABLE}
    size = p.stat().st_size
    if size == 0 or size > MAX_BYTES:
        return {"name": name, "error": UNREADABLE}
    return {"name": name, "path": str(p), "size": size}
