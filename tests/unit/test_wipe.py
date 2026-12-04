"""Brisanje kartice poslije potvrde: samo ono što smo poslali, i samo ako je datoteka još ista.

The wipe is the one step that destroys her material, so it is tested on its own:
only the files named in the package, only when the size still matches what we hashed.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "client"))

from mama_uploader import wipe  # noqa: E402


def clip(p: Path, size: int, sidecars=()):
    return SimpleNamespace(path=p, size=size, sidecars=list(sidecars))


def test_wipes_only_what_we_sent(tmp_path):
    a = tmp_path / "DJI_0001.MP4"
    a.write_bytes(b"x" * 10)
    lrv = tmp_path / "DJI_0001.LRV"
    lrv.write_bytes(b"y" * 4)
    foreign = tmp_path / "DJI_0002.MP4"
    foreign.write_bytes(b"z" * 10)

    deleted, problems = wipe.wipe([clip(a, 10, [lrv])])

    assert deleted == 2 and not problems
    assert not a.exists() and not lrv.exists()
    assert foreign.exists(), "a clip she did not send must stay on the card"


def test_leaves_a_file_that_changed_since_the_scan(tmp_path):
    a = tmp_path / "DJI_0001.MP4"
    a.write_bytes(b"x" * 99)

    deleted, problems = wipe.wipe([clip(a, 10)])

    assert deleted == 0 and problems and a.exists()


def test_a_missing_file_is_not_a_failure(tmp_path):
    deleted, problems = wipe.wipe([clip(tmp_path / "gone.MP4", 10)])

    assert deleted == 0 and not problems


def test_the_page_dicts_never_crash_the_wipe(tmp_path):
    """3 Dec: the window passed its dicts and the wipe raised after a good upload."""
    a = tmp_path / "DJI_0001.MP4"
    a.write_bytes(b"x" * 10)
    deleted, problems = wipe.wipe([{"name": a.name, "size": 10, "path": str(a)}])
    assert deleted == 0 and problems and a.exists()


def test_already_sent_needs_the_same_hash(tmp_path):
    import hashlib
    a = tmp_path / "DJI_0001.MP4"
    a.write_bytes(b"x" * 10)
    digest = hashlib.sha256(b"x" * 10).hexdigest()
    c = SimpleNamespace(path=a, size=10, sidecars=[], name=a.name)
    assert wipe.already_sent([c], {a.name: (10, digest)}) == [c]
    assert wipe.already_sent([c], {a.name: (10, "0" * 64)}) == []
    assert wipe.already_sent([c], {a.name: (11, digest)}) == []
