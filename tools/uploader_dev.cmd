@echo off
rem The uploader, kept alive on a Windows box that also serves the pipeline.
rem Same reason as inbox_dev.cmd: nothing restarted it after the 05:25 restart.
cd /d "%~dp0..\client"
:loop
  ".venv\Scripts\python.exe" run_uploader.py >> "%LOCALAPPDATA%\MamaPipeline\uploader.log" 2>&1
  timeout /t 10 /nobreak >nul
goto loop
