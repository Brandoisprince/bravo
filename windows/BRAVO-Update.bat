@echo off
title BRAVO Updater
color 0b
echo.
echo   ====================================================
echo     BRAVO Updater  -  getting the newest build
echo   ====================================================
echo.
echo   Downloading the latest installer...
set "DEST=%TEMP%\BRAVO-install-latest.py"
curl -L -s -o "%DEST%" https://raw.githubusercontent.com/Brandoisprince/bravo/main/updates/BRAVO-install-latest.py
if not exist "%DEST%" (
  echo.
  echo   Could not download it. Check the internet connection and try again.
  echo.
  pause
  exit /b 1
)
echo   Running the installer ^(this keeps your key, memory and reports^)...
echo.
where py >nul 2>nul && ( py "%DEST%" ) || ( python "%DEST%" )
echo.
echo   All done. BRAVO is up to date. Open it on your phone.
echo   You can close this window.
pause >nul
