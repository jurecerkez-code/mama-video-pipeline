@echo off
rem Double click after a merge: newest code, the editor's packages, graphics, Hermes' skill. Safe to run again.
cd /d "%~dp0.."
set PYTHONPATH=
git pull --ff-only || (echo Git pull nije uspio. Posalji ovaj prozor Hermesu ili Claudeu. & pause & exit /b 1)
set PY=server\.venv\Scripts\python.exe
if not exist "%PY%" set PY=server\editor\.venv\Scripts\python.exe
if not exist "%PY%" set PY=python
"%PY%" tools\update_laptop.py
pause
