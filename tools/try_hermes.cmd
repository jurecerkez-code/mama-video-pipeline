@echo off
rem One recording through Hermes with the newest code, in a folder of its own. Mails nobody, does not touch the
rem running pipeline. Takes about an hour; the window can stay in the background.
set REPO=%USERPROFILE%\mama-video-pipeline
set TEST=%USERPROFILE%\mama-hermes-test
set BRANCH=origin/claude/self-running-system
set PYTHONPATH=
git -C "%REPO%" fetch origin || goto bad
git -C "%REPO%" rev-parse --verify -q %BRANCH% >nul || set BRANCH=origin/main
if exist "%TEST%\.git" (git -C "%TEST%" checkout -q -f --detach %BRANCH%) else (git -C "%REPO%" worktree add --detach "%TEST%" %BRANCH%)
if errorlevel 1 goto bad
set MAMA_REPO=%REPO%
set PY=%REPO%\server\.venv\Scripts\python.exe
if not exist "%PY%" set PY=python
"%PY%" "%TEST%\tools\try_hermes.py"
pause
exit /b
:bad
echo Nije uspjelo preuzeti kod. Posalji sliku ovog prozora.
pause
