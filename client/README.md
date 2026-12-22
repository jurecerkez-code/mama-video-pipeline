# Client: Mama Uploader (Windows)

Built in phase 5 (see `docs/IMPLEMENTATION_PLAN.md`). Behaviour: `docs/ARCHITECTURE.md` section 2. Screen texts: `docs/UX_COPY_HR.md`, nothing else is shown to mom. Look: `ui/DESIGN.md` (decision D13).

## Try the window now (demo mode)

The window is built ahead of Block 5.1: it runs with 8 fake clips and a simulated send, so every screen can be clicked through without a camera or a server. On your Windows laptop (Python 3.12 from Block 0.2), PowerShell:

```powershell
cd $HOME\mama-video-pipeline
git pull
py -3.12 -m venv client\.venv
client\.venv\Scripts\pip install -r client\requirements.txt
cd client
.venv\Scripts\python -m mama_uploader --demo
```

What to try: the greeting matches the time of day; drag a `.docx` from Documents onto a text field; "Odaberi datoteku" opens the normal Open dialog; a `.pdf` gives the red line; "Želim sama povezati" shows the parts with their recording times; Pošalji shows the moving bar, then "Hvala ti, mama!" with a sound. The package it would send is written to `%TEMP%\mama-uploader-demo\<id>\` (`manifest.json` and `prilozi\`). `--debug` opens the developer tools.

## Try camera detection (a USB stick as the camera)

The app now starts hidden and opens its window by itself when the camera appears (Block 5.1, first part). Copying to the laptop and uploading come next; until then Pošalji still simulates sending, but the package in Temp holds the real clips' hashes.

1. Make a fake Pocket 3 on any USB stick (replace `E:` with the stick's letter and the source with any short `.mp4`):

   ```powershell
   mkdir E:\DCIM\DJI_001
   copy "<any short video>.mp4" E:\DCIM\DJI_001\DJI_20261201143200_0001_D.MP4
   copy "<another short video>.mp4" E:\DCIM\DJI_001\DJI_20261201144100_0002_D.MP4
   ```

   Named like the Pocket 3's files, the stick counts as the camera without `dev_mode`. With `dev_mode = true` in `client\client.toml` (copy it from `client.toml.example`) any `DCIM` folder with `.mp4` files counts too.
2. Unplug the stick. Start the app without `--demo`: nothing appears.

   ```powershell
   cd $HOME\mama-video-pipeline\client
   .venv\Scripts\python -m mama_uploader
   ```
3. Plug the stick in: within about 2 seconds the window opens with "2 snimke" and their real lengths; "Želim sama povezati" shows 14:32 and 14:41.
4. Pull the stick out before sending: the window disappears. Plug it in again: it opens fresh. The window's X and "U redu" only hide it; Ctrl+C in PowerShell stops the app.

Ignored on purpose: a stick without `DCIM\DJI_...`, a phone, `.LRF` and `.SRT` files.

## Send for real to an inbox on your laptop (Block 4.1)

1. The inbox (keep this PowerShell window open):

   ```powershell
   cd $HOME\mama-video-pipeline\server
   py -3.12 -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   .venv\Scripts\python mamactl.py device add jure-laptop --client-toml ..\client\client.toml   # writes the token for the app, never printed
   .venv\Scripts\python mamactl.py dev                        # inbox on http://127.0.0.1:8787
   ```
2. `client\client.toml` now holds the server address and the token. Restart the app.
3. Plug the camera or the test stick, choose, Pošalji. The clips are copied to `Videos\Nutricentar\<date_time>\` and checked, uploaded in 8 MB pieces that resume after a drop, and the server's receipt is compared with the laptop's hashes. Without a token the app still only simulates sending; with the inbox off it shows "Snimke su sigurno spremljene na laptopu".
4. `.venv\Scripts\python mamactl.py jobs` shows the job as `received`; its folder `%LOCALAPPDATA%\mama-pipeline\data\jobs\<id>\package\` (clips, `prilozi\`, `manifest.json`, `skripta.txt`) is where the worker and Hermes take over (Blocks 2.1 and 3.1). The camera is wiped after the receipt only when `client.toml` has `wipe_camera = true` (decision D2); it is off unless set, so the test stick stays as it is.

## Install it like on mom's laptop (the exe)

GitHub builds `MamaUploader.exe` on a `client-v*` tag (a release) or by hand (Actions, "Client build", Run workflow). To try the newest build:

```powershell
gh run download -R jurecerkez-code/mama-video-pipeline -n MamaUploader -D $HOME\Downloads\MamaUploader
cd $HOME\Downloads\MamaUploader
powershell -ExecutionPolicy Bypass -File client\install.ps1 -Token <token> -Server http://127.0.0.1:8787
```

`install.ps1` copies the exe to `%LOCALAPPDATA%\MamaUploader`, writes `client.toml`, puts it in Startup (`--background`: hidden, waiting for the camera) and "Nutricentar" on the desktop; a click on that icon opens the window at any time. It prints the Windows version and whether WebView2 is there. Run it again to update; `-Uninstall` stops it and takes it out of Startup. Only one copy runs at a time, so stop the dev copy first (`install-dev.ps1 -Remove`).

## Updates and reports from a distance (Block 5.4)

The installed exe reports to the server one minute after start and every hour (version, packages still on the laptop, free disk, the last update result, its last 50 log lines) and updates itself while idle:

1. Raise `__version__` in `mama_uploader/__init__.py`, commit, push a tag `client-v<that version>`. GitHub builds the exe and attaches it with its SHA 256 to the release.
2. On the server: `mamactl client sync` (the daily `mamactl maintenance --apply` does it too).
3. Within the hour the app downloads it, checks the hash, waits until no window is open and nothing is being sent, and restarts as the new version. If the new version does not start within a minute, the old one stays and `mamactl devices` shows why.

Started from source (`python -m mama_uploader`) it only reports; updates are for the installed exe.

## Let it start with Windows (Jure's laptop, from source)

```powershell
cd $HOME\mama-video-pipeline\client
powershell -ExecutionPolicy Bypass -File install-dev.ps1
```

It puts "Mama Uploader (dev)" in your Startup folder and starts it now, without a console. From then on plugging in the camera or the test stick opens the window, also after a reboot. Only one copy runs at a time. `-Stop` stops it, `-Remove` stops it and removes it from Startup. On mom's laptop the same job is done by `install.ps1` with the exe (Block 5.2).

If nothing opens: `.venv\Scripts\python -m mama_uploader --check` prints every drive it sees and whether one is the camera, and the app writes what it does to `%LOCALAPPDATA%\MamaUploader\mama_uploader.log` (also shown in PowerShell).

Without Windows: open `ui/index.html` in a browser; a stand in answers instead of Python (`?screen=series` jumps to a screen).

```
client/
  mama_uploader/
    main.py          tray app, starts the watcher and UI
    detect.py        drive polling every 2 s, Pocket 3 by its folders (cable or card reader), clips in recording order, sidecars (done, tested)
    mp4.py           clip length from the MP4 header, no ffmpeg needed (done, tested)
    config.py        client.toml
    log.py           %LOCALAPPDATA%\MamaUploader\mama_uploader.log
    single.py        only one watching copy at a time (Windows named mutex)
    package.py       manifest (done, tested); local copy, SHA 256 verify, state.json, pending queue (Block 5.1)
    upload.py        resumable chunked upload, finalize, receipt
    wipe.py          delete camera files whose hashes are in a receipt
    ui.py            pywebview window, JS API (pick file, send, progress), drop handling
    greeting.py      greeting by the clock, question of the day, Croatian counts
    files.py         which dropped or chosen files are taken (.docx, .txt)
    demo.py          fake clips and simulated sending (until Block 5.1)
    __main__.py      python -m mama_uploader --demo
  ui/
    index.html       screens as one page (DESIGN.md, UX_COPY_HR.md), app.css, app.js, logo.png
    DESIGN.md        tokens and layout, from nutricentarzg.com
    fonts/           Google Sans, bundled (SIL Open Font License, FACTS W5)
  requirements.txt pywebview
    awake.py         SetThreadExecutionState keep awake (not built yet, Block 5.2)
    report.py        report to the server at start and hourly (Block 5.4)
    update.py        remote update with hash check and fallback (Block 5.4)
  dev_upload.py      CLI: upload a folder as a package (phase 4 test tool)
  install-dev.ps1    Jure's laptop now: start with Windows from the venv, -Stop, -Remove
  install.ps1        install to %LOCALAPPDATA%\MamaUploader, Startup shortcut, write client.toml
  client.toml.example   server_url, device_token, dev_mode, wipe_camera
```

Build: GitHub Actions on `windows-latest`, PyInstaller one file `MamaUploader.exe`, attached to a GitHub release.

Facts to confirm on the first real camera test (Block 5.3): drive label, folder under `DCIM`, clip file names, presence of sidecar files (such as `.LRF`), file timestamps.
