"""Upload API (ARCHITECTURE section 3). Resumable: HEAD tells the offset, PATCH appends the next chunk,
finalize hashes every file, answers with a receipt and hands the package to the pipeline as a job.

The handover point is DATA_DIR/jobs/<package_id>/package/ plus a `received` row in jobs: the worker (Block 3.1)
takes it from there and starts Hermes. Until then the job waits there.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import jsonschema
from fastapi import FastAPI, Header, HTTPException, Request, Response

from pipeline import config, db

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_SCHEMA = json.loads((ROOT / "contracts" / "manifest.schema.json").read_text(encoding="utf-8"))
VERSION = "0.1.0"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def signature_of(m: dict) -> tuple:
    """The content identity, independent of a new ULID from a resend: raw clips, scripts and attachments."""
    files = tuple(sorted((c["sha256"], c["size"]) for c in m["clips"]))
    attachments = tuple(sorted(a["sha256"] for a in m.get("attachments", [])))
    scripts = tuple(s.strip() for s in m.get("scripts", []))
    return files, attachments, scripts, m.get("kind")


def create_app(data_dir: Path | None = None, mode: str | None = None) -> FastAPI:
    cfg = config.load()
    data = data_dir or config.data_dir(cfg)
    pipeline_mode = mode or cfg.get("PIPELINE_MODE", "shadow")
    con = db.connect(data)
    inbox = data / "inbox"
    jobs_dir = data / "jobs"
    app = FastAPI(title="mama inbox", version=VERSION)

    def device(authorization: str | None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(401, "missing device token")
        name = db.device_for_token(con, authorization[7:].strip())
        if not name:
            raise HTTPException(401, "unknown device token")
        return name

    def room() -> None:
        """Decision D20: below MAMA_MIN_FREE_GB (5 GB) the server takes no new data; the app keeps the clips and
        sends them later. The daily maintenance and the disk guard make room again."""
        from pipeline import housekeeping
        if housekeeping.disk(data)["free_gb"] < housekeeping.min_free_gb(cfg):
            raise HTTPException(507, "server disk full")

    def manifest_of(pid: str) -> dict:
        row = con.execute("SELECT manifest_json FROM packages WHERE id=?", (pid,)).fetchone()
        if not row:
            raise HTTPException(404, "unknown package")
        return json.loads(row["manifest_json"])

    def expected(m: dict) -> dict[str, dict]:
        files = {c["name"]: c for c in m["clips"]}
        files.update({a["name"]: a for a in m.get("attachments", [])})
        return files

    def file_path(pid: str, name: str) -> Path:
        if Path(name).name != name or name in ("", ".", "..", "manifest.json", "receipt.json"):
            raise HTTPException(400, "bad file name")
        return inbox / pid / name

    @app.get("/v1/health")
    def health():
        return {"ok": True, "version": VERSION}

    @app.get("/v1/jobs/{pid}")
    def job_state(pid: str, authorization: str | None = Header(None)):
        """How far the job made from this package is; the window wipes the card only once it moved."""
        device(authorization)
        row = con.execute("SELECT id, state, hold_reason FROM jobs WHERE id=?", (pid,)).fetchone()
        if row is None:
            raise HTTPException(404, "no such job")
        return {"id": row["id"], "state": row["state"], "hold_reason": row["hold_reason"]}

    @app.post("/v1/packages")
    async def create_package(request: Request, authorization: str | None = Header(None)):
        dev = device(authorization)
        room()
        m = await request.json()
        try:
            jsonschema.validate(m, MANIFEST_SCHEMA)
        except jsonschema.ValidationError as e:
            raise HTTPException(400, f"manifest: {e.message}")
        pid = m["package_id"]
        if Path(pid).name != pid:
            raise HTTPException(400, "bad package id")
        old = con.execute("SELECT manifest_json FROM packages WHERE id=?", (pid,)).fetchone()
        if old:
            if json.loads(old["manifest_json"]) != m:
                raise HTTPException(409, "package id exists with a different manifest")
        else:
            (inbox / pid).mkdir(parents=True, exist_ok=True)
            (inbox / pid / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
            con.execute("INSERT INTO packages(id, device, manifest_json, received_at) VALUES(?,?,?,?)",
                        (pid, dev, json.dumps(m, ensure_ascii=False), db.now()))
            con.commit()
        return {"package_id": pid}

    @app.head("/v1/packages/{pid}/files/{name}")
    def offset(pid: str, name: str, authorization: str | None = Header(None)):
        device(authorization)
        if name not in expected(manifest_of(pid)):
            raise HTTPException(404, "file not in the manifest")
        p = file_path(pid, name)
        return Response(headers={"Upload-Offset": str(p.stat().st_size if p.exists() else 0)})

    @app.patch("/v1/packages/{pid}/files/{name}")
    async def append(pid: str, name: str, request: Request, authorization: str | None = Header(None),
                     upload_offset: int = Header(..., alias="Upload-Offset")):
        device(authorization)
        room()
        exp = expected(manifest_of(pid))
        if name not in exp:
            raise HTTPException(404, "file not in the manifest")
        p = file_path(pid, name)
        have = p.stat().st_size if p.exists() else 0
        if upload_offset != have:
            return Response(status_code=409, headers={"Upload-Offset": str(have)})
        body = await request.body()
        if have + len(body) > exp[name]["size"]:
            raise HTTPException(400, "more bytes than the manifest says")
        with open(p, "ab") as f:
            f.write(body)
        return Response(status_code=204, headers={"Upload-Offset": str(have + len(body))})

    @app.post("/v1/packages/{pid}/finalize")
    def finalize(pid: str, authorization: str | None = Header(None)):
        device(authorization)
        row = con.execute("SELECT receipt_json FROM packages WHERE id=?", (pid,)).fetchone()
        if row and row["receipt_json"]:
            return json.loads(row["receipt_json"])
        m = manifest_of(pid)
        receipt = {}
        for name, item in expected(m).items():
            p = file_path(pid, name)
            digest = sha256_file(p) if p.exists() and p.stat().st_size == item["size"] else None
            if digest != item["sha256"]:
                if p.exists() and digest is not None:
                    p.unlink()  # complete but wrong: the client sends it again from offset 0
                raise HTTPException(422, detail={"file": name})
            receipt[name] = digest
        result = {"package_id": pid, "files": receipt}
        signature = signature_of(m)
        for prev in con.execute("SELECT id, manifest_json FROM packages WHERE receipt_json IS NOT NULL AND id<>?", (pid,)):
            if signature == signature_of(json.loads(prev["manifest_json"])):
                result["duplicate_of"] = prev["id"]
                (inbox / pid / "receipt.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                con.execute("UPDATE packages SET finalized_at=?, receipt_json=? WHERE id=?",
                            (db.now(), json.dumps(result), pid))
                con.commit()
                return result
        # Handover: the package becomes a job folder the worker and Hermes take over (ARCHITECTURE sections 4 and 5)
        job_pkg = jobs_dir / pid / "package"
        job_pkg.mkdir(parents=True, exist_ok=True)
        for name in expected(m):
            dest = job_pkg / ("prilozi" if name in {a["name"] for a in m.get("attachments", [])} else ".") / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copy2(file_path(pid, name), dest)
        (job_pkg / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
        scripts = [s for s in m.get("scripts", []) if s]
        (job_pkg / "skripta.txt").write_text("\n\n".join(scripts), encoding="utf-8")
        (inbox / pid / "receipt.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        con.execute("UPDATE packages SET finalized_at=?, receipt_json=? WHERE id=?", (db.now(), json.dumps(result), pid))
        con.commit()
        db.add_job(con, pid, pipeline_mode)
        return result

    from inbox.review_routes import mount  # the review page (decision D16)
    mount(app, con, data)
    from inbox import client_routes  # device reports and the client update (Block 5.4)
    client_routes.mount(app, con, data, device)
    from inbox import videos_routes  # mom's "Moji videi" in her app (Block 7.2, decision D23)
    videos_routes.mount(app, con, data, device)
    return app
