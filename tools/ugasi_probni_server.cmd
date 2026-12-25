@echo off
rem Kad pravi server radi: na Jurinom laptopu gasi probni server i probni program, mice ih iz pokretanja s Windowsima i,
rem tek kad on to potvrdi, brise njihove probne videe. Postavke (.env) ostaju, trebaju ako se server ikad postavlja ponovno.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\server\deploy\ugasi_probni_server.ps1"
pause
