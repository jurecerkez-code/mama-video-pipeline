# Running one job by hand (no client, no worker)

When Jure drops the clips and mom's recipe text in `~/Downloads` and asks for the video, no package exists yet: the client uploads from a card and the worker advances stages. Build the package and run the stages yourself; everything below was exercised end to end.

## 1. Package from a folder
Write a small script in the scratch dir that imports the client's own code, so the manifest matches `contracts/manifest.schema.json`:

```python
import sys, datetime as dt
sys.path.insert(0, r"C:/Users/jurec/mama-video-pipeline/client")
from mama_uploader import package, upload
```

- `clips`: one dict per file with `name`, `size`, `sha256` (`package.sha256_file`), `recorded_at` (parse the 14 digits of the DJI name) and `path`, in play order (`sorted(folder.glob("*.MP4"))` is enough once the names are correct).
- `choice = {"kind": "recipe", "name": "Pizza", "scripts": [""], "attachments": [{"path": docx}]}`; `package.build_manifest(choice, clips, "jurin-laptop", "0.1.0")`.
- Attach the Word file: the prepare stage turns it into `package/prilozi/*.txt`, and the skill reads that text. Leave `scripts` empty (`[""]`) for a recipe: the same text in `scripts` makes the gate demand 70 % of its words on screen, and a document of quantities she never reads out reaches only about 46 %, so submit answers `needs_fix`. Fixing it afterwards means editing `package/manifest.json` in the job folder, because the gate reads the manifest from there.
- Send with `upload.Uploader("http://127.0.0.1:8787", token)`; `dev_upload.py` does not pass `kind`/`name`, which is why a series or recipe needs this script.

## 2. Inbox locally
`.env` binds the inbox to the Tailscale IP, which is not up when Tailscale is off. Process environment wins over `.env`, so start it on loopback:

```
cd ~/mama-video-pipeline/server
INBOX_BIND=127.0.0.1 PYTHONPATH=. .venv/Scripts/python.exe mamactl.py dev
```

Run it with `background=true`, wait for `Uvicorn running`, and check `http://127.0.0.1:8787/v1/health` (use python urllib; `curl` is denied here). The device token in `client/client.toml` must hash (sha256) to a row in the `devices` table of `data/queue.sqlite`, otherwise every upload answers 401.

## 3. Stages
```
.venv/Scripts/python.exe mamactl.py run <job> --stage prepare
.venv/Scripts/python.exe mamactl.py run <job> --stage analyze
.venv/Scripts/python.exe mamactl.py run <job> --stage candidates
```

- `prepare` joins the clips with the editor (`join`) and writes `task.md`; it does not transcribe.
- `analyze` is the slow one: whisper large-v3 on CPU took about 10 minutes for 7 minutes of audio and writes `work/tr.json`, `regions.json` and the two contact sheets. `candidates` took another 8.
- Run each with `background=true` and poll; a foreground call hits the 600 s ceiling. The zoom pass in `render` is single core Python, so a full pass is 25 to 40 minutes for four minutes of video, and a laptop that sleeps freezes it mid pass and resumes on wake.
- Recipes with long silent steps also need the speech-only `segments` from "What the gate checks" in SKILL.md. Without them `out.mp4` comes out 150 s shorter than `end - start` and submit rejects the job on duration after the render is already paid for.
- Do not run `--stage hermes`: that spawns a second agent session for the same job. You are the editor, so write `decision.json` and `config.json` in the job folder and continue at step 6 of the skill.

## 4. Submit and the gate
```
PYTHONPATH=. .venv/Scripts/python.exe mamactl.py submit <job>
```
Use the server venv: `pipeline.gate` imports `jsonschema`, so a bare `python3 mamactl.py submit` dies with `ModuleNotFoundError` before the gate even runs. The gate reads `decision.json`, `config.json`, `package/manifest.json`, `work/regions.json`, `work/tr.json` and `out.mp4`; the reasons land in `work/gate_reasons.json` and are printed in Croatian. Fix and submit again once; a second refusal means hold.

## 5. Where the mail goes
`PIPELINE_MODE` in `.env` decides the recipient: `shadow` (the current setting) sends to `MAIL_JURE`, only `auto` uses `MAIL_MOM`. Read the value before telling Jure the video "went to mom".
