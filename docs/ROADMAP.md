# Roadmap: the whole build on one page

<img src="images/roadmap.svg" alt="The eight phases as one line: 0 Safe, 1 Editor, 2 Brain, 3 Factory, 4 Door, 5 App, 6 Mom at the Christmas trip, 7 Live, with step numbers 1 to 19 under them and the end to end tests E2E 1 to 6 above Factory, Door, App and Mom" width="100%">

**Make it Safe, teach the Editor, give it a Brain, build the Factory, open the Door, ship the App, visit Mom, go Live.**

## Three rules to remember

1. **One step per evening.** `python tools/next.py` tells you which one.
2. **Done means it works on your screen.** The step's check passes, and its scenarios in [features/](../features/README.md) pass.
3. **Nothing reaches mom without the gate.** Hermes edits, code checks, then it is sent.

## The route card

Each step is one block. The full "how" for every step (machine, your part, the agent prompt, commands, check) is in [BUILD_GUIDE.md](BUILD_GUIDE.md); click the block.

| Step | Block | What you get | Who | The check in one line |
|---|---|---|---|---|
| | **0 · Safe** | | | |
| 1 | [0.1 Save the data](BUILD_GUIDE.md#block-01-save-the-data) | ProBook data on an external disk | you + agent | one dump restored |
| 2 | [0.2 Fix the disk](BUILD_GUIDE.md#block-02-fix-the-disk) | cable or SSD fixed | you | 48 h without disk errors |
| | **1 · Editor** | | | |
| 3 | [1.1 Install on the server](BUILD_GUIDE.md#block-11-install-on-the-server) | editor and Whisper on the ProBook | you + agent | transcript of golden video 1 |
| 4 | [1.2 Reproduce a known video](BUILD_GUIDE.md#block-12-reproduce-a-known-video) | an old video rendered again | agent | side by side looks the same |
| 5 | [1.3 Editor changes](BUILD_GUIDE.md#block-13-editor-changes) | 17 MB limit, credentials line | agent | same video, under 17 MB |
| | **2 · Brain** | | | |
| 6 | [2.1 Hermes edits one video](BUILD_GUIDE.md#block-21-hermes-edits-one-video) | Hermes edits with nobody typing | you + agent | `out.mp4` from Hermes alone |
| 7 | [2.2 Golden comparison](BUILD_GUIDE.md#block-22-golden-comparison) | Hermes as good as you on 3 old videos | you judge | 3 of 3 you would send |
| | **3 · Factory** | | | |
| 8 | [3.1 Queue and stages](BUILD_GUIDE.md#block-31-queue-and-stages) | jobs run one by one, survive crashes | agent | Ctrl+C mid job, it continues |
| 9 | [3.2 The gate](BUILD_GUIDE.md#block-32-the-gate) | `mamactl submit` checks before sending | agent | broken video is held |
| 10 | [3.3 Sending and alerts](BUILD_GUIDE.md#block-33-sending-and-alerts) | mail and Telegram | you + agent | **E2E 1**: video in your inbox |
| 11 | [3.4 Runs by itself](BUILD_GUIDE.md#block-34-runs-by-itself) | services start on boot | agent | reboot, still mails |
| | **4 · Door** | | | |
| 12 | [4.1 Upload](BUILD_GUIDE.md#block-41-upload) | your laptop uploads, Tailscale locked down | you + agent | **E2E 2**: WiFi off mid upload, still mails |
| 13 | [4.2 Weekly self test](BUILD_GUIDE.md#block-42-weekly-self-test) | the chain tests itself every Sunday | agent | **E2E 6**: `mamactl e2e` PASS |
| | **5 · App** | | | |
| 14 | [5.1 Core without UI](BUILD_GUIDE.md#block-51-core-without-ui) | copy, upload, wipe after receipt | agent | stick emptied only after receipt |
| 15 | [5.2 UI and packaging](BUILD_GUIDE.md#block-52-ui-and-packaging) | the app with mom's screens | agent | **E2E 3**: reboot, plug stick, GOTOVO |
| 16 | [5.3 Real camera](BUILD_GUIDE.md#block-53-real-camera) | works with the Pocket 3 | you + agent | **E2E 4**: real recording in your inbox |
| 17 | [5.4 Remote updates and reports](BUILD_GUIDE.md#block-54-remote-updates-and-reports) | fix mom's app from Berlin | agent | your laptop updated itself |
| | **6 · Mom** | | | |
| 18 | [6.1 Install at mom's](BUILD_GUIDE.md#block-61-install-at-moms) | set up at her place | you | **E2E 5**: she does it alone |
| | **7 · Live** | | | |
| 19 | [7.1 Go live](BUILD_GUIDE.md#block-71-go-live) | auto mode | you | 5 good videos in a row, then auto |

## The three other pages you need

| Page | Answers |
|---|---|
| [SETUP_MAP.md](SETUP_MAP.md) | What do I set up at mom's, and what on my side? |
| [TESTING.md](TESTING.md) | How is each part tested, and how do I know it all fits together? |
| [MAMA_KARTICA.md](MAMA_KARTICA.md) | The card mom keeps next to her laptop |
