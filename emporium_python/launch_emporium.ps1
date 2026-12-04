$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

Write-Host "========================================" -ForegroundColor DarkYellow
Write-Host "  EMPORIUM - Global Syndicate" -ForegroundColor DarkYellow
Write-Host "========================================" -ForegroundColor DarkYellow
Write-Host ""
Write-Host "Modes:" -ForegroundColor Cyan
Write-Host "  [1] Desktop (Tk, no browser, no server)" -ForegroundColor White
Write-Host "  [2] Web (Flask + browser, http://127.0.0.1:1443)" -ForegroundColor White
Write-Host "  [3] Build exe (PyInstaller)" -ForegroundColor White
Write-Host "  [0] Exit" -ForegroundColor White
Write-Host ""

$choice = Read-Host "Select mode"

Set-Location $PSScriptRoot

switch ($choice) {
    "1" {
        Write-Host "Starting desktop app..." -ForegroundColor Green
        pythonw main.py
    }
    "2" {
        Write-Host "Starting Flask web server..." -ForegroundColor Green
        Write-Host "Open http://127.0.0.1:1443 in your browser" -ForegroundColor Cyan
        python -m app.main
    }
    "3" {
        Write-Host "Building with PyInstaller..." -ForegroundColor Green
        pyinstaller emporium.spec
    }
    "0" {
        exit 0
    }
    default {
        Write-Host "Invalid choice" -ForegroundColor Red
    }
}
