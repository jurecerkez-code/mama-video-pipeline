"""The review page (decision D16), served by the inbox and so reachable only over Tailscale.

    GET  /review/login?code=...        one time code from `mamactl review-link`, swapped for a cookie
    GET  /review                       recent jobs
    GET  /review/{job}                 the page: player, versions, timeline with comments
    GET  /review/{job}/data            versions, words with their times, comments (JSON)
    GET  /review/{job}/v/{n}/video     version n's out.mp4 (byte ranges, so the player can seek)
    POST /review/{job}/comments        {"version": 1, "t": 23.4, "text": "..."}
    DELETE /review/{job}/comments/{id} take back an open comment
    POST /review/{job}/revise          send the open comments to Hermes as the next version
    POST /review/{job}/approve         {"stamp": ...}: the video the gate stopped is good after all: to mom
    POST /review/{job}/release         mom sees the newest good version; one the gate stopped after it is forgotten

A video the gate stopped is shown as version 0: Jure decides about it here, and nothing is kept of it until he does.

Every route except login needs the session cookie. The cookie is HttpOnly and SameSite=Strict, and changes
need a JSON body, so another site cannot post comments in Jure's name.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from pipeline import config, db, review, versions
from pipeline.notify import WORDS

PAGE = Path(__file__).resolve().parent / "review.html"
COOKIE = "mama_review"


def mount(app: FastAPI, con, data: Path) -> None:
    jobs_dir = data / "jobs"

    def guard(request: Request) -> None:
        if not review.session_ok(con, request.cookies.get(COOKIE)):
            raise HTTPException(401, "Prijava: na serveru pokreni mamactl review-link i otvori link")

    def job_dir(job_id: str) -> Path:
        if Path(job_id).name != job_id or not job_id:
            raise HTTPException(400, "bad job id")
        row = db.get_job(con, job_id)
        if not row:
            raise HTTPException(404, "nema tog posla")
        return jobs_dir / row["id"]

    async def body(request: Request) -> dict:
        if not request.headers.get("content-type", "").startswith("application/json"):
            raise HTTPException(415, "JSON only")
        return await request.json()

    @app.get("/review/login")
    def login(code: str = "", job: str = ""):
        token = review.redeem(con, code)
        if not token:
            return HTMLResponse(
                "<p>Ovaj link više ne vrijedi. Otvori zadnji mail o videu i klikni link u njemu, "
                "ili zamoli Jureta da ti pošalje novi.</p>", status_code=401)
        # A page that goes on by itself, not a redirect: a browser does not send a SameSite=Strict cookie along a redirect
        # that began in another site, so the link in Gmail always ended on "Prijava" (found 25 Dec 2026, tests/e2e).
        to = f"/review/{job}" if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", job) else "/review"
        r = HTMLResponse(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={to}"><a href="{to}">Otvori video</a>')
        r.set_cookie(COOKIE, token, max_age=review.SESSION_DAYS * 86400, httponly=True, samesite="strict")
        return r

    @app.get("/review")
    def index(request: Request):
        guard(request)
        rows = con.execute("SELECT id, state, title, created_at FROM jobs ORDER BY created_at DESC LIMIT 40").fetchall()
        items = []
        for r in rows:
            items.append(f'<li><a href="/review/{r["id"]}">{_esc(r["title"] or "Video od " + db.local(r["created_at"]))}</a>'
                         f' <span>{_esc(WORDS.get(r["state"], r["state"] or ""))} · {db.local(r["created_at"])}</span></li>')
        html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                "<title>Pregled</title><style>body{font:16px/1.5 system-ui;background:#f5f1e8;color:#14231a;"
                "max-width:720px;margin:24px auto;padding:0 16px}li{margin:8px 0}span{color:#5f6c63}"
                "a{color:#173a28;font-weight:600}</style><h1>Videi</h1><ul>" + "".join(items) + "</ul>")
        return HTMLResponse(html)

    @app.get("/review/{job_id}")
    def page(job_id: str, request: Request):
        guard(request)
        job_dir(job_id)
        return HTMLResponse(PAGE.read_text(encoding="utf-8"))

    @app.get("/review/{job_id}/data")
    def data_of(job_id: str, request: Request):
        guard(request)
        job = job_dir(job_id)
        row = db.get_job(con, job.name) or {}
        if not versions.numbers(job) and (job / "out.mp4").exists() and row.get("state") in ("done", "checked"):
            versions.save(job, "video iz vremena prije stranice za pregled")  # jobs finished before D16
        out = []
        for n in versions.numbers(job):
            d = versions.root(job) / f"v{n}"
            out.append({**versions.meta(job, n), "words": _load(d / "captions.json", []),
                        "plan": _load(d / "plan.json", {})})
        there = versions.stopped(job, row.get("state"))
        if there and not there["n"]:
            out.append({"n": 0, "note": "zaustavila ga je provjera, mama ga ne vidi", "words": _load(job / "work" / "captions.json", []),
                        "plan": _load(job / "work" / "plan.json", {})})
        return JSONResponse({"job": job.name, "state": row.get("state"), "state_text": WORDS.get(row.get("state"), ""), "title": row.get("title") or _load(job / "config.json", {}).get("title"),
                             "hold_reason": row.get("hold_reason"), "versions": out, "good": versions.good(job), "stopped": there, "next": versions.latest(job) + 1,
                             "straight": row.get("mode") == "auto" == config.mode(config.load()),      # who gets the next one (gate.mail)
                             "comments": review.comments(job),
                             "for_mom": versions.for_mom(job, row.get("mode")),
                             "can_revise": row.get("state") in review.REVISABLE and (job / "src.mp4").exists()})

    @app.get("/review/{job_id}/v/{n}/video")
    def video(job_id: str, n: int, request: Request):
        guard(request)
        job = job_dir(job_id)
        p = versions.root(job) / f"v{n}" / "out.mp4" if n else job / "out.mp4"
        if not p.exists() or not n and not versions.stopped(job, (db.get_job(con, job.name) or {}).get("state")):
            raise HTTPException(404, "nema te verzije")
        # Version 0 is another video every time: a browser that kept it would show him the old one beside the new words
        return FileResponse(p, media_type="video/mp4", headers=None if n else {"Cache-Control": "no-store"})

    @app.post("/review/{job_id}/comments")
    async def comment(job_id: str, request: Request):
        guard(request)
        b = await body(request)
        job = job_dir(job_id)
        try:
            n, text = int(b.get("version", 0)), str(b.get("text", ""))
            if not n and text.strip() and versions.stopped(job, (db.get_job(con, job.name) or {}).get("state")):
                n = versions.save(job, "zaustavila ga je provjera", by="hermes", held=True)
            return review.add(job, n, float(b.get("t", 0)), text)
        except (ValueError, TypeError) as exc:
            raise HTTPException(400, str(exc))

    @app.delete("/review/{job_id}/comments/{cid}")
    def uncomment(job_id: str, cid: str, request: Request):
        guard(request)
        if not review.remove(job_dir(job_id), cid):
            raise HTTPException(404, "nema otvorenog komentara s tim brojem")
        return {"ok": True}

    @app.post("/review/{job_id}/release")
    async def release(job_id: str, request: Request):
        """Jure: "Pusti mami". From then on she sees this video in her app (D24)."""
        guard(request)
        await body(request)
        from starlette.concurrency import run_in_threadpool
        from pipeline import send
        try:
            return {"ok": True, "n": await run_in_threadpool(send.release, job_dir(job_id), con)}
        except ValueError as exc:
            raise HTTPException(409, str(exc))

    @app.post("/review/{job_id}/approve")
    async def approve(job_id: str, request: Request):
        guard(request)
        b = await body(request)
        from starlette.concurrency import run_in_threadpool
        from pipeline import send
        try:
            to = await run_in_threadpool(send.approve, job_dir(job_id), con, config.load(), b.get("stamp"))      # the mail takes a while
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        return {"ok": True, "to": to}

    @app.post("/review/{job_id}/revise")
    async def revise(job_id: str, request: Request):
        guard(request)
        await body(request)
        try:
            n = review.request_revision(job_dir(job_id), con)
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        return {"ok": True, "next_version": n}


def _load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
