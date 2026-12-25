"""Device reports and the client update (Block 5.4, ARCHITECTURE section 3). Every route needs a device token.

    POST /v1/devices/report               version, waiting packages, free disk, Windows version, last log lines
    GET  /v1/client/latest                {"version", "sha256", "size"} of the published exe, or 404
    GET  /v1/client/download/{version}    the exe (byte ranges, so a dropped download can go on)
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse

from pipeline import clients, config, notify, review


def mount(app: FastAPI, con, data: Path, device: Callable[[str | None], str]) -> None:
    @app.post("/v1/devices/report")
    async def report(request: Request, later: BackgroundTasks, authorization: str | None = Header(None)):
        name = device(authorization)
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "JSON only")
        if not isinstance(body, dict):
            raise HTTPException(400, "JSON object only")
        if stuck := clients.store_report(con, name, body):      # a package that cannot go by itself: she sees nothing, so Jure hears it
            later.add_task(notify.tell, data, config.load(), f"mama-pipeline: laptop {name} ne može poslati snimke: {'; '.join(stuck)[:400]}")
        return {"ok": True}

    @app.get("/novi/{code}")
    def new_laptop(code: str):
        """`irm http://video-server:8787/novi/123456 | iex` on the new laptop (mamactl device add)."""
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(clients.installer(con, code, review.base(config.load())))

    @app.get("/v1/client/latest")
    def latest(authorization: str | None = Header(None)):
        device(authorization)
        info = clients.latest(data)
        if not info:
            raise HTTPException(404, "no client published yet")
        return {"version": info["version"], "sha256": info["sha256"], "size": info["size"]}

    @app.get("/v1/client/download/{version}")
    def download(version: str, authorization: str | None = Header(None)):
        device(authorization)
        try:
            p = clients.exe_path(data, version)
        except ValueError:
            raise HTTPException(400, "bad version")
        if not p:
            raise HTTPException(404, "no such client version")
        return FileResponse(p, media_type="application/octet-stream", filename="MamaUploader.exe")
