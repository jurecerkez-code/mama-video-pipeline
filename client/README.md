# Client: Mama Uploader (Windows)

To be built in phase 5 (see `docs/IMPLEMENTATION_PLAN.md`). Behaviour: `docs/ARCHITECTURE.md` section 2. Screen texts: `docs/UX_COPY_HR.md`, nothing else is shown to mom.

```
client/
  mama_uploader/
    main.py          tray app, starts the watcher and UI
    detect.py        drive polling, DJI clip discovery, D1 grouping by time gaps
    package.py       local copy, SHA 256 verify, manifest, state.json, pending queue
    upload.py        resumable chunked upload, finalize, receipt
    wipe.py          delete camera files whose hashes are in a receipt
    ui.py            pywebview window, JS API (pick file, send, progress)
  ui/
    index.html       screens E1 to E6 as one page (DESIGN.md, UX_COPY_HR.md)
    DESIGN.md        tokens and layout, from nutricentarzg.com
    fonts/           Google Sans, bundled (licence checked in Block 5.2, FACTS W5)
    awake.py         SetThreadExecutionState keep awake
    report.py        report to the server at start and hourly (Block 5.4)
    update.py        remote update with hash check and fallback (Block 5.4)
  dev_upload.py      CLI: upload a folder as a package (phase 4 test tool)
  install.ps1        install to %LOCALAPPDATA%\MamaUploader, Startup shortcut, write client.toml
  client.toml.example
```

Build: GitHub Actions on `windows-latest`, PyInstaller one file `MamaUploader.exe`, attached to a GitHub release.

Facts to confirm on the first real camera test (Block 5.3): drive label, folder under `DCIM`, clip file names, presence of sidecar files (such as `.LRF`), file timestamps.
