"""Brisanje snimaka sa kamere, i to samo onih koje smo poslali.

Briše se tek kad server ima svaki bajt, jer njegova potvrda imenuje svaku datoteku
hashom koji je laptop izračunao. Briše se samo ono što smo poslali i to po imenu i
veličini, pa ako se datoteka u međuvremenu promijenila, ostaje na kartici.
"""
import logging

log = logging.getLogger(__name__)


def sent(clips) -> list:
    """Every file we promised the server for these clips: the clips and their sidecars."""
    out = []
    for c in clips:
        out.append(c.path)
        out.extend(c.sidecars)
    return out


def wipe(clips) -> tuple[int, list[str]]:
    """Returns (deleted, problems). Never raises: a card that cannot be written must not fail the job."""
    deleted, problems = 0, []
    for c in clips:
        for p in [c.path, *c.sidecars]:
            try:
                if not p.exists():
                    continue
                if p == c.path and p.stat().st_size != c.size:
                    problems.append(f"{p.name} is not the file we sent, left alone")
                    continue
                p.unlink()
                deleted += 1
            except OSError as e:
                problems.append(f"{p.name}: {e}")
    log.info("camera wipe: %d deleted, %d problems", deleted, len(problems))
    for m in problems:
        log.warning("camera wipe: %s", m)
    return deleted, problems
