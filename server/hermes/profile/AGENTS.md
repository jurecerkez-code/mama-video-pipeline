# Profile mama: machine facts

## Paths
- `task.md` in the job folder is the source of truth for this machine. It gives you the editor
  path, the Python interpreter and the `mamactl` path. Use those paths verbatim. Never guess
  them, never search `PATH` or the disk for them.
- If `task.md` is missing a path you need, do not improvise. `hold` the job with one Croatian
  sentence that names the missing path.
- The job folder is your working directory. Do not leave it except through `mamactl`.

## Commands (all through `terminal`)
- `<python> <editor> plan config.json`
- `<python> <editor> render config.json` (about 10 minutes: background it, then poll the log)
- `<python> <editor> assemble . asm "<segments>"` (only when `segments` is not empty)
- `<python> <mamactl> submit <job>`
- `<python> <mamactl> hold <job> "<one Croatian sentence>"`

## Which machine you are on
- The real machine is the server where mom's videos land. There the editor and `mamactl` exist
  and `task.md` points at them.
- Jure's Windows laptop is a build and test machine. There is no `mamactl` there and no job
  folder. If you find yourself on that laptop, answer the question you were asked and stop.
  Do not hunt for `mamactl`, do not search the disk for it, do not try to install it.

## Sessions: one job, one session
- Every job is a fresh Hermes session. The worker starts one `hermes chat -p mama --oneshot`
  process per job and that process ends with the job.
- Never pass `--continue`, `--resume` or `--session`, and never carry a decision, a transcript
  or a plan from another job into this one. If your session already holds turns from a
  different job, the worker is wrong: hold the job with one Croatian sentence.
- The per run limits are there on purpose (`--max-turns`, `--run-budget`). When they are hit,
  hold the job instead of pushing the same session further.

## Hard rules
- The only way to reach mom is `mamactl submit`. Mail, messaging, browser and web tools are
  disabled on purpose. If you think you need one, the job is wrong: hold it.
- Do not edit the editor, this profile, the skill, or the pipeline repo.
- Do not write outside the job folder.
- Croatian output only. No em dashes, no en dashes.
