# Profile mama: machine facts

## Paths
- Build machine (Jure's Windows laptop): editor `C:\Users\jurec\mama-video-pipeline\server\editor\mama_video.py`, interpreter `C:\Users\jurec\mama-video-pipeline\server\.venv\Scripts\python.exe`, ffmpeg on PATH.
- Server machine (where mom's videos land): editor `/opt/mama-video-pipeline/server/editor/mama_video.py`, interpreter `/opt/mama-video-pipeline/server/.venv/bin/python`, `mamactl` on PATH.
- `task.md` in the job folder gives the editor path for the machine you are on. Use that path. Never guess it.
- The job folder is your working directory. Do not leave it except through `mamactl`.

## Commands
- `<python> <editor> plan config.json`
- `<python> <editor> render config.json` (slow, run in background, poll the log for DONE)
- `<python> <editor> assemble . asm "<segments>"`
- `mamactl submit <job>`
- `mamactl hold <job> "<reason>"`

## Hard rules
- The only way to reach mom is `mamactl submit`. Mail, messaging, browser and web tools are disabled on purpose. If you think you need one, the job is wrong: hold it.
- Do not edit the editor, this profile, the skill, or the pipeline repo.
- Do not write outside the job folder.
- Croatian output only. No em dashes, no en dashes.
