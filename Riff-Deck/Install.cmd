@echo off
setlocal
cd /d "%~dp0"
set "DST=%LOCALAPPDATA%\BYOBOTS\Riff-Deck-3"
if exist "%DST%" (
 echo The destination exists. Use Start.cmd there or rename that directory before reinstalling.
 pause
 exit /b 1
)
mkdir "%DST%" || goto failed
for %%D in (bin models scripts assets) do (
 robocopy "%%D" "%DST%\%%D" /E /R:1 /W:1 /NFL /NDL /NJH /NJS >nul
 if errorlevel 8 goto failed
)
for %%F in (product.json Console.html Start.cmd Guide.pdf) do copy /Y "%%F" "%DST%" >nul || goto failed
"%DST%\bin\windows\BYOBOTS.exe" --self-test || goto failed
echo Installed in "%DST%"
call "%DST%\Start.cmd"
exit /b 0
:failed
echo Installation incomplete. See Guide.pdf and check disk space.
pause
exit /b 1
