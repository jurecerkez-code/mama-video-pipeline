# Roadmap: the whole build on one page

<img src="images/roadmap.svg" alt="The eight phases as one line: 0 Safe, 1 Editor, 2 Brain, 3 Factory, 4 Door, 5 App, 6 Mom at the Christmas trip, 7 Live, with step numbers 1 to 23 under them, the end to end tests E2E 1 to 6 above Factory, Door, App and Mom, and two grey later phases, 8 Publish and 9 Learn, only if mom wants them" width="100%">

**Make it Safe, teach the Editor, give it a Brain, build the Factory, open the Door, ship the App, visit Mom, go Live.** Later, only if mom wants it: **Publish** (post on her profiles) and **Learn** (weekly report on what worked), described at the end of [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md#later-only-if-mom-wants-it).

## Three rules to remember

1. **One step per evening.** `python tools/next.py` tells you which one.
2. **Done means it works on your screen.** The step's check passes, and its scenarios in [features/](../features/README.md) pass.
3. **Nothing reaches mom without the gate.** Hermes edits, code checks, then it is sent.

## The route card

Each step is one block. The full "how" for every step (machine, your part, the agent prompt, commands, check) is in [BUILD_GUIDE.md](BUILD_GUIDE.md); click the block.

| Step | Block | What you get | Who | The check in one line |
|---|---|---|---|---|
| | **0 · Safe** | | | |
| 1 | [0.1 Accounts and keys](BUILD_GUIDE.md#block-01-accounts-and-keys) | sender Gmail, Telegram bot, Nebius models, GitHub budget $0 | you | test mail, bot reply, models listed |
| 2 | [0.2 Build machine](BUILD_GUIDE.md#block-02-build-machine) | Windows ready: Python, ffmpeg, Hermes, the repo, your old videos | you | Hermes answers, golden set copied |
| | **1 · Editor** | | | |
| 3 | [1.1 Install the editor](BUILD_GUIDE.md#block-11-install-the-editor) | editor and Whisper on Windows | agent | transcript of golden video 1 |
| 4 | [1.2 Reproduce a known video](BUILD_GUIDE.md#block-12-reproduce-a-known-video) | an old video rendered again | agent | side by side looks the same |
| 5 | [1.3 Editor changes](BUILD_GUIDE.md#block-13-editor-changes) | 25 MB limit, name tag and booking card | agent | same video, under 25 MB |
| | **2 · Brain** | | | |
| 6 | [2.1 Hermes edits one video](BUILD_GUIDE.md#block-21-hermes-edits-one-video) | Hermes edits with nobody typing | you + agent | `out.mp4` from Hermes alone |
| 7 | [2.2 Golden comparison](BUILD_GUIDE.md#block-22-golden-comparison) | Hermes as good as you on 3 single videos | you judge | 3 of 3 you would send |
| 8 | [2.3 Series and recipes](BUILD_GUIDE.md#block-23-series-and-recipes) | series and recipes | you judge | right parts in the right order; recipe you would send |
| | **3 · Factory** | | | |
| 9 | [3.1 Queue and stages](BUILD_GUIDE.md#block-31-queue-and-stages) | jobs run one by one, survive crashes | agent | Ctrl+C mid job, it continues |
| 10 | [3.2 The gate](BUILD_GUIDE.md#block-32-the-gate) | `mamactl submit` checks before sending | agent | broken video is held |
| 11 | [3.3 Sending and alerts](BUILD_GUIDE.md#block-33-sending-and-alerts) | mail and Telegram | you + agent | **E2E 1**: video in your inbox |
| 12 | [3.4 Runs by itself (Linux services, proven in GitHub Actions)](BUILD_GUIDE.md#block-34-runs-by-itself-linux-services-proven-in-github-actions) | Linux services start and restart by themselves | agent | `server-install` job green on GitHub |
| | **4 · Door** | | | |
| 13 | [4.1 Upload](BUILD_GUIDE.md#block-41-upload) | Windows uploads to the inbox | agent | **E2E 2**: inbox stopped mid upload, still mails |
| 14 | [4.2 Weekly self test](BUILD_GUIDE.md#block-42-weekly-self-test) | the chain tests itself every Sunday | agent | **E2E 6**: `mamactl e2e` PASS |
| 15 | [4.3 Tailscale path, rehearsed in Berlin](BUILD_GUIDE.md#block-43-tailscale-path-rehearsed-in-berlin) | an upload from another machine over Tailscale | you + agent | **E2E 2b**: MacBook to mail, resumes |
| | **5 · App** | | | |
| 16 | [5.1 Core without UI](BUILD_GUIDE.md#block-51-core-without-ui) | copy, upload, wipe after receipt | agent | stick emptied only after receipt |
| 17 | [5.2 UI and packaging](BUILD_GUIDE.md#block-52-ui-and-packaging) | the app: one video, series, recipe | agent | **E2E 3**: reboot, plug stick, "Hvala ti, mama!" |
| 18 | [5.3 Real camera](BUILD_GUIDE.md#block-53-real-camera) | works with the Pocket 3 | you + agent | **E2E 4**: real recording in your inbox |
| 19 | [5.4 Remote updates and reports](BUILD_GUIDE.md#block-54-remote-updates-and-reports) | fix mom's app remotely | agent | your laptop updated itself |
| | **6 · Mom** | | | |
| 20 | [6.1 Bootstrap script](BUILD_GUIDE.md#block-61-bootstrap-script) | one script turns a fresh Ubuntu into the server | agent | `bootstrap` job green on GitHub, twice |
| 21 | [6.2 Server host ready](BUILD_GUIDE.md#block-62-server-host-ready) | the server host running for good | you + Hermes | reboot, lid closed, e2e PASS |
| 22 | [6.3 Install at mom's](BUILD_GUIDE.md#block-63-install-at-moms) | set up at mom's | you | **E2E 5**: she does it alone |
| | **7 · Live** | | | |
| 23 | [7.1 Go live](BUILD_GUIDE.md#block-71-go-live) | auto mode | you | 5 good videos in a row, then auto |

## Five modules, each tested alone

Every module is finished and tested on its own before the next one is connected to it. They meet only through the contracts in [`contracts/`](../contracts/) (the package manifest and Hermes' decision), so a later module never needs an earlier one to be perfect. Everything up to module 5 happens in Berlin.

| Module | Steps | What it does | Test it alone | Stand ins, so it does not wait for others |
|---|---|---|---|---|
| **M1 Hermes edits** | 1 to 8 | from a folder of clips and a script to a finished video in mom's style | `python -m pipeline.hermes_edit ~\golden\1`: `out.mp4` and `decision.json`, nothing sent | the golden folders instead of uploads |
| **M2 Check and send** | 9 to 12 | queue, the gate, mail and Telegram, services that restart themselves | `mamactl test-mail`, then `mamactl enqueue ~\golden\3`: the video in your inbox | `enqueue` instead of an upload |
| **M3 Upload and app** | 13, 14, 16 to 19 | resumable upload, mom's app, the real camera, remote updates | app with a USB stick, the inbox on `localhost`, `MAMA_FAKE_EDITOR=1`: the stick's clip arrives by mail in minutes | a USB stick with a fake `DCIM` folder; the fake editor instead of Hermes |
| **M4 Tailscale path** | 15 | the upload travels over Tailscale from another machine | MacBook, `dev_upload.py --server http://<windows laptop>:8787`: mail arrives, the inbox is invisible outside Tailscale | the MacBook plays mom's laptop, the Windows laptop plays the server |
| **M5 Server from zero** | 20 | a fresh Ubuntu becomes the server by itself | GitHub Actions job `bootstrap`, twice; the USB stick from HANDOVER part A ready | GitHub's fresh Ubuntu instead of the real laptop |

Connecting them is then one switch each: M1 + M2 = `MAMA_FAKE_EDITOR=0`; + M3 = the app uploads instead of `enqueue`; + M4 = `INBOX_BIND` on the Tailscale IP; + M5 = the same code on the server laptop.

## Zagreb day: only what needs the place and the people

Everything before this is done and tested in Berlin. In Zagreb (about one day):

1. **Server laptop** (morning): HANDOVER parts B to D with the USB stick from Berlin. Ubuntu installs itself, you log in to GitHub and Tailscale, type the secrets, Hermes runs the bootstrap. Then `mamactl e2e` PASS twice, once after a reboot with the lid closed.
2. **Tailscale** (15 min): tag the server `video-server` and mom's laptop `mama-laptop`, key expiry off, the policy from [SETUP section 2](SETUP.md#2-tailscale-15-min). From mom's laptop only port 8787 on the server answers.
3. **Mom's laptop** (30 min): Tailscale for Windows, logged in with your Tailscale account, then tagged `mama-laptop` (step 2); the app from the USB stick (`install.ps1`, one device token; it checks WebView2 and records the Windows version); one reboot to see it start by itself.
4. **Camera** (10 min): D9 settings, the card from [MAMA_KARTICA.md](MAMA_KARTICA.md) next to the laptop.
5. **Mom** (afternoon): she records, plugs in, chooses, sends, and unplugs at "Hvala ti, mama!". You watch without helping. The video arrives (in shadow mode to you first). That is step 22.

## The three other pages you need

| Page | Answers |
|---|---|
| [SETUP_MAP.md](SETUP_MAP.md) | What do I set up at mom's, and what on my side? |
| [TESTING.md](TESTING.md) | How is each part tested, and how do I know it all fits together? |
| [MAMA_KARTICA.md](MAMA_KARTICA.md) | The card mom keeps next to her laptop |
