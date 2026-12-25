@echo off
rem Double click after a merge: newest code, the editor's packages, graphics, Hermes' skill. Safe to run again.
cd /d "%~dp0.."
set PYTHONPATH=
rem tools/profile.py leaves a copy of the skill and the model names here; with that copy changed git pull refuses.
git checkout -q -- server/hermes/profile
git pull --ff-only || (echo Git pull nije uspio. Posalji ovaj prozor Hermesu ili Claudeu. & pause & exit /b 1)
set PY=server\.venv\Scripts\python.exe
if not exist "%PY%" set PY=server\editor\.venv\Scripts\python.exe
if not exist "%PY%" set PY=python
rem What the server needs first: without it the next line could not even start.
"%PY%" -m pip install -q -r server\requirements.txt
"%PY%" tools\update_laptop.py
pause
