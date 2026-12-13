@echo off
rem The inbox, kept alive on a Windows box that also serves the pipeline.
rem Windows Update restarted this laptop at 05:25 on 13 Dec and left the inbox dead;
rem the loop restarts it ten seconds after any exit, and Startup runs this at logon.
cd /d "%~dp0..\server"
set PYTHONPATH=%CD%
:loop
  ".venv\Scripts\python.exe" mamactl.py dev >> "%LOCALAPPDATA%\MamaPipeline\inbox.log" 2>&1
  timeout /t 10 /nobreak >nul
goto loop
