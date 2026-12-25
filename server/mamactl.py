"""mamactl (ARCHITECTURE section 12). Run: python server/mamactl.py <command>.

`mamactl --help` lists everything. What Jure needs by hand: status, show, retry, release, mode, delete, health."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import signal
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# This machine's Hermes runtime puts its own site-packages on PYTHONPATH; those copies (rpds, PIL)
# shadow the server venv's and break jsonschema. Drop them before importing the pipeline.
sys.path[:] = [p for p in sys.path if not ("hermes" in p.lower() and "site-packages" in p.lower())]

from pipeline import config, db  # noqa: E402



def tell(cfg: dict, text: str) -> bool:
    """One message to Jure (Telegram, else mail, else it waits) that never stops the command that sends it."""
    from pipeline import notify
    return notify.tell(config.data_dir(cfg), cfg, text)


def review_base(cfg: dict) -> str:
    """Where the review page answers: REVIEW_BASE_URL, else the inbox address."""
    from pipeline import review
    return review.base(cfg)



def _watch_code(every: int = 60) -> threading.Thread:
    """The inbox serves the routes it loaded at start. After a pull the mail's review link answered {"detail":"Not
    Found"} because the process had been up since the morning. Watch the files it loaded and exit cleanly when one
    changes, so the autostart loop starts the new code instead of nobody noticing."""
    server = Path(__file__).resolve().parent
    watched = [p for d in ("inbox", "pipeline") for p in (server / d).glob("*.py") if p.exists()]
    stamps = {p: p.stat().st_mtime for p in watched}

    def loop() -> None:
        while True:
            time.sleep(every)
            for path, stamp in stamps.items():
                if path.exists() and path.stat().st_mtime != stamp:
                    print(f"kod se promijenio ({path.name}), gasim se da petlja učita novi", flush=True)
                    os.kill(os.getpid(), signal.SIGINT)
                    return

    thread = threading.Thread(target=loop, name="code-watch", daemon=True)
    thread.start()
    return thread


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="mamactl")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="build machine only: start the inbox in the foreground (the worker follows in Block 3.1)")
    d = sub.add_parser("device", help="device tokens")
    d.add_argument("action", choices=["add"])
    d.add_argument("name")
    d.add_argument("--client-toml", help="write server_url and the token straight into this client.toml (the token is not printed)")
    d.add_argument("--server-url", default="http://127.0.0.1:8787")
    dv = sub.add_parser("devices", help="every device with its last report: version, waiting packages, free disk (Block 5.4)")
    dv.add_argument("--log", action="store_true", help="also print the last log lines each device sent")
    cl = sub.add_parser("client", help="mom's app: publish an exe or take the newest GitHub release (Block 5.4)")
    cl.add_argument("action", choices=["publish", "sync", "status"])
    cl.add_argument("exe", nargs="?", type=Path, help="publish: the MamaUploader.exe to publish")
    cl.add_argument("--version", default="", help="publish: its version, as in client/mama_uploader/__init__.py")
    j = sub.add_parser("jobs", help="list jobs")
    j.add_argument("--last", type=int, default=20)
    r = sub.add_parser("run", help="run one stage of a job (prepare, analyze, candidates, hermes)")
    r.add_argument("job")
    r.add_argument("--stage", choices=["prepare", "analyze", "candidates", "hermes", "render"])
    s = sub.add_parser("status", help="one job: state and the files it has; without a job: every job at a glance")
    s.add_argument("job", nargs="?")
    w = sub.add_parser("worker", help="advance every received job as far as it can go (Block 3.1)")
    w.add_argument("--once", action="store_true", help="one pass and exit instead of looping")
    sb = sub.add_parser("submit", help="run the gate on a job and mail the video (Block 3.2)")
    sb.add_argument("job")
    sh = sub.add_parser("show", help="one job: state, reason, stage history, gate reasons and the end of Hermes' log")
    sh.add_argument("job")
    sp = sub.add_parser("split", help="a held series: say which clips are which part, for example \"1,2 3 4\"")
    sp.add_argument("job")
    sp.add_argument("parts", help="clip numbers as `mamactl show` lists them: commas inside a part, a space between parts")
    md = sub.add_parser("mode", help="shadow: finished videos go to Jure first; auto: straight to mom. Without a word: which one it is")
    md.add_argument("to", nargs="?", choices=["shadow", "auto"])
    rs = sub.add_parser("resend", help="mail the newest version of a finished video again")
    rs.add_argument("job")
    rs.add_argument("--to", choices=["jure", "mom"], default="jure")
    av = sub.add_parser("approve", help="a held job whose video Jure watched and likes: keep it as a version, show it to mom, mail it")
    av.add_argument("job")
    sub.add_parser("test-llm", help="one question to the model on Nebius, with text and with a picture")
    rt = sub.add_parser("retry", help="run a held or failed job again; outputs from that stage on are moved to retry_<time>/")
    rt.add_argument("job")
    rt.add_argument("--from", dest="from_stage", choices=["prepare", "analyze", "candidates", "hermes"])
    eq = sub.add_parser("enqueue", help="make a job out of a folder of clips, as if the window had uploaded them")
    eq.add_argument("folder")
    eq.add_argument("--kind", default="single")
    eq.add_argument("--name", default="")
    eq.add_argument("--script", action="append", default=[], help="repeatable, mom's own words")
    eq.add_argument("--parts", type=int, default=1, help="series: how many videos")
    eq.add_argument("--move", action="store_true", help="move the clips instead of copying them")
    e2 = sub.add_parser("e2e", help="one folder of clips all the way to a sent video (Blocks 3.5, 6.2)")
    e2.add_argument("folder")
    e2.add_argument("--kind", default="single")
    e2.add_argument("--script", action="append", default=[])
    sub.add_parser("check", help="is this server ready? Uses every part once (model, Hermes, mail, graphics, services) and says it in one line each")
    st = sub.add_parser("selftest", help="mamactl e2e on SELFTEST_DIR, else on the first good recording retention kept; exit 3 when there is none (Block 4.2)")
    st.add_argument("--send", action="store_true", help="the result to Jure on Telegram")
    co = sub.add_parser("correction", help="the notebook of corrections: list, add, rule or drop one (D22)")
    co.add_argument("action", choices=["list", "add", "rule", "drop"])
    co.add_argument("what", nargs="?", default="", help="add: the text; rule and drop: its number")
    co.add_argument("--note", default="", help="rule: the pull request it became; drop: why not")
    co.add_argument("--all", action="store_true", help="list: closed ones too")
    hd = sub.add_parser("hold", help="stop a job and keep it for Jure, with one Croatian sentence")
    hd.add_argument("job")
    hd.add_argument("reason")
    tm = sub.add_parser("test-mail", help="send one plain mail so an app password can be checked before a real job")
    tm.add_argument("--to", default="")
    tm.add_argument("--attach", type=Path, help="also attach this mp4, to prove the largest video goes through (FACTS M2)")
    rp = sub.add_parser("report", help="per stage timings for one job or for all jobs")
    rp.add_argument("job", nargs="?")
    sub.add_parser("test-telegram", help="prove the Telegram bot sends Jure a notice")
    sub.add_parser("review-link", help="one time link (10 min) that logs this browser into the review page (D16)")
    rl = sub.add_parser("release", help="shadow mode: let mom see this finished video in her app (D24)")
    rl.add_argument("job")
    vs = sub.add_parser("versions", help="the versions of one job and the comments that made them (D16)")
    vs.add_argument("job")
    mt = sub.add_parser("maintenance", help="what the server does every night: old clips and layers, stopped videos, old logs, the newest "
                                            "version of mom's program, silent laptops, the disk (D20); changes things only with --apply")
    mt.add_argument("--apply", action="store_true", help="really delete; without it nothing changes")
    mt.add_argument("--on", default="", metavar="2027-01-30", help="what would go on that day; only to look, never with --apply")
    dl = sub.add_parser("delete", help="delete one video for good: its clips, its versions, its line in Moji videi")
    dl.add_argument("job")
    dl.add_argument("--da", action="store_true", help="yes, really; without it the command only says what would go")
    sub.add_parser("idle", help="exit 0 when no video is being made (the night update asks this first)")
    bk = sub.add_parser("backup", help="the small files a new server needs (laptop tokens, what was learned) into one zip")
    bk.add_argument("file", type=Path)
    re_ = sub.add_parser("restore", help="put such a zip onto a new, empty server")
    re_.add_argument("file", type=Path)
    hl = sub.add_parser("health", help="free disk, disk health, battery, jobs and versions; --send: to Jure, with the backup by mail (weekly timer)")
    hl.add_argument("--send", action="store_true")
    nt = sub.add_parser("notify", help="send Jure one Telegram line (used by server/deploy/update.sh)")
    nt.add_argument("text")
    mt.add_argument("--days", type=int, default=None, help="days after done (default RAW_RETENTION_DAYS from the .env, else 7)")
    args = ap.parse_args(argv)

    cfg = config.load()
    data = config.data_dir(cfg)
    if args.cmd == "test-mail":
        from pipeline import gate
        to = args.to or cfg.get("MAIL_JURE") or cfg.get("MAIL_MOM")
        try:
            who = gate.send_message(cfg, "mama-pipeline: probni mail", "Ovo je probni mail iz mama-pipeline.\n", to,
                                    attachment=args.attach)
        except (RuntimeError, OSError) as exc:   # OSError covers every smtplib error and a refused connection
            print(f"test-mail nije poslan: {type(exc).__name__}: {exc}")
            raise SystemExit(2)
        print(f"test-mail poslan na {who}" + (f" s privitkom {args.attach.stat().st_size / 1e6:.1f} MB" if args.attach else ""))
    if args.cmd == "test-telegram":
        from pipeline.notify import job_notice, telegram
        try:
            ok = telegram(cfg, "mama-pipeline: probna Telegram obavijest")
        except Exception as exc:
            print(f"test-telegram nije poslan: {type(exc).__name__}")     # the error's own text carries the bot token
            raise SystemExit(2)
        if not ok:
            print("test-telegram nije poslan: TELEGRAM_BOT_TOKEN i TELEGRAM_CHAT_ID nisu postavljeni")
            raise SystemExit(2)
        print("test-telegram poslan")
    if args.cmd == "dev":
        import uvicorn
        from inbox.app import create_app
        host, port = cfg.get("INBOX_BIND", "127.0.0.1"), int(cfg.get("INBOX_PORT", "8787"))
        print(f"inbox on http://{host}:{port}  data: {data}  env: {config.env_path()}")
        _watch_code()  # a running inbox must not outlive the code it loaded: the review link answered Not Found
        uvicorn.run(create_app(data), host=host, port=port, log_level="info", access_log=False)     # login codes stand in the addresses
        return
    con = db.connect(data)
    if args.cmd == "review-link":
        from pipeline import review
        print(f"{review_base(cfg)}/review/login?code={review.new_code(con)}")
        print("Otvori u pregledniku na laptopu ili mobitelu s Tailscaleom; link vrijedi 10 minuta i samo jednom.")
        return
    if args.cmd == "maintenance":
        from pipeline import housekeeping, retention
        days = int(cfg.get("RAW_RETENTION_DAYS") or retention.DAYS) if args.days is None else args.days
        if days < 1:
            raise SystemExit("--days mora biti barem 1")
        when = None
        if args.on:
            if args.apply:
                raise SystemExit("--on samo pokazuje što bi se obrisalo, bez --apply")
            when = dt.datetime.fromisoformat(args.on + "T03:30:00+00:00")
        print("\n".join(housekeeping.night(data, con, cfg, apply=args.apply, now=when, days=days)))
        return
    if args.cmd == "delete":
        from pipeline import lock, retention, stages
        job = stages.open_job(data, args.job)
        row = db.get_job(con, job.name) or {}
        begun = [r["id"] for r in con.execute("SELECT id, state FROM jobs WHERE id=? OR package_id=?", (job.name, job.name))
                 if r["state"] in stages.ACTIVE and r["state"] != "received"]
        if begun and lock.held(data):       # the worker would go on for an hour, into a folder that is gone
            print(f"{', '.join(begun)}: upravo se radi na njemu. Kad stane, probaj opet. Ako ne može čekati:\n"
                  f"sudo systemctl stop mama-worker, pa mamactl delete {job.name} --da, pa sudo systemctl start mama-worker")
            raise SystemExit(4)
        size = sum(p.stat().st_size for p in job.rglob("*") if p.is_file()) / 1e6
        if not args.da:
            print(f"obrisalo bi se: {job.name} {row.get('title') or ''} ({row.get('state')}, {size:.0f} MB), zauvijek i s njezinog popisa.\n"
                  f"Ako to želiš: mamactl delete {job.name} --da")
            raise SystemExit(2)
        retention.remove(data, con, job.name)
        print(f"{job.name}: obrisano, {size:.0f} MB")
        return
    if args.cmd == "check":
        from pipeline import doctor
        said = doctor.run(data, con, cfg)
        bad = sum(mark == doctor.BAD for mark, _ in said)
        print(f"\nNije spreman. Popravi redove s [!!] ({bad})." if bad else "\nServer je spreman.")
        raise SystemExit(1 if bad else 0)
    if args.cmd == "idle":
        from pipeline import stages
        busy = con.execute(f"SELECT id FROM jobs WHERE state IN ({','.join('?' * len(stages.ACTIVE))}) AND (next_try_at IS NULL OR next_try_at<=?)",
                           (*stages.ACTIVE, db.now())).fetchall()
        print("radi se: " + ", ".join(r["id"] for r in busy) if busy else "slobodan")
        raise SystemExit(4 if busy else 0)       # 4, not 1: update.sh tells a busy server from a broken one
    if args.cmd in ("backup", "restore"):
        from pipeline import housekeeping
        try:
            if args.cmd == "backup":
                print(f"spremljeno: {housekeeping.backup(data, args.file)}")
            else:
                print("vraćeno: " + ", ".join(housekeeping.restore(data, args.file)))
        except (RuntimeError, OSError) as exc:
            raise SystemExit(str(exc))
        return
    if args.cmd == "health":
        from pipeline import gate, housekeeping
        text = housekeeping.health_text(data, con, Path(__file__).resolve().parents[1])
        print(text)
        if args.send:
            import tempfile
            sent = tell(cfg, text)
            try:        # the only thing on this disk that nothing else could bring back
                with tempfile.TemporaryDirectory() as tmp:
                    z = housekeeping.backup(data, Path(tmp) / f"mama-server-{dt.date.today()}.zip")
                    gate.send_message(cfg, f"mama-pipeline: kopija servera {dt.date.today():%d.%m.%Y.}",
                                      "Ako se server pokvari, na novom ju vrati s: mamactl restore OVA_DATOTEKA.zip\n", cfg.get("MAIL_JURE", ""), attachment=z)
            except (RuntimeError, OSError) as exc:
                print(f"kopija nije poslana: {exc}")
            raise SystemExit(0 if sent else 2)
        return
    if args.cmd == "correction":
        from pipeline import corrections
        try:
            if args.action == "add":
                print("zapisano: " + corrections.line(corrections.add(data, args.what)))
            elif args.action in ("rule", "drop"):
                c = corrections.close(data, int(args.what), {"rule": "rule", "drop": "dropped"}[args.action], args.note)
                print(f"{c['id']}: {c['status']} {c['note']}".rstrip())
            else:
                items = corrections.load(data, None if args.all else "open")
                for c in items:
                    print(corrections.line(c) + (f"  [{c['status']}] {c['note']}" if args.all else ""))
                if not items:
                    print("nema otvorenih ispravaka")
        except ValueError as exc:
            print(exc)
            raise SystemExit(2)
        return
    if args.cmd == "selftest":
        from pipeline import stages
        folder = (cfg.get("SELFTEST_DIR") or "").strip() or str(data / "selftest")
        if not Path(folder).is_dir():
            # Nothing to say to Jure: the first good video of hers leaves its clips there by itself (retention._sample)
            print(f"samotest preskočen: još nema snimke za probu ({folder})")
            raise SystemExit(3)
        try:
            report = stages.e2e(data, con, Path(folder))
        except (RuntimeError, OSError) as exc:
            report = {"state": "failed", "hold_reason": str(exc), "seconds": 0}
        ok = report["state"] == "done"
        text = (f"mama-pipeline samotest: {'PROŠAO' if ok else 'PAO'} za {report['seconds'] / 60:.0f} min"
                + ("" if ok else f". {report['hold_reason'][:300]}"))
        print(text)
        if args.send:
            tell(cfg, text)
        raise SystemExit(0 if ok else 1)
    if args.cmd == "notify":
        print("poslano" if tell(cfg, args.text) else "nije poslano")
        return
    if args.cmd == "release":
        from pipeline import stages, versions
        job = stages.open_job(data, args.job)
        if not versions.latest(job):
            raise SystemExit(f"{job.name}: još nema gotove verzije")
        versions.release(job)
        print(f"{job.name}: mama ga sad vidi u Mojim videima")
        return
    if args.cmd == "mode":
        if args.to:
            data.mkdir(parents=True, exist_ok=True)
            (data / "mode").write_text(args.to + "\n", encoding="utf-8")
        now = config.mode(cfg)
        print(f"način rada: {now} ({'gotov video ide mami' if now == 'auto' else 'gotov video prvo gleda Jure'})")
        return
    if args.cmd == "test-llm":
        import tempfile
        from PIL import Image
        from pipeline import llm, vision
        try:
            d = llm.ask('Which word is misspelled: "crjeva" or "crijeva"? JSON: {"word": "..."}', cfg, lambda d: d["word"].lower())
            print(f"tekst: radi, odgovor {d['word']}")
            with tempfile.TemporaryDirectory() as tmp:
                Image.new("RGB", (64, 64), "red").save(Path(tmp) / "red.png")
                d = vision.answer(Path(tmp) / "red.png", "Is this picture red?", cfg)
            print(f"slika: radi, odgovor {d['answer']}")
        except RuntimeError as exc:
            print(f"model ne odgovara: {exc}")
            raise SystemExit(1)
        return
    if args.cmd == "split":
        from pipeline import series, stages
        job = stages.open_job(data, args.job)
        if not series.is_package(job) or series.children(con, job.name):
            raise SystemExit(f"{job.name}: ovo nije serijal koji čeka podjelu")
        try:
            print("dijelovi: " + ", ".join(stages.split_as(job, con, series.by_hand(job, args.parts))))
        except series.CannotSplit as exc:
            raise SystemExit(str(exc))
        return
    if args.cmd in ("resend", "approve"):
        from pipeline import gate, stages, versions
        from pipeline.notify import transition
        job = stages.open_job(data, args.job)
        state = (db.get_job(con, job.name) or {}).get("state")
        if args.cmd == "approve":
            if state != "held" or not (job / "out.mp4").exists():
                raise SystemExit(f"{job.name}: odobriti se može samo zadržan posao koji ima složen video (stanje: {state})")
            versions.save(job, "Jure je odobrio zadržan video", by="jure")
            versions.release(job)
        elif not versions.latest(job):
            raise SystemExit(f"{job.name}: još nema gotove verzije")
        cur = json.loads((versions.root(job) / f"v{versions.latest(job)}" / "config.json").read_text(encoding="utf-8"))
        mom = args.cmd == "approve" or args.to == "mom"
        try:
            to = gate.mail(job, cur, cfg, con, to=(cfg.get("MAIL_MOM") if mom else "") or cfg.get("MAIL_JURE", ""))
        except (RuntimeError, OSError) as exc:
            if args.cmd == "approve":
                transition(con, job.name, "checked", title=cur.get("title"), hold_reason=f"mail nije poslan: {exc}"[:500])
                print(f"{job.name}: mama ga vidi u aplikaciji, ali mail nije poslan: {exc}")
                return
            raise SystemExit(f"mail nije poslan: {exc}")
        if state in ("held", "checked"):
            transition(con, job.name, "done", title=cur.get("title"), hold_reason=None)
        print(f"{job.name}: poslano na {to}")
        return
    if args.cmd == "versions":
        from pipeline import review, stages, versions
        job = stages.open_job(data, args.job)
        for n in versions.numbers(job):
            m = versions.meta(job, n)
            print(f"v{n}  {m.get('created', '')[:16]}  {m.get('duration') or '?'} s  {m.get('note', '')}")
        for c in review.open_items(job):
            print(f"  otvoreno: v{c['version']} {review.clock(c['t'])} {c['text']}")
        print(f"  stranica: {review_base(cfg)}/review/{job.name}")
        return
    if args.cmd == "report":
        last_job = None
        for row in db.stage_history(con, args.job):
            if row["job_id"] != last_job:
                last_job = row["job_id"]
                job = db.get_job(con, row["job_id"]) or {}
                print(f"\n{row['job_id']}  {job.get('state', '')}  {job.get('title') or ''}")
            status = "ok" if row["ok"] else "FAIL"
            print(f"  {row['stage']:10} {row['duration_ms'] / 60000:6.1f} min  {status}  {row.get('error') or ''}")
        return
    if args.cmd == "device":
        if args.client_toml:
            token, p = db.add_device(con, args.name), Path(args.client_toml)
            p.write_text(f'server_url = "{args.server_url}"\ndevice_token = "{token}"\ndev_mode = false\n', encoding="utf-8")
            print(f"device {args.name}: token written to {p.resolve()} (server {args.server_url})")
        else:
            from pipeline import clients
            code = clients.invite(con, args.name)
            url, ip = review_base(cfg), f"http://{cfg.get('INBOX_BIND', '127.0.0.1')}:{cfg.get('INBOX_PORT', '8787')}"
            print(f"{args.name}: na tom laptopu (Tailscale mora biti spojen) desni klik na Start, pa Terminal ili Windows PowerShell.\n"
                  f"Upiši ovaj red i pritisni Enter:\n\n    irm {url}/novi/{code} | iex\n\n"
                  f"Vrijedi {clients.INVITE_HOURS} sata." + (f" Ako javi da ne nalazi adresu, umjesto {url} upiši {ip}" if url != ip else ""))
    elif args.cmd == "devices":
        from pipeline import clients
        quiet = {d["name"] for d in clients.silent(con)}
        for d in clients.devices(con):
            if not d["reported_at"]:
                print(f"{d['name']:16} nikad se nije javio (dodan {(d['created_at'] or '')[:16]})")
                continue
            line = (f"{d['name']:16} javio se {d['reported_at'][:16]}  verzija {d.get('client_version') or '?'}"
                    f"  čeka {d.get('pending', '?')}  slobodno {d.get('free_gb', '?')} GB  njezine snimke {d.get('raw_gb', '?')} GB")
            if d.get("update"):
                line += f"  update: {d['update']}"
            if d["name"] in quiet:
                line += "  ŠUTI VIŠE OD 7 DANA"
            print(line)
            for x in d.get("problems") or []:
                print(f"{'':18}ne može poslati: {x}")
            if args.log:
                for ln in d.get("log_tail") or []:
                    print(f"    {ln}")
    elif args.cmd == "client":
        from pipeline import clients
        if args.action == "publish":
            if not args.exe or not args.version:
                print("mamactl client publish <MamaUploader.exe> --version 0.2.0")
                raise SystemExit(2)
            info = clients.publish(data, args.exe, args.version)
            print(f"objavljeno: {info['version']} ({info['size'] / 1e6:.1f} MB, sha256 {info['sha256'][:12]})")
        elif args.action == "sync":
            try:
                info = clients.sync(data, cfg.get("GITHUB_TOKEN") or None)
            except Exception as exc:  # noqa: BLE001 - network or GitHub: say it, keep the published one
                print(f"client sync nije uspio: {type(exc).__name__}: {exc}")
                raise SystemExit(2)
            cur = clients.latest(data)
            print(f"objavljeno: {info['version']} iz {info['source']}" if info
                  else f"nema novije verzije; objavljena je {cur['version'] if cur else 'nijedna'}")
        else:
            cur = clients.latest(data)
            print(json.dumps(cur, ensure_ascii=False, indent=1) if cur else "nijedna verzija nije objavljena")
    elif args.cmd == "jobs":
        for jrow in db.jobs(con, args.last):
            print(json.dumps(jrow, ensure_ascii=False))
    elif args.cmd == "show":
        from pipeline import stages
        job = stages.open_job(data, args.job)
        row = db.get_job(con, job.name) or {}
        print(f"posao {job.name}\n  stanje: {row.get('state')}  pokušaji: {row.get('attempts') or 0}")
        if row.get("title"):
            print(f"  naslov: {row['title']}")
        if row.get("hold_reason"):
            print(f"  razlog: {row['hold_reason']}")
        for r in db.stage_history(con, job.name):
            print(f"  {r['stage']:10} {r['duration_ms'] / 60000:6.1f} min  {'ok' if r['ok'] else 'PAO'}  {r.get('error') or ''}"[:200])
        reasons = job / "work" / "gate_reasons.json"
        if reasons.exists():
            print("  gate:", "; ".join(json.loads(reasons.read_text(encoding="utf-8"))) or "prošao")
        log = job / "work" / "hermes.log"
        if log.exists():
            print("  kraj hermes.log:")
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]:
                print("    " + line)
        from pipeline import series
        if series.is_package(job):
            for c in series.children(con, job.name):
                print(f"  dio {c['video_index']}: {c['id']}  {c['state']}  {c.get('title') or ''}")
            if (job / "work" / "clips.json").exists() and (job / "work" / "tr.json").exists():
                print("  " + series.found(series.clips_said(job)).replace("; ", "\n  "))
        print(f"  dalje: mamactl retry {job.name} [--from prepare|analyze|candidates|hermes]")
    elif args.cmd == "retry":
        from pipeline import stages
        job = stages.open_job(data, args.job)
        if (db.get_job(con, job.name) or {}).get("state") == "done":
            print(f"{job.name}: već je poslan, retry bi poslao drugi mail; ništa nije promijenjeno")
            raise SystemExit(2)
        stage, moved = stages.retry(job, con, args.from_stage)
        print(f"{job.name}: ponovno od faze {stage}; maknuto u retry_*: {', '.join(moved) or 'ništa'}")
    elif args.cmd == "e2e":
        from pipeline import stages
        report = stages.e2e(data, con, Path(args.folder), kind=args.kind, scripts=args.script)
        raise SystemExit(0 if report["state"] == "done" else 1)
    elif args.cmd == "enqueue":
        from pipeline import stages
        stages.enqueue(data, con, Path(args.folder), kind=args.kind, name=args.name,
                       scripts=args.script, move=args.move, parts=args.parts)
    elif args.cmd in ("run", "status", "worker"):
        from pipeline import stages
        if args.cmd == "status":
            if not args.job:
                rows = con.execute("SELECT id, state, mode, title, hold_reason, created_at FROM jobs "
                                   "ORDER BY created_at DESC").fetchall()
                if not rows:
                    print("nema poslova")
                    return
                print(f"{'posao':26} {'stanje':11} {'video':3} {'cover':5} {'odluka':6} {'gotovo':6}  naslov / razlog")
                for r in rows:
                    job = data / "jobs" / r["id"]
                    mark = lambda rel: "da" if (job / rel).exists() else "ne"
                    note = r["title"] or (r["hold_reason"] or "")[:60]
                    print(f"{r['id'][:26]:26} {r['state'] or '':11} {mark('src.mp4'):3} {mark('work/first_frame.png'):5} "
                          f"{mark('decision.json'):6} {mark('out.mp4'):6}  {note}")
                return
            job = stages.open_job(data, args.job)
            row = db.get_job(con, job.name) or {}
            print(f"job {job.name}  state {row.get('state')}")
            for rel in ("src.mp4", "task.md", "decision.json", "config.json", "out.mp4",
                        "work/tr.json", "work/regions.json", "work/candidates.png",
                        "work/first_frame.png", "work/preview.png"):
                p = job / rel
                print(f"  {'yes' if p.exists() else 'no ':3} {rel}" + (f"  {p.stat().st_size / 1e6:.1f} MB" if p.exists() and p.is_file() else ""))
            return
        if args.cmd == "run":
            job = stages.open_job(data, args.job)
            stages.run_stage(args.stage or "prepare", job, con)
            print(f"{job.name}: done {args.stage or 'prepare'}")
            return
        stages.worker(data, con, once=args.once)
    elif args.cmd in ("submit", "hold"):
        from pipeline import gate, stages
        job = stages.open_job(data, args.job)
        from pipeline.notify import transition
        if args.cmd == "hold":
            transition(con, job.name, "held", hold_reason=args.reason)
            print(f"{job.name}: held, {args.reason}")
            return
        from pipeline import send
        code, _reasons = send.submit(job, con)
        if code:
            raise SystemExit(code)


if __name__ == "__main__":
    main()
