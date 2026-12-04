@echo off
title PyCoach
cd /d "%~dp0app"

where python >nul 2>nul
if errorlevel 1 goto nopython

python "%~dp0app\launcher.py" %*
if errorlevel 1 goto failed
exit /b 0

:nopython
echo.
echo   Python not found.
echo.
echo   1. Go to https://www.python.org/downloads/
echo   2. Download and install Python 3.10 or newer
echo   3. IMPORTANT: check "Add Python to PATH" before clicking Install
echo   4. Then double-click this file again
echo.
pause
exit /b 1

:failed
echo.
echo   PyCoach stopped with an error. Read the message above.
echo.
pause
exit /b 1
