# Server

Built in phases 1 to 4 (see `docs/IMPLEMENTATION_PLAN.md`). Done so far: the inbox (`inbox/app.py`, Block 4.1: packages, resumable upload, finalize with receipt, handover as a job folder) and `mamactl dev | device add | devices | jobs`. Dependencies: `requirements.txt`.

```
server/
  editor/            approved editor (exists)
  pipeline/
    config.py        reads the .env (MAMA_ENV, or /etc/mama-pipeline/.env on Linux, %LOCALAPPDATA%\mama-pipeline\.env on Windows)
    db.py            SQLite queue: jobs, stages, devices
    stages.py        prepare, analyze, candidates, then the edit stage (hermes_edit.py)
    hermes_edit.py   writes task.md, starts Hermes (profile mama, skill mama-video-auto), time limit
    gate.py          mamactl submit: schema, rules, independent image checks, measurements (ARCHITECTURE section 7)
    deliver.py       SMTP mail, Telegram notice, called only by a passed gate
    worker.py        loop: one job at a time, resume, retries, heartbeat
    devices.py       device tokens, reports, client releases (Block 5.4)
  inbox/
    app.py           FastAPI upload API, reports, client download (ARCHITECTURE section 3)
  mamactl.py         CLI (ARCHITECTURE section 12)
  Dockerfile
  deploy/            systemd units, timers and install.sh (ARCHITECTURE section 11)
  pyproject.toml
```

Job states: `received → prepare → analyze → candidates → edit (Hermes) → gate → sent → done`, side states `held`, `failed`.
