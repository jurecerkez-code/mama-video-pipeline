# Server

To be built in phases 1 to 4 (see `docs/IMPLEMENTATION_PLAN.md`).

```
server/
  editor/            approved editor (exists)
  pipeline/
    config.py        reads /etc/mama-pipeline/.env
    db.py            SQLite queue: jobs, stages, devices
    stages.py        prepare, analyze, candidates, decide, plan, precheck, render, postcheck, deliver
    decide.py        prompt from skills/mama-video-auto/SKILL.md + Nebius call + schema validation
    checks.py        precheck and postcheck (ARCHITECTURE section 7)
    deliver.py       SMTP mail, Telegram notice
    worker.py        loop: one job at a time, resume, retries, heartbeat
    devices.py       device tokens, reports, client releases (Block 5.4)
  inbox/
    app.py           FastAPI upload API, reports, client download (ARCHITECTURE section 3)
  mamactl.py         CLI (ARCHITECTURE section 12)
  Dockerfile
  docker-compose.yml
  pyproject.toml
```

Job states: `received → prepare → analyze → candidates → decide → plan → precheck → render → postcheck → deliver → done`, side states `held`, `failed`.
