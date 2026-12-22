"""Mom's "Moji videi" in her app (Block 7.2, decision D23). Every route needs the device token her app already
sends with every upload, so she never logs in and never opens a link; the inbox listens only on Tailscale
(ARCHITECTURE section 10), so nothing here is on the open internet. A device sees only the videos it sent.

    GET  /v1/videos                         her videos, newest first
    GET  /v1/videos/{job}?n=                versions, the map of version n or the latest (pipeline/timeline.py), her changes
    GET  /v1/videos/{job}/v/{n}/video       version n's out.mp4 (her app keeps a copy and plays it from disk)
    GET  /v1/videos/{job}/v/{n}/cover       version n's first frame
    POST /v1/videos/{job}/changes           {"version": n, "items": [...]}: pipeline/changes.submit
    POST /v1/videos/{job}/restore           {"version": n}: that version becomes the newest again
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse

from pipeline import changes, db, review, timeline, versions

LIST_MAX = 30
WORKING = ("received", "prepare", "prepared", "analyze", "analyzed", "candidates", "hermes", "render",
           "needs_fix", "revise", "rerender")


def status(state: str | None) -> str:
    """Three words she can read: gotov, radim, zadržan (Jure looks at it)."""
    if state in WORKING:
        return "radim"
    if state in ("held", "failed"):
        return "zadrzan"
    return "gotov"


def mount(app: FastAPI, con, data: Path, device: Callable[[str | None], str]) -> None:
    jobs = data / "jobs"

    def own(job_id: str, authorization: str | None) -> Path:
        dev = device(authorization)
        if Path(job_id).name != job_id:
            raise HTTPException(400, "bad job id")
        row = con.execute("SELECT p.device FROM jobs j JOIN packages p ON p.id = j.package_id WHERE j.id=?",
                          (job_id,)).fetchone()
        if row is None or row["device"] != dev or not (jobs / job_id).is_dir():
            raise HTTPException(404, "nema tog videa")
        return jobs / job_id

    def cfg_of(job: Path, n: int) -> dict:
        try:
            return json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def meta(job: Path, n: int) -> dict:
        try:
            return json.loads((versions.root(job) / f"v{n}" / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    @app.get("/v1/videos")
    def videos(authorization: str | None = Header(None)):
        dev = device(authorization)
        rows = con.execute("SELECT j.id, j.state, j.created_at FROM jobs j JOIN packages p ON p.id = j.package_id "
                           "WHERE p.device = ? ORDER BY j.created_at DESC LIMIT ?", (dev, LIST_MAX)).fetchall()
        out = []
        for r in rows:
            job = jobs / r["id"]
            n = versions.latest(job)
            if not n:
                continue  # never finished: nothing to watch yet
            c, m = cfg_of(job, n), meta(job, n)
            out.append({"id": r["id"], "title": c.get("title", ""), "version": n, "status": status(r["state"]),
                        "created": m.get("created") or r["created_at"], "duration": m.get("duration")})
        return {"videos": out}

    @app.get("/v1/videos/{job_id}")
    def video(job_id: str, n: int = 0, authorization: str | None = Header(None)):
        """n picks the version whose map is returned (an older one she looks at); 0 is the latest."""
        job = own(job_id, authorization)
        last = versions.latest(job)
        if not last:
            raise HTTPException(404, "video još nije gotov")
        if n not in versions.numbers(job):
            n = last
        row = db.get_job(con, job_id) or {}
        mine = [c for c in review.comments(job) if c.get("by") == "mama"]

        def note(k: int) -> str:
            """Her words for what made version k: her own changes when it came from them, else the version note."""
            made = [c.get("line") or c.get("text", "") for c in mine if c.get("into") == k]
            return "; ".join(made) if made else meta(job, k).get("note", "")

        vs = [{"n": k, "note": note(k), "created": meta(job, k).get("created", "")} for k in versions.numbers(job)]
        return {"id": job_id, "title": cfg_of(job, last).get("title", ""), "status": status(row.get("state")),
                "versions": vs, "map": timeline.zones(job, n), "shown": n, "changes": mine,
                "can_change": row.get("state") in review.REVISABLE and (job / "src.mp4").exists(),
                "rounds_left": max(0, changes.MAX_ROUNDS_PER_DAY - changes.rounds_today(job))}

    @app.get("/v1/videos/{job_id}/v/{n}/video")
    def file(job_id: str, n: int, authorization: str | None = Header(None)):
        p = versions.root(own(job_id, authorization)) / f"v{n}" / "out.mp4"
        if not p.exists():
            raise HTTPException(404, "nema te verzije")
        return FileResponse(p, media_type="video/mp4")

    @app.get("/v1/videos/{job_id}/v/{n}/cover")
    def cover(job_id: str, n: int, authorization: str | None = Header(None)):
        p = versions.root(own(job_id, authorization)) / f"v{n}" / "first_frame.png"
        if not p.exists():
            raise HTTPException(404, "nema naslovnice")
        return FileResponse(p, media_type="image/png")

    async def body(request: Request) -> dict:
        try:
            b = await request.json()
        except ValueError:
            raise HTTPException(400, "JSON only")
        if not isinstance(b, dict):
            raise HTTPException(400, "JSON object only")
        return b

    @app.post("/v1/videos/{job_id}/changes")
    async def post_changes(job_id: str, request: Request, authorization: str | None = Header(None)):
        job = own(job_id, authorization)
        b = await body(request)
        items = b.get("items")
        if not isinstance(items, list):
            raise HTTPException(400, "items must be a list")
        try:
            return changes.submit(job, con, int(b.get("version", 0)), items)
        except (changes.ChangeError, ValueError, TypeError) as exc:
            raise HTTPException(409, str(exc))

    @app.post("/v1/videos/{job_id}/restore")
    async def post_restore(job_id: str, request: Request, authorization: str | None = Header(None)):
        job = own(job_id, authorization)
        b = await body(request)
        try:
            return {"version": changes.restore(job, con, int(b.get("version", 0)))}
        except (changes.ChangeError, ValueError, TypeError) as exc:
            raise HTTPException(409, str(exc))
