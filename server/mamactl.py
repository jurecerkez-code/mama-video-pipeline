"""mamactl (ARCHITECTURE section 12). So far: dev, device add, devices, jobs. Run: python server/mamactl.py <command>."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import config, db  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="mamactl")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="build machine only: start the inbox in the foreground (the worker follows in Block 3.1)")
    d = sub.add_parser("device", help="device tokens")
    d.add_argument("action", choices=["add"])
    d.add_argument("name")
    d.add_argument("--client-toml", help="write server_url and the token straight into this client.toml (the token is not printed)")
    d.add_argument("--server-url", default="http://localhost:8787")
    sub.add_parser("devices", help="known devices")
    j = sub.add_parser("jobs", help="list jobs")
    j.add_argument("--last", type=int, default=20)
    args = ap.parse_args(argv)

    cfg = config.load()
    data = config.data_dir(cfg)
    if args.cmd == "dev":
        import uvicorn
        from inbox.app import create_app
        host, port = cfg.get("INBOX_BIND", "127.0.0.1"), int(cfg.get("INBOX_PORT", "8787"))
        print(f"inbox on http://{host}:{port}  data: {data}  env: {config.env_path()}")
        uvicorn.run(create_app(data), host=host, port=port, log_level="info")
        return
    con = db.connect(data)
    if args.cmd == "device":
        token = db.add_device(con, args.name)
        if args.client_toml:
            p = Path(args.client_toml)
            p.write_text(f'server_url = "{args.server_url}"\ndevice_token = "{token}"\ndev_mode = false\n', encoding="utf-8")
            print(f"device {args.name}: token written to {p.resolve()} (server {args.server_url})")
        else:
            print(f"device {args.name}: token (shown once, put it in client.toml as device_token):\n{token}")
    elif args.cmd == "devices":
        for r in con.execute("SELECT name, created_at, last_report_at FROM devices ORDER BY name"):
            print(f"{r['name']:20} created {r['created_at']}  last report {r['last_report_at'] or 'never'}")
    elif args.cmd == "jobs":
        for jrow in db.jobs(con, args.last):
            print(json.dumps(jrow, ensure_ascii=False))


if __name__ == "__main__":
    main()
