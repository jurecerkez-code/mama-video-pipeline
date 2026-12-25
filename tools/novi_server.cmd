@echo off
rem Dvoklik na Jurinom Windows laptopu: posalje postavke, glazbu i model za slusanje na novi server i pokrene postavljanje.
rem Smije se pokrenuti vise puta: nastavi gdje je stalo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\server\deploy\novi_server.ps1"
pause
