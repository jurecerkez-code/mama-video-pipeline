# Architecture

Everything on this page exists in the code. Why it is so: [DECISIONS](DECISIONS.md). Plans and earlier designs: [arhiva](arhiva/README.md).

## 1. Overview

```mermaid
flowchart LR
  subgraph Mom["Mom's Windows laptop"]
    CAM[Pocket 3 via USB C] --> CL[Nutricentar, MamaUploader.exe]
    CL --> LD[("Videos\Nutricentar: her clips")]
    CL --> GV[("Videos\Gotovi videi: finished videos")]
  end
  subgraph Srv["Server: Ubuntu 24.04"]
    IN["inbox, port 8787"] --> Q[("queue.sqlite")]
    Q --> W[worker]
    W <--> HE["Hermes, profile mama"]
    W --> ED["editor and graphics"]
    W --> G{gate}
  end
  CL -- "clips, changes (Tailscale only)" --> IN
  IN -- "finished video, versions" --> CL
  HE -- "text and still images" --> NB[Nebius]
  G -- "still images" --> NB
  G -- "pass" --> GM[Gmail] --> MAIL[mail to Jure or mom]
  W -- "only when something needs him" --> TG["Telegram, else mail, to Jure"]
```

| Part | Where | Contract with the next one |
|---|---|---|
| Her program | `client/` | [`manifest.schema.json`](../contracts/manifest.schema.json) and the API in section 3 |
| Inbox, worker, gate | `server/inbox`, `server/pipeline` | job states, section 5 |
| Hermes | profile `mama`, skill [`mama-video-auto`](../skills/mama-video-auto/SKILL.md) | `decision.json` = [`edit_decision.schema.json`](../contracts/edit_decision.schema.json), and `config.json` |
| Editor | `server/editor/mama_video.py`, `server/graphics/gfx.py` | `config.json` in, `out.mp4` out |

The rule behind it (D3): **Hermes decides, code renders and guards.** Everything that is always the same is code. Hermes chooses title, cuts, cover and graphics, writes two files and ends. It cannot render, send or delete anything.

## 2. Her program

