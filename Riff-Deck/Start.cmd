@echo off
setlocal
cd /d "%~dp0"
bin\windows\BYOBOTS.exe
if errorlevel 1 pause
