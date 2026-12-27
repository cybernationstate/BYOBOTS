@echo off
setlocal
cd /d "%~dp0"
bin\windows\Sota.exe
if errorlevel 1 pause
