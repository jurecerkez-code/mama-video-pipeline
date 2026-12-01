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

Without Windows: open `ui/index.html` in a browser; a stand in answers instead of Python (`?screen=series` jumps to a screen).

```
client/
  mama_uploader/
    main.py          tray app, starts the watcher and UI
    detect.py        drive polling, DJI clip discovery, D1 grouping by time gaps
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
    awake.py         SetThreadExecutionState keep awake
    report.py        report to the server at start and hourly (Block 5.4)
    update.py        remote update with hash check and fallback (Block 5.4)
  dev_upload.py      CLI: upload a folder as a package (phase 4 test tool)
  install.ps1        install to %LOCALAPPDATA%\MamaUploader, Startup shortcut, write client.toml
  client.toml.example
```

Build: GitHub Actions on `windows-latest`, PyInstaller one file `MamaUploader.exe`, attached to a GitHub release.

Facts to confirm on the first real camera test (Block 5.3): drive label, folder under `DCIM`, clip file names, presence of sidecar files (such as `.LRF`), file timestamps.
