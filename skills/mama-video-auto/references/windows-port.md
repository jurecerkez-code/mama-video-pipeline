# Running the editor and pipeline on Windows

Only for setup, porting or debugging outside a normal editing job. During a job you never fix the editor; you hold.

## ffmpeg filters and Windows paths
- A drive colon inside a filter option value needs two backslashes: `ass=work/subs.ass:fontsdir=C\\:/repo/server/editor/fonts`. One backslash parses as a broken option, zero parses the path as two options.
- `fontsdir` makes libass read every file in the folder; keep only TTFs there (move `LICENSE.txt` next to the folder), otherwise each render logs an error per non-font file.
- `drawtext=...:fontfile=` takes a forward slash relative path such as `work/label.ttf`. A backslash from `os.path.join` crashes ffmpeg on Windows (access violation, no useful error), and an absolute `C:/...` path fails with exit -22 because the drive colon parses as another option. `scripts/gate_probe.py sheets` builds the absolute form, so on this machine run those two ffmpeg commands by hand from the job folder with `fontfile=work/label.ttf`: `-ss 0 -t 4` for `sheet_start.png` and `-sseof -4` for `sheet_end.png`, both `fps=5,scale=120:-1,drawtext=...:box=1:boxcolor=black,tile=10x2 -frames:v 1`.
- Pass 1 of the two pass encode must write to `os.devnull`, not the literal `/dev/null`.
- Native binaries (ffmpeg, ffprobe, git, python from the venv) do not understand MSYS paths. Give them `C:/...` style paths.
- Fonts ship in `server/editor/fonts` (Inter Black, ExtraBold, SemiBold, Bold plus the OFL license beside the folder). `font()` returns the bundled file path first and only falls back to `fc-match`, so nothing has to be installed on Windows or Linux.

## Parsing ffmpeg output
- `loudnorm=print_format=json` writes a JSON block and then ffmpeg's own stats lines. Take the last `{` and scan forward to its matching `}`; taking everything after the last `{` fails with "Extra data".

## Project tests on this laptop
- Run them as `PYTHONPATH= ./server/.venv/Scripts/python.exe -m pytest -q tests`. `PYTHONPATH` points at the Hermes agent venv, which shadows project packages (for example `rpds`) and makes unrelated tests fail during collection.

## Mail before a real job
- `mamactl test-mail` sends one plain message and names the missing `.env` keys instead of failing silently; run it after touching SMTP settings, before letting a job go through the gate.
- Gmail needs 2 Step Verification and an app password from `myaccount.google.com/apppasswords`, never the account password. `MAIL_JURE` receives everything while `PIPELINE_MODE=shadow`, `MAIL_MOM` starts receiving in auto.
- Keep `out.mp4` at or under `MAX_MAIL_MB` (25). Gmail's SMTP server takes messages up to 35,882,577 bytes after base64 (about 1.37 times the file), so a 25 MB file fits and 27 MB does not (FACTS M2).
- Ad-hoc scripts that import `pipeline` need `PYTHONPATH=` as well; `mamactl` drops the Hermes site-packages itself, plain `python -c` does not.

## Worker, gate and profile
- One job, one Hermes session: `hermes chat -p mama --oneshot -Q --query-file task.md --max-turns N --run-budget S`. Never `--continue`, `--resume` or `--session`, so tool limits and context belong to that video.
- The worker decides the next stage from the files that exist (`src.mp4`, `work/tr.json`, `work/candidates.png`, `decision.json`), so a restart never repeats work.
- Stage runtimes on a 90 to 100 s clip: analyze several minutes (model download on first use adds 3 GB), candidates several minutes (a face detector every 0.25 s), render about 10. Treat silence in the log as work, not as a hang, and poll the file sizes or the log for `DONE`.
- Profile text lives in `server/hermes/profile/` (AGENTS.md, SOUL.md, distribution.yaml). Edit there, then run `./server/.venv/Scripts/python.exe tools/profile.py`; it reinstalls the profile, keeps the existing `NEBIUS_API_KEY` when the pipeline `.env` has none, and prunes bundled skills back to `mama-video-auto`.
- The gate checks what the viewer sees after fixes: a fix with an empty `to` deletes a token, so do not flag an invented closing phrase if the decision removes it. Gate measurements belong after that fix is applied, keeping timestamped replacements for words it introduces.
- A `config.json` produced by `candidates` is only provisional, not an editor decision. Keep `provisional: true` on it until the editor writes the real one, and refuse submission while it is there, because otherwise an interrupted session can silently produce a video of the whole uncut source.
- Keep the worker from touching completed jobs. A session that holds the job (or, in a chat run, submits it) before it exits sets `done`, `checked` or `held`, and those must win over a late runner state write. In a pipeline job the session only decides; the worker renders and submits (decision D3).
- Record every stage start and duration in the database, including failure text. `mamactl report` then shows where time went before an optimization, instead of using session memory as a benchmark. For a speedup, compare timing and the first frame, card preview and last second on a golden copy before changing the default.
- Sending a plain `test-mail` proves SMTP login, not the MIME attachment path. Before rewriting mail delivery, send the largest expected MP4 through that same path: `mamactl test-mail --attach <a 25 MB mp4>`.
- Sending a folder without the window: `client/dev_upload.py <folder> --server http://<tailscale-ip>:8787 --token <device token>`. Bind the inbox with `INBOX_BIND` set to the machine's Tailscale address, never `0.0.0.0`.

## Speedups and independent vision checks
- Measure speed on the same golden clip before changing a default, then compare duration, codec, loudness, cover and SSIM, not wall time alone. Decode face candidates in one ffmpeg process instead of one process per frame. Keep old medium rendering at higher quality as an explicit fallback.
- Request short JSON vision answers with only `answer` (`yes` or `no`) and `why`. One image per question: the smiling cover expects yes, text over a face expects no, so each verdict has a clear expected value.
- Nebius vision models may return `reasoning_content` and `content: null` if `max_tokens` is small. Allow roughly 1600 tokens and parse only final `content`. Treat missing JSON, an unsupported answer, timeout or HTTP 529 as a hold, never as a vision pass.
- Use `MAMA_VLM_GATE=1` only when the API key and chosen model exist. Compress review JPEGs to at most 960 px, enough to verify facial expression and overlays without repeating huge images in context.
- Deduplicate a new package id by clip hashes and sizes plus script and attachment digests. Return the original package as `duplicate_of`; a genuinely different script on the same clips is new work, not a duplicate.
- Add tests when provider behavior is replaced by mocks. A passing mock is logic coverage, not proof the provider works: make one real vision call before enabling its gate. Run `tools/smoke_editor.py <scratch-folder>` for a fast real render that covers plan, fonts, loudnorm parsing and the final 1080x1920 stream without an upload or a long golden render.
