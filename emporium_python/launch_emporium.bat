@echo off
chcp 65001 >nul
title Emporium offline launcher

cd /d "%~dp0"

echo.
echo  ========================================
echo    EMPORIUM - Global Syndicate
echo  ========================================
echo.
echo  Modes:
echo    [1] Desktop (Tk, no browser, no server) - требует Tkinter в Python
echo    [2] Web (Flask + browser, http://127.0.0.1:1443) - рекомендуется для офлайн
echo    [3] Build exe (PyInstaller)
echo    [0] Exit
echo.
set /p choice="Select mode: "

if "%choice%"=="1" goto desktop
if "%choice%"=="2" goto web
if "%choice%"=="3" goto build
if "%choice%"=="0" goto end

:desktop
echo Starting desktop app...
pythonw main.py
goto end

:web
echo Starting Flask web server...
echo Open http://127.0.0.1:1443 in your browser
python -m app.main
goto end

:build
echo Building with PyInstaller...
pyinstaller emporium.spec
goto end

:end
pause
