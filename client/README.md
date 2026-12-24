# Nutricentar, mom's program (Windows)

What it does and which file does what: [ARCHITECTURE, section 2](../docs/ARCHITECTURE.md#2-her-program). Every word on its screens: [UX_COPY_HR](../docs/UX_COPY_HR.md). Look: [ui/DESIGN.md](ui/DESIGN.md). Installing it on mom's laptop: [POSTAVLJANJE, part 2](../POSTAVLJANJE.md#2-mamin-laptop).

## Look at the window without a camera and a server

On Windows with Python 3.12, in PowerShell:

```powershell
cd $HOME\mama-video-pipeline
py -3.12 -m venv client\.venv
client\.venv\Scripts\pip install -r client\requirements.txt
cd client
.venv\Scripts\python -m mama_uploader --demo
```

Eight invented clips and a send that is only played back. `--debug` opens the developer tools. Without Windows: open `client/ui/index.html` in a browser.

## Try it with a USB stick instead of the camera

A stick with `DCIM\DJI_001\DJI_20261201143200_0001_D.MP4` (any short video under that name) counts as the Pocket 3. Start the program without `--demo`, plug the stick in, and the window opens. To send for real, start an inbox on the same computer (`mamactl device add jure-laptop --client-toml client/client.toml`, then `mamactl dev`). The stick is never emptied unless `client.toml` says `wipe_camera = true`; `install.ps1` writes that on mom's laptop.

## A new version

Raise the number in [`mama_uploader/__init__.py`](mama_uploader/__init__.py). After the merge GitHub builds the exe on Windows, installs it there with the same line mom's laptop gets, lets it update itself, and publishes the release. The server takes it the next night, and her laptop switches when nobody uses the program. If the new one does not start within three minutes, the old one stays and `mamactl devices` says so.

A version that starts but does not work well: publish the old code again under a higher number. Going back to a lower number is refused on purpose.