Python 3.12, `pywebview`, one `MamaUploader.exe` built by GitHub Actions on Windows. The window is one local page (`client/ui/`) drawn by WebView2, which Windows 11 has and `install.ps1` adds where it is missing ([FACTS W1](FACTS.md#moms-app-window)). Look: [DESIGN.md](../client/ui/DESIGN.md). Words: only [UX_COPY_HR.md](UX_COPY_HR.md).

| File | Does |
|---|---|
| `detect.py` | looks for the camera every second: a drive with the Pocket 3's folders and names, on its cable or as a card in a reader. The camera on the cable without a drive for 20 s: screen E1 says what to tap |
| `ui.py` | the window, every ending of a send with its own screen (E4, E5, E5a, E6). Whatever touches the window itself is said to its own thread ([FACTS W11](FACTS.md#moms-app-window)) |
| `single.py` | only one copy runs. A click on the icon that it does not take within 90 s means that it stands still: the new one ends it and takes over |
| `package.py` | copies each clip and reads the copy back (SHA 256). All of it or nothing: what a pulled cable leaves half done is deleted |
| `upload.py`, `pending.py` | chunks of 1 MB that go on after a drop; packages that wait are sent at start and every 15 minutes, one that the server refuses does not hold up the next |
| `wipe.py` | empties the camera after the server's receipt, only files whose hash is in it (D2) |
| `raw.py` | her own copies of the clips: gone 30 days after she took the video (D27) |
| `videos.py` | "Moji videi": list, player, changes, download, clean-up of older versions |
| `update.py` | reports every hour, takes a newer exe from the server, checks it, switches while nobody uses the window, goes back when the new one does not start |
| `awake.py` | the laptop does not fall asleep while it copies and sends |

On her disk: `Videos\Nutricentar\<date_time>\` (clips, `prilozi\`, `manifest.json`, `state.json` with `local_ok` or `confirmed`), `Videos\Gotovi videi\<date title>\`, and `%LOCALAPPDATA%\MamaUploader\` (exe, `client.toml` with the server's address and the device token, log, covers of the last videos).

**Installation:** `mamactl device add mama-laptop` prints one short line with a six digit code. Typed into PowerShell on her laptop it fetches `client/install.ps1` from the server with a fresh token of its own. The code works for 24 hours; ten wrong ones end it.

## 3. The inbox

FastAPI on the server's Tailscale address, port 8787. Every request except `/v1/health`, `/novi/<code>` and the review login carries `Authorization: Bearer <device token>`; a device sees only its own videos.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/packages` | the manifest; the id is a ULID the client chose, asking twice is harmless |
| `HEAD` | `/v1/packages/{id}/files/{name}` | bytes already here (`Upload-Offset`) |
| `PATCH` | `/v1/packages/{id}/files/{name}` | the next chunk |
| `POST` | `/v1/packages/{id}/finalize` | hashes every file, makes the job, returns the receipt `{file: sha256}`. The same clips, texts and kind as an earlier video: `duplicate_of` and no second job, unless that one failed |
| `GET` | `/v1/health` | is the server there |
| `POST` | `/v1/devices/report` | version, free disk, waiting packages, problems, last log lines |
| `GET` | `/v1/client/latest`, `/v1/client/download/{version}` | the newest program and its hash |
| `GET` | `/novi/{code}` | the installer for a new laptop |
| `GET` | `/v1/videos`, `/v1/videos/{job}` | her videos; one video with its versions, its map (what is on screen when) and what may be changed |
| `GET` | `/v1/videos/{job}/v/{n}/video`, `/cover`, `/download` | version n to watch (25 MB), its first frame, the full quality file |
| `POST` | `/v1/videos/{job}/changes` | her changes, at most three rounds a day |
| `POST` | `/v1/videos/{job}/restore`, `/keep` | an older version becomes the newest; she took it, the older ones go |
| `GET` | `/review...` | Jure's page: player, versions, timeline, comments pinned to a second, "Pusti mami". A held video plays there too, with its reason and "Dobar je, pošalji mami" (`send.approve`). Opened by the link in his mail (30 days) or `mamactl review-link` (once, 10 minutes) |

Errors: `401` unknown laptop, `409` another manifest under the same id, `422` a hash that differs (that file is sent again), `507` less than 5 GB free (the client keeps the clips and tries later).

## 4. On the server's disk

```
/data/
  queue.sqlite                 devices, packages, jobs, stage_runs, review codes, invites
  inbox/<package>/             an upload on its way; moved to the job when it is complete
  jobs/<job>/
    package/                   her clips, manifest.json, prilozi/
    src.mp4                    the clips joined
    work/                      transcript, sheets, plan, captions, layers, logs
    task.md                    what the worker asked Hermes
    decision.json, config.json what Hermes decided
    out.mp4, out_hd.mp4        the render, for mail and in full quality
    versions/v<n>/             every video that passed the gate, with what made it
    review/comments.json       corrections, Jure's and hers
  selftest/                    the clips of the first good short video, for the weekly test
  client/                      the published MamaUploader.exe
  corrections.jsonl, known_words.txt, cameras.json   what was learned
  mode                         shadow or auto
  unsent.json                  notices that could not go out yet
```

## 5. The worker

One job at a time, because listening and rendering at once would need twice the machine. Her small changes go first, then the oldest job. Each stage writes under a temporary name and renames, so a power cut continues at the stage that was running (`stages.next_stage` looks at files, not at promises).

| Stage | Does | Time on a laptop |
|---|---|---|
| `prepare` | reads attached Word and text files, leaves out clips that cannot be read, turns a mirrored recording back (E21), joins the clips in recording order | 1 to 5 min |
| `split` | a series package: which clips belong to which part (D26); every part becomes a job of its own | 2 min |
| `analyze` | Whisper on the machine, with her words and Jure's known words as a glossary; a second, small model puts every word where she says it (E43); where the two disagree Whisper listens once more (E46); places for graphics | 2 to 7 times the length |
| `candidates` | frames where she smiles, for the cover; where she reaches for the camera at the end of each clip (E48) | 1 min |
| `hermes` | the session, section 6 | 5 to 45 min |
| `render` | cuts, zoom, captions, name tag, graphics, booking card, music, in two qualities; then measures her voice against her lips, corrects it once, and the captions against her voice (E44) | 10 to 60 min |
| gate, mail | sections 7 and 8 | 2 min |

| State | Meaning | Who moves it on |
|---|---|---|
| `received` to `render` | being made, or waiting its turn | worker |
| `parts` | a series package that was divided; its parts are the videos | nobody |
| `gate` | rendered; the model does not answer, asked again every 10 minutes for 12 hours | worker |
| `needs_fix` | the gate refused once, one new Hermes session has the reasons. Not when only the captions run beside her voice: he cannot move them, so that is `held` at once | worker |
| `rerender` | her changes that code makes exactly: title, captions, sound, removing a graphic or a picture. The voice and the picture that are there stay, with their cuts, and only the last mix is made again (E45) | worker, no Hermes |
| `revise` | a change that needs judgement, from her or from the review page | worker, one Hermes session |
| `checked` | passed, but the mail does not go: tried every 30 minutes for 48 hours | worker, then `mamactl resend` |
| `held` | needs Jure, the reason is written | the link in his mail: he sends it to mom or writes what is wrong; or `mamactl retry`, `approve` |
| `failed` | a stage failed three times | `mamactl retry` |
| `done` | finished | a change makes a new version |

What stops a job and what does not:

- A stage that fails is tried again with a growing wait, three times in all. The try is counted before it starts, so a process that is killed cannot loop for ever.
- A model or an internet that does not answer is not a failure: the job waits (every 10 minutes, up to 12 hours), nothing is spent, other jobs go on. A refused key is told to Jure at once.
- One job that breaks in a way nobody thought of is marked `failed` with the reason; the worker goes on with the next.
- Before a job the worker looks for room on the disk; more than 75 minutes of recordings are held with a sentence.

## 6. Hermes

```bash
hermes -p mama chat --oneshot -Q --query-file task.md -s mama-video-auto --max-turns 120 --run-budget 2700
```

One session per decision, a new process, in the job folder, at most 60 minutes. `task.md` names the kind (`single`, `series`, `recipe`), the paths, and on a second round the reasons or the corrections with their seconds. It reads the transcript, her text and the sheets, writes `decision.json` and `config.json`, runs the editor's `plan`, looks at the first frame and the preview, and ends. When unsure it writes `"hold": true` with a Croatian reason. What counts is what it left behind: files written by this session, not its exit code.

- **Profile** ([`server/hermes/profile`](../server/hermes/profile/README.md), installed by `tools/profile.py`): one model on Nebius with tools and images, D21; toolsets terminal, file, vision and skills; no web, mail, messaging or memory; dangerous commands are refused because nobody can approve them.
- **The skill is the only home of taste.** Its rules grow from the notebook of corrections (`mamactl correction`), one rule at a time, as a pull request.
- **Not a sandbox** ([FACTS H3](FACTS.md#hermes-agent)): it runs as the worker's user, started without mail password, Telegram token or key in its environment. The code that root runs at night is read only for the worker and everything it starts (`ReadOnlyPaths`).

## 7. The gate

Code that looks at the finished video again, without Hermes' reasoning. The first refusal goes back to Hermes with the reasons, the second holds the video for Jure.

| Check | Limit |
|---|---|
| decision and config | schema, title and subtitle the same in both, not the provisional ones |
| language | a word no Croatian dictionary and no list of hers knows (`words.py`); broken letters |
| speech | at least 5 s; no phrase repeated back to back; no word after her last sound |
| what she says | the captions are her words in her order (E47); a sentence that is not in the video is asked about once and told to Jure (E49); the video ends when she has finished (E48) |
| her text | at least 70 % of it is said, unless it is a wish rather than a script |
| file | 1080 x 1920, sound, at most 25 MB, the length the cuts say |
| sound | -14 LUFS within 1.5; pauses quiet; music from the first second |
| lips | the voice within one frame of the picture (`sync`, E15) |
| cuts | none in the middle of a word |
| pictures, asked one by one | she smiles into the lens on the first frame; nothing over her face or mouth; no hand to the camera at the edges |

The decision part runs before the render, so a misspelled title costs a minute and not an hour. What she says is only asked for in the first version: in a new one the words are mom's or Jure's.

## 8. Versions, changes, delivery

Every video that passes is kept as `versions/v<n>/` before anything is sent: the video in both qualities, cover, decision, config, captions, plan, who asked for it and why.

- **Mode `shadow`** (D5): the mail with the video goes to Jure; mom sees it in her program only after "Pusti mami" (`mamactl release`). **Mode `auto`**: it goes straight to her. A self test and a folder Jure enqueued never go to mom.
- **Her mail** has the words of [UX_COPY_HR](UX_COPY_HR.md) and no link, because the review page answers only inside Tailscale. **Jure's mail** says what was left out and why, and carries the link.
- **Changes** ([`changes.py`](../server/pipeline/changes.py)): what code can do exactly is made without Hermes in minutes, the rest becomes one Hermes session that may touch only those places.
- **Download** (`keep`): the newest version stays, older ones go, their decisions stay in `versions/history/`.

Mom gets one mail, "Video malo kasni", when her video stops in auto mode (`notify.late`). Notices reach Jure for `held`, `failed`, `checked`, a silent laptop, a package that cannot be sent, a full disk, a failed night job and every update: Telegram, else mail; what neither takes waits in `unsent.json`.

## 9. What is deleted, and when

One table for the server, at the top of [`retention.py`](../server/pipeline/retention.py), run every night at 03:30. Her laptop: `raw.py`. The camera: `wipe.py`. Nothing goes while its finished video is missing. `mamactl maintenance` shows what would go, `--on 2027-01-30` what will have gone by then.

## 10. Security

- **Network:** the inbox binds to the Tailscale address only. With the policy in [POSTAVLJANJE](../POSTAVLJANJE.md#2-mamin-laptop) mom's laptop reaches port 8787 on the server and nothing else on Jure's tailnet. Key expiry is switched off by hand for both ([FACTS T1](FACTS.md#mail-tailscale-monitoring)).
- **Identity:** one token per laptop, only its hash is on the server. The review page needs a code from a mail or from the server, swapped for a cookie (`HttpOnly`, `SameSite=Strict`).
- **Secrets:** `/etc/mama-pipeline/.env`, root owns it, the admin user's group may read it (640). `secrets.sh` prints names, never values. Hermes' profile holds only the Nebius key.
- **What leaves the server:** transcript text, her script and still images, to Nebius; at most 20 images per session and 6 per check (D15). Never video, never audio.
- **Known and accepted:** SSH with a password is open to the home network, so that password must be long. The Gmail app password opens that whole account, so use one made only for sending. Hermes runs as the same user as the worker and could read the settings file.

## 11. The host

[`setup.sh`](../server/deploy/setup.sh) turns a fresh Ubuntu Server 24.04 into the server: code, Tailscale, settings (`secrets.sh`), Hermes, then `bootstrap.sh`, then `mamactl check`. Each step looks whether it is done, so the answer to every interruption is to run it again.

| Unit | When | Does |
|---|---|---|
| `mama-inbox`, `mama-worker` | always, restarted when they end | sections 3 and 5 |
| `mama-maintenance` | every night 03:30 | section 9, newest program for her laptop, silent laptops, disk |
| `mama-update` | every night 04:30 | the newest `server-v*` tag on `main`: waits until no video is being made, installs, runs the tests and the self test, goes back when anything fails. The same bad tag twice, then only a newer one |
| `mama-selftest` | Sunday 06:00 | a real recording through the whole server, result to Jure |
| `mama-health` | Sunday 09:00 | disks, battery, versions, what waits, and the backup by mail |
| `mama-battery`, `mama-watchdog` | at start | battery between 75 and 80 % ([FACTS B7](FACTS.md#build-machine-server-host-ci)); a frozen machine restarts by itself |

The worker pings Healthchecks.io while the inbox really answers, so a dead server is noticed from outside. A merge to `main` that passes the job `Server install` gets its tag by itself; a new number in `client/mama_uploader/__init__.py` builds, proves and publishes the exe.

**Proof without the real machine:** `Server install` runs the installer on a fresh Ubuntu, kills the worker, breaks an update on purpose. `Client build` installs the exe on Windows with the same line mom's laptop gets and lets it update itself. [`tests/e2e/whole_path.py`](../tests/e2e/whole_path.py) goes the whole way with her real program and a drawn woman, including the bad days and four months of nights.

## 12. mamactl

```
mamactl check                   uses every part once and says what does not work
mamactl jobs [--last 20] [--json]   the newest jobs, one line each, in Jure's words; --json has the states as the code names them
mamactl show <job>              why it stopped: state, reason, stages, the end of Hermes' log
mamactl report [<job>]          how long each stage took
mamactl retry <job> [--from S]  again, from the stage where it stopped
mamactl approve <job>           a held video that Jure watched and likes: keep, show to mom, mail
mamactl release <job>           shadow mode: mom may see this finished video
mamactl resend <job> [--to jure|mom]
mamactl split <job> "1,2 3 4"   a held series: which clips are part 1, 2, 3
mamactl hold <job> "<why>"      stop a job and keep it for Jure
mamactl delete <job> --da       one video for good
mamactl versions <job>          its versions and open comments
mamactl review-link             a link to the review page, once, 10 minutes
mamactl mode [shadow|auto]      who gets a finished video first
mamactl device add <name>       the line that installs the program on a new laptop
mamactl devices [--log]         laptops: version, last report, what waits, free disk
mamactl client sync|publish|status   the program published for her laptop
mamactl maintenance [--apply] [--on DATE]   the nightly clean-up; shows only, unless --apply
mamactl health [--send]         the weekly report
mamactl backup <zip>, mamactl restore <zip>   what a new server needs
mamactl correction list|add|rule|drop         the notebook of corrections (D22)
mamactl selftest [--send]       a real recording through the whole pipeline, result to Jure
mamactl enqueue <folder>        a folder of clips as a job of Jure's, never to mom; `mamactl e2e <folder>` also waits for the end
mamactl test-mail [--to mom] | test-telegram | test-llm
mamactl worker, mamactl dev     the two services by hand (dev is the inbox)
mamactl run <job> --stage S, mamactl submit <job>   one stage, or the gate, by hand
mamactl idle, mamactl notify "<text>"         used by update.sh
```
