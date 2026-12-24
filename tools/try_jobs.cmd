@echo off
rem Whole jobs (recipe, series, single) through the real pipeline with the newest code, in a folder of its own. Mails nobody and
rem does not touch the running pipeline. Jobs: %USERPROFILE%\golden\proba\<name>\posao.json (see tools\try_jobs.py).
rem try_jobs.cmd [branch]     another branch instead of main
set REPO=%USERPROFILE%\mama-video-pipeline
set TEST=%USERPROFILE%\mama-hermes-test
set BRANCH=origin/main
if not "%~1"=="" set BRANCH=origin/%~1
set PYTHONPATH=
git -C "%REPO%" fetch origin || goto bad
if exist "%TEST%\.git" (git -C "%TEST%" checkout -q -f --detach %BRANCH%) else (git -C "%REPO%" worktree add --detach "%TEST%" %BRANCH%)
if errorlevel 1 goto bad
set MAMA_REPO=%REPO%
set PY=%REPO%\server\.venv\Scripts\python.exe
if not exist "%PY%" set PY=python
"%PY%" "%TEST%\tools\try_jobs.py" "%USERPROFILE%\golden\proba"
pause
exit /b
:bad
echo Nije uspjelo preuzeti kod. Posalji sliku ovog prozora.
pause
