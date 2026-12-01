# Facts: what the plan relies on, and how we know

Every external fact the build depends on, checked against official documentation or the vendor. Checked on **2026-12-01** unless noted. ✅ verified, 🔍 must be confirmed in the named block (cannot be checked without the real device or account), ⚠️ verified, and it changed the plan.

Rule for agents (AGENTS.md): never rely on an outside tool's behaviour that is not in this file. Verify it in the official docs first, then add a row with the source and the date.

## Hermes Agent

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| H1 | One shot, non interactive run: `hermes chat -q "..."`; skills can be preloaded with `-s` | ✅ | [CLI reference](https://hermes-agent.nousresearch.com/docs/reference/cli-commands) | The worker starts Hermes per job without anyone typing |
| H2 | Profiles are separate Hermes homes (config, keys, memory, skills); select with `-p <name>`, e.g. `hermes chat -p coder -q "hello"` | ✅ | [Profiles](https://hermes-agent.nousresearch.com/docs/user-guide/profiles) | Profile `mama` keeps mom's editing apart from Alfred |
| H3 | ⚠️ A profile is **not** a sandbox: with the default local terminal backend the agent has the same filesystem access as the user account; Hermes recommends Docker (or the bubblewrap plugin on Linux) for isolation | ⚠️ | [Configuration](https://hermes-agent.nousresearch.com/docs/user-guide/configuration?plain=1), [Bubblewrap plugin](https://hermes-agent.nousresearch.com/docs/plugins/bubblewrap) | On the server host Hermes runs as a separate Linux user that can only touch `/data/jobs` and has no secrets (ARCHITECTURE section 10). On Windows during building there is no isolation; acceptable because only old test videos are there |
| H4 | ⚠️ Vision: images reach the main model natively only on Anthropic, OpenAI, Azure OpenAI and Gemini 3.x stacks; otherwise `vision_analyze` asks an **auxiliary vision model** (`auxiliary.vision`) to describe the image as text | ⚠️ | [Vision docs](https://hermes-agent.lzw.me/docs/en/user-guide/features/vision), [Hermes vision](https://hermes-agent.nousresearch.com/docs/user-guide/features/vision) | Profile `mama`: a Nebius **tool calling** model as the main model, a Nebius **vision** model as `auxiliary.vision`. Hermes "looks" at frames through that model's descriptions |
| H5 | Native Windows install: `iex (irm https://hermes-agent.nousresearch.com/install.ps1)`, data under `%LOCALAPPDATA%\hermes`; shell commands run through Git Bash | ✅ | [Windows (native) guide](https://hermes-agent.nousresearch.com/docs/user-guide/windows-native) | Building on Windows works with the Hermes Jure already has |
| H6 | Single query runs cannot be approved by anyone: `approvals.single_query_mode` (default `deny`) blocks a dangerous command and the agent must find another path; `approvals.timeout` denies unanswered prompts | ✅ | [Security](https://hermes-agent.nousresearch.com/docs/user-guide/security/) | A job never hangs on an approval. The worker never uses `--yolo` |
| H7 | Since Hermes 0.21, `-q` on a real terminal seeds an interactive session that stays open; `--oneshot` (also implied by `-Q` and by non TTY stdio) answers and exits; `--query-file` reads the prompt from a file | ✅ | [CLI reference](https://hermes-agent.nousresearch.com/docs/reference/cli-commands) | The worker runs `hermes chat -p mama --oneshot -Q --query-file task.md ...` |
| H9 | Linux install: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh \| bash`; needs git, curl and xz-utils; `--skip-browser` skips browser automation on headless machines | ✅ | [Installation](https://hermes-agent.nousresearch.com/docs/getting-started/installation), [install docs source](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/website/docs/getting-started/installation.md) | HANDOVER part C; autoinstall already adds git, curl, xz-utils |
| H10 | In the interactive CLI Hermes lets you type the sudo password when a command needs it; `SUDO_PASSWORD` in Hermes' `.env` is the unattended alternative, which we do not use | 🔍 Block 6.2 | [sudo in Hermes (community skill page)](https://skillsmp.com/de/creators/jar-reis/hermes-skills/productivity-sudo-password) | If the prompt does not appear, run `sudo server/deploy/bootstrap.sh` yourself; the rest of the prompt stays the same |
| H8 | `approvals.deny` is a list of glob patterns that block matching terminal commands before `--yolo` and `approvals.mode: off` apply | ✅ | [Security](https://hermes-agent.nousresearch.com/docs/user-guide/security/) | Profile `mama` gets a deny list as a second fence |

## Nebius Token Factory

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| N1 | OpenAI compatible API at `https://api.tokenfactory.nebius.com/v1/`; `GET /v1/models` lists the available models | ✅ | [List of models](https://docs.tokenfactory.nebius.com/api-reference/examples/list-of-models.md) | `mamactl test-llm` checks the configured names against this list |
| N2 | Vision models are offered, for example Qwen2.5-VL-72B-Instruct; images go in as URL or base64 | ✅ | [Nebius vision](https://nebius.com/solutions/vision), [Vision capabilities](https://docs.tokenfactory.nebius.com/api-reference/examples/vision-capabilities) | `auxiliary.vision` for Hermes and the gate's own image checks |
| N3 | Tool calling is available on Qwen3.5-397B-A17B and Qwen3-30B-A3B-Instruct-2507 | ✅ | [Qwen on Token Factory](https://nebius.com/services/token-factory/models/qwen-models-inference) | Candidates for Hermes' main model in profile `mama` |
| N4 | Model names change over time | ✅ | the models list itself | Names live only in `.env`; the weekly self test fails loudly if one disappears |

## DJI Osmo Pocket 3

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| D1 | Shows up as a drive over USB C only after "file transfer" is chosen on the camera's pop up; Cancel only charges, Webcam makes it a camera | ✅ | [DJI FAQ](https://www.dji.com/au/osmo-pocket-3/faq), [Windows troubleshooting](https://fixoryhq.com/en/dji-osmo-pocket-3-not-recognized-windows-11/) | Screen E1 tells mom what to tap |
| D2 | Some Windows PCs do not mount it; DJI's fix is uninstalling the DJI device in Device Manager and reconnecting | ✅ | same | Tested on mom's laptop in step 21; fallback is a card reader |
| D3 | Records 1080p 9:16 at 1080×1920, 24 to 60 fps; MP4 H.264 or HEVC; exFAT; no internal storage | ✅ | [Specs](https://www.dji.com/ph/support/product/osmo-pocket-3) | Camera setting D9 matches the editor's 1080×1920 |
| D4 | Splits a recording into parts near 16 GB | ✅ | [DJI FAQ](https://www.dji.com/tw/mobile/osmo-pocket-3/faq) | The editor's `join` handles several clips |
| D5 | Folder and file names on the card (newer DJI devices use `DCIM/DJI_001` and `DJI_<date>_<n>_D.MP4` with `.LRF` low resolution sidecars) | 🔍 Block 5.3 | [DJI file names](https://flaviocopes.com/apps/tutorials/dji-file-names-explained/), [LRF files](https://forum.dji.com/thread-233111-1-1.html) | The app only takes `.MP4`, ignores `.LRF` and `.SRT`; exact names hard coded after the first real test |
| D6 | DJI devices use USB vendor id `2CA3` (many DJI product ids under it in Windows driver lists); the Pocket 3's own product ids and how Windows names it as a webcam are not published | ✅ vendor id, 🔍 Block 5.3 product ids | [USB\VID_2CA3 driver list](https://treexy.com/products/driver-fusion/database/id/usb/vid_2ca3/) | Detection of "camera on USB, no drive": match vendor `2CA3`, record the exact ids in Block 5.3 |
| D8 | The Creator Combo includes a DJI Mic 2 transmitter; the Pocket 3 connects to up to two Mic 2 transmitters directly (OsmoAudio), without a receiver | ✅ | [DJI store: Creator Combo](https://store.dji.com/product/osmo-pocket-3-creator-combo) | Clip on mic for cleaner audio; tested in Block 5.3 (D12) |
| D7 | Label of the file transfer option on the camera screen in its language setting | 🔍 Block 5.3 | | Mom's card and screen E1 use the exact words |

## Croatian transcription

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| A1 | Whisper large-v3 on Croatian FLEURS: about 14.5 % WER (ElevenLabs' benchmark page) and 5.11 % CER (BuzzASR card); large-v3-turbo 12.73 % WER | ✅ | [ElevenLabs Croatian benchmark](https://elevenlabs.io/nl/speech-to-text/croatian), [BuzzASR card](https://huggingface.co/BuzzASR/croatian), [GoranS card](https://huggingface.co/GoranS/whisper-large-v3-turbo-hr-parla) | Good, not perfect: about 1 word in 7 wrong on read speech without help |
| A2 | `GoranS/whisper-large-v3-turbo-hr-parla`: fine tuned on ParlaSpeech HR plus a 400 h private set; 8.66 % WER on FLEURS hr, 3.52 % on parliament speech; Apache 2.0. The card says large-v3, but its `config.json` has 4 decoder layers, so it is a turbo model | ✅ | [model card](https://huggingface.co/GoranS/whisper-large-v3-turbo-hr-parla) | Candidate in D12 |
| A3 | `BuzzASR/croatian`: fine tuned large-v3, 10.6 % WER and 3.35 % CER on FLEURS, about 1.7 times lower CER than large-v3; MIT; Transformers format | ✅ | [model card](https://huggingface.co/BuzzASR/croatian) | Candidate in D12 |
| A4 | faster whisper converts user fine tuned Transformers Whisper models with `ct2-transformers-converter`; `word_timestamps=True` gives per word start and end | ✅ | [faster whisper README](https://github.com/SYSTRAN/faster-whisper) | Fine tuned models run in the same editor code, on CPU |
| A5 | Word timings of a fine tuned model stay accurate enough for captions | 🔍 Block 1.3 | | Rendered and watched before a model is chosen |
| A6 | On 4 of mom's raw recordings (7.4 min, phone audio): ParlaSpeech HR model 4.6 % WER, large-v3 6.9 %, large-v3-turbo 11.1 %, GoranS 12.5 %, BuzzASR 15.4 % | ✅ measured 2026-12-01, 🔍 Block 1.3 with references Jure checks by ear | [ASR_BENCHMARK.md](ASR_BENCHMARK.md) | Default model changes to the ParlaSpeech HR model (D12) |
| A7 | `5roop/whisper-large-v3-ParlaSpeech-HR`: large-v3 fine tuned on ParlaSpeech HR, CC BY SA 4.0, no published scores; its repository lacks a usable `tokenizer.json` | ✅ | [model card](https://huggingface.co/5roop/whisper-large-v3-ParlaSpeech-HR) | The conversion copies the standard large-v3 tokenizer |
| A8 | Every model sometimes invents words in silence ("hvala", a repeated last sentence, loops) | ✅ measured | [ASR_BENCHMARK.md](ASR_BENCHMARK.md) | VAD and hallucination guards in `analyze`, plus a gate check |

## Mail, Tailscale, monitoring

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| M1 | Gmail SMTP: `smtp.gmail.com`, port 587 STARTTLS; needs 2 Step Verification and an app password; Google calls app passwords "not recommended" but they work | ✅ | [Gmail SMTP 2026](https://cli.nylas.com/guides/gmail-smtp-settings) | Sender account in SETUP 1; switch to OAuth if they ever stop |
| M2 | Personal Gmail: 25 MB per message including base64 encoding, about 18 MB of real file | ✅ | [Google help](https://support.google.com/mail/answer/6584?hl=en-uk), [encoding overhead](https://www.transfernow.net/en/blog/3-email-attachment-limits) | Render target 17 MB (D4) |
| T1 | ⚠️ Key expiry is disabled by default for tagged devices **when they authenticate with the tag**; tagging an already logged in device in the admin console does **not** change its key expiry | ⚠️ | [Tailscale: tagged key expiry](https://tailscale.com/blog/tagged-key-expiry), [Auth keys](https://tailscale.com/docs/features/access-control/auth-keys.md) | SETUP 2: after tagging, disable key expiry by hand on both devices |
| T2 | Grants: `src`, `dst`, `ip` with `tcp:<port>`; deny by default; `autogroup:member` for users' own devices | ✅ | [Grants syntax](https://tailscale.com/docs/reference/syntax/grants), [Grants](https://tailscale.com/docs/features/access-control/grants) | The policy in SETUP 2 |
| T3 | Free plan includes 50 tagged devices | ✅ | [Tags](https://tailscale.com/docs/features/tags.md) | Two tags cost nothing |
| G1 | Telegram Bot API: `POST https://api.telegram.org/bot<token>/sendMessage` with `chat_id` and `text` | ✅ | [sendMessage](https://core.telegram.org/bots/api#sendmessage) | Notices to Jure; plain HTTPS from Python, no library needed |
| C1 | Healthchecks.io Hobbyist plan: free, 20 checks, email and Telegram alerts | ✅ | [Pricing](https://healthchecks.io/pricing), [Capterra](https://www.capterra.com/p/249957/Healthchecksio/) | Dead server alarm at no cost |

## Build machine, server host, CI

| # | Fact | Status | Source | What it means for us |
|---|---|---|---|---|
| B1 | winget ids: `Gyan.FFmpeg`, `Git.Git`, `GitHub.cli`, `Python.Python.3.x` | ✅ | [winstall: Gyan.FFmpeg](https://winstall.app/apps/Gyan.FFmpeg), [winget examples](https://gist.github.com/SheepCommander/45beeb37cfbb72ca0eaa7a36d72ee54c), [InfoWorld](https://www.infoworld.com/article/3706872/intro-to-winget-microsofts-package-manager-for-windows.html) | Block 0.2 commands |
| B2 | faster whisper installs with `pip install faster-whisper`; CPU int8 works without NVIDIA libraries | ✅ | [PyPI](https://pypi.org/project/faster-whisper/1.0.0/) | Transcription on Windows and on an old laptop without a GPU |
| B3 | Ubuntu 24.04 LTS: standard security updates until May 2029; 26.04 LTS released April 2026, until May 2031 | ✅ | [Ubuntu release cycle](https://ubuntu.com/about/release-cycle), [list of releases](https://documentation.ubuntu.com/project/release-team/list-of-releases/) | Server host on 24.04: same as CI, 2.5 years of updates left; 26.04 possible once CI has it out of preview |
| B4 | GitHub hosted `ubuntu-24.04` runners: 2 CPU, 8 GB for private repositories; `ubuntu-26.04` is in public preview | ✅ | [GitHub hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) | Jobs `server-install` and `bootstrap` run on 24.04 |
| B5 | Hosted runners are full VMs where `systemctl` manages services | ✅ | [Ubuntu bug on GitHub runners restarting a systemd unit](https://bugs.launchpad.net/bugs/2067800) | Services and timers can be tested in CI |
| B6 | ⚠️ Private repositories on GitHub Free get a monthly Actions allowance (stated in dollars since 28 Oct 2026, $12 on Free); beyond it usage is billed | ⚠️ | [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [allowance in dollars](https://dev.to/kalemi/how-github-actions-pricing-works-m0o) | Docs tests on every push (about 1 minute); the heavy jobs run only when `server/` changes or by hand. Set the spending limit to $0 so nothing is ever billed |
| U1 | Since 24.04 the installer reads a file named `autoinstall.yaml` from the root of the installation medium; on a USB stick, copy it to the partition that holds the ISO contents (the folder with `casper`) | ✅ | [Subiquity: providing autoinstall](https://canonical-subiquity.readthedocs-hosted.com/en/latest/tutorial/providing-autoinstall.html) | HANDOVER part A |
| U2 | Before writing to the disk the installer asks "Continue with autoinstall? (yes\|no)" unless `autoinstall` is on the kernel command line | ✅ | [Zero touch autoinstall](https://canonical-subiquity.readthedocs-hosted.com/en/latest/explanation/zero-touch-autoinstall.html) | The one safety question before the disk is wiped; we keep it on purpose |
| U3 | `interactive-sections` lets single sections, such as `identity`, be answered on screen while the rest runs unattended | ✅ | [Autoinstall reference](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html) | No password hash in the repo |
| U4 | A Rufus stick in ISO mode is writable, so the file can be copied onto it, and the autoinstall runs from it on real hardware | 🔍 Block 6.2 | [Rufus walkthrough](https://coastipc.com/ubuntu-server-24-04-lts-yaml-installation-guide) | If it is not picked up, the normal installer runs: same answers by hand, then continue at part C |
| B7 | ⚠️ Battery charge limits on Linux (TLP) depend on the laptop vendor: ThinkPad, other Lenovo, ASUS, Huawei, LG, Samsung, Dell with kernel 6.12+, and others; check with `tlp-stat -b` | ⚠️ | [TLP battery care vendors](https://linrunner.de/tlp/settings/bc-vendors), [TLP battery care](https://linrunner.de/tlp/settings/battery.html) | `bootstrap.sh` sets 75/80 where supported and reports when not; then remove the battery if it is removable, otherwise check it at every visit (R33) |
| F1 | Inter is released under the SIL Open Font License 1.1, which allows bundling the font files with software | ✅ | [rsms/inter LICENSE](https://github.com/rsms/inter/blob/master/LICENSE.txt) | Fonts ship in `server/editor/fonts/`; nothing to install on Windows or Linux (editor change E7) |
| F2 | ffmpeg's `subtitles` filter takes a `fontsdir` option for fonts that are not installed | ✅ | [ffmpeg filters: subtitles](https://ffmpeg.org/ffmpeg-filters.html#subtitles-1) | Captions use the bundled Inter too |
