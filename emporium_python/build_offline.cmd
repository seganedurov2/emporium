@echo off
rem Double-click build: offline Windows 11 folder build of Emporium.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_offline.ps1" %*
if errorlevel 1 (
    echo.
    echo BUILD FAILED
) else (
    echo.
    echo Build finished: dist\Emporium
)
pause
