"""Mom's "Moji videi" in her app (Block 7.2, decision D23). Every route needs the device token her app already
sends with every upload, so she never logs in and never opens a link; the inbox listens only on Tailscale
(ARCHITECTURE section 10), so nothing here is on the open internet. A device sees only the videos it sent.

    GET  /v1/videos                         her videos, newest first
    GET  /v1/videos/{job}?n=                versions, the map of version n or the latest (pipeline/timeline.py), her changes
    GET  /v1/videos/{job}/v/{n}/video       version n's out.mp4 (her app keeps a copy and plays it from disk)
    GET  /v1/videos/{job}/v/{n}/download    version n in full quality (out_hd.mp4, E28), for "Preuzmi video"
    GET  /v1/videos/{job}/v/{n}/cover       version n's first frame
    POST /v1/videos/{job}/changes           {"version": n, "items": [...]}: pipeline/changes.submit
    POST /v1/videos/{job}/restore           {"version": n}: that version becomes the newest again
    POST /v1/videos/{job}/keep              {"version": n}: she downloaded the newest version, older ones go (D25)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from pipeline import changes, db, review, timeline, versions, words

LIST_MAX = 30
WORKING = ("received", "prepare", "prepared", "analyze", "analyzed", "candidates", "hermes", "render",
           "split", "gate", "needs_fix", "revise", "rerender")


# What she reads while a video is being made: (step, words). Four steps, so she sees that it moves (D24).
STEPS = {"received": 1, "prepare": 1, "prepared": 1, "analyze": 2, "analyzed": 2, "candidates": 2, "split": 2, "gate": 4,
         "hermes": 3, "revise": 3, "render": 4, "rerender": 4, "needs_fix": 4}
STEP_WORDS = {1: "Pripremam snimke", 2: "Slušam što govoriš", 3: "Biram rezove i naslov", 4: "Slažem video"}
WAITS = "Čeka na red"       # the server works on one video at a time


def status(state: str | None) -> str:
    """Three words she can read: gotov, radim, zadržan (Jure looks at it)."""
    if state in WORKING:
        return "radim"
    if state in ("held", "failed"):
        return "zadrzan"
    return "gotov"


def sentence(exc: Exception) -> str:
    """As she reads it on her screen: a capital letter and a full stop."""
    t = str(exc).strip()
    return t[:1].upper() + t[1:] + ("" if t.endswith((".", "!", "?")) else ".")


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

    def seen(job_id: str, authorization: str | None) -> Path:
        """Her own video, and only once she may see it."""
        job = own(job_id, authorization)
        if not shown(job, db.get_job(con, job_id)):
            raise HTTPException(404, "video još nije gotov")
        return job

    def cfg_of(job: Path, n: int) -> dict:
        try:
            return json.loads((versions.root(job) / f"v{n}" / "config.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def about(job: Path, c: dict) -> dict:
        """What the app needs to name the folder and the file: the kind, the series name and the part."""
        try:
            m = json.loads((job / "package" / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            m = {}
        if m.get("part"):
            return {"kind": "series", "name": m.get("name", ""), "part": [int(m["part"]), int(m["parts"])]}
        part = re.search(r"(\d+)\s*/\s*(\d+)", str(c.get("series") or ""))
        return {"kind": m.get("kind", "single"), "name": m.get("name", ""),
                "part": [int(part[1]), int(part[2])] if part else None}

    def shown(job: Path, row: dict | None) -> int:
        """The newest version she may see: none before Jure released it in shadow mode (D24)."""
        return versions.good(job) if versions.for_mom(job, (row or {}).get("mode")) else 0

    def meta(job: Path, n: int) -> dict:
        try:
            return json.loads((versions.root(job) / f"v{n}" / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    @app.get("/v1/videos")
    def videos(authorization: str | None = Header(None)):
        dev = device(authorization)
        rows = con.execute("SELECT j.id, j.state, j.mode, j.created_at FROM jobs j JOIN packages p ON p.id = j.package_id "
                           "WHERE p.device = ? AND j.state <> 'parts' ORDER BY j.created_at DESC LIMIT ?", (dev, LIST_MAX)).fetchall()
        out = []
        for r in rows:
            job = jobs / r["id"]
            n = shown(job, dict(r))
            st = status(r["state"])
            if not n and st == "gotov":
                st = "zadrzan"   # finished, waits for Jure
            c, m = (cfg_of(job, n), meta(job, n)) if n else ({}, {})
            a = about(job, c)
            step = STEPS.get(r["state"]) if st == "radim" else None
            words_ = STEP_WORDS.get(step, "")
            if r["state"] == "received" and any(x["state"] in WORKING[1:] for x in rows):
                step, words_ = None, WAITS
            out.append({"id": r["id"], "title": c.get("title", ""), "version": n, "status": st,
                        "name": a["name"], "part": a["part"],
                        "step": step, "step_text": words_,
                        "created": m.get("created") or r["created_at"], "duration": m.get("duration")})
        return {"videos": out}

    @app.get("/v1/videos/{job_id}")
    def video(job_id: str, n: int = 0, authorization: str | None = Header(None)):
        """n picks the version whose map is returned (an older one she looks at); 0 is the latest."""
        job = own(job_id, authorization)
        row = db.get_job(con, job_id) or {}
        last = shown(job, row)
        if not last:
            raise HTTPException(404, "video još nije gotov")
        hers = [k for k in versions.numbers(job) if not meta(job, k).get("held")]
        if n not in hers:
            n = last
        mine = [c for c in review.comments(job) if c.get("by") == "mama"]

        def note(k: int) -> str:
            """Her words for what made version k: her own changes when it came from them, else the version note."""
            made = [c.get("line") or c.get("text", "") for c in mine if c.get("into") == k]
            return "; ".join(made) if made else meta(job, k).get("note", "")

        vs = [{"n": k, "note": note(k), "created": meta(job, k).get("created", "")} for k in hers]
        return {"id": job_id, **about(job, cfg_of(job, last)), "title": cfg_of(job, last).get("title", ""), "status": status(row.get("state")),
                "versions": vs, "map": timeline.zones(job, n), "shown": n, "changes": mine,
                "can_change": row.get("state") in review.REVISABLE and (job / "src.mp4").exists(),
                "rounds_left": max(0, changes.MAX_ROUNDS_PER_DAY - changes.rounds_today(job))}

    @app.get("/v1/videos/{job_id}/v/{n}/video")
    def file(job_id: str, n: int, authorization: str | None = Header(None)):
        p = versions.root(seen(job_id, authorization)) / f"v{n}" / "out.mp4"
        if not p.exists():
            raise HTTPException(404, "nema te verzije")
        return FileResponse(p, media_type="video/mp4")

    @app.get("/v1/videos/{job_id}/v/{n}/download")
    def download(job_id: str, n: int, authorization: str | None = Header(None)):
        """The full quality file (E28) for "Preuzmi video"."""
        p = versions.best_file(seen(job_id, authorization), n)
        if not p.exists():
            raise HTTPException(404, "nema te verzije")
        return FileResponse(p, media_type="video/mp4")

    @app.get("/v1/videos/{job_id}/v/{n}/cover")
    def cover(job_id: str, n: int, authorization: str | None = Header(None)):
        p = versions.root(seen(job_id, authorization)) / f"v{n}" / "first_frame.png"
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

    def number(b: dict) -> int:
        try:
            return int(b.get("version", 0))
        except (ValueError, TypeError):
            raise HTTPException(400, "version must be a number")

    @app.post("/v1/videos/{job_id}/changes")
    async def post_changes(job_id: str, request: Request, authorization: str | None = Header(None)):
        job = seen(job_id, authorization)
        b = await body(request)
        items, n = b.get("items"), number(b)
        if not isinstance(items, list):
            raise HTTPException(400, "items must be a list")
        try:
            return changes.submit(job, con, n, items)
        except changes.ChangeError as exc:      # its text is for her. Anything else is a fault of ours: a 500 and the whole story in the journal
            raise HTTPException(409, sentence(exc))

    @app.post("/v1/videos/{job_id}/keep")
    async def post_keep(job_id: str, request: Request, authorization: str | None = Header(None)):
        """Her app calls this after the whole file is on her laptop. While a new version is being made nothing goes:
        that version is built from the one before it."""
        job = seen(job_id, authorization)
        b = await body(request)
        n = number(b)
        if (db.get_job(con, job_id) or {}).get("state") not in review.REVISABLE:
            return {"deleted": []}
        if n == versions.latest(job):        # her yes also covers the words Hermes confirmed in it
            versions.take(job, n)
            try:
                words.learn(data, json.loads((versions.root(job) / f"v{n}" / "decision.json").read_text(encoding="utf-8"))
                            .get("checked_words") or [])
            except (OSError, ValueError):
                pass
        return {"deleted": versions.keep_newest(job, n)}

    @app.post("/v1/videos/{job_id}/restore")
    async def post_restore(job_id: str, request: Request, later: BackgroundTasks, authorization: str | None = Header(None)):
        """The answer first, the mail after it: a mail of 25 MB took longer than her program waits, so she read that it did not
        work while version 3 was already there, and pressed again."""
        job = seen(job_id, authorization)
        b = await body(request)
        try:
            n = await run_in_threadpool(changes.restore, job, con, number(b))
        except changes.ChangeError as exc:
            raise HTTPException(409, sentence(exc))
        later.add_task(changes.mail_restored, job, con)
        return {"version": n}
