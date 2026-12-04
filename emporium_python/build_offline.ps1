# Build the offline Windows 11 copy of Emporium (folder build, no console).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File build_offline.ps1
#   ... -PythonExe "C:\Python315\python.exe"   # another interpreter
#   ... -SkipAppData                            # no prebuilt %APPDATA% cache
#   ... -NoZip                                  # leave dist\Emporium only
#   ... -Quick                                  # repackage without rebuilding the exe
#
# Result:  dist\Emporium\            (this folder is the offline game)
#          dist\Emporium-offline-win64.zip   (game folder + portable %APPDATA% template)
#          dist\SHA256.txt
#
# The generic offline package format:
#   app\                        -> copy to %LOCALAPPDATA%\Programs\Emporium
#   Прочти меня.txt
#   appdata\                    -> copy to %APPDATA%  (cache\, saves\, logs\)
#   Start Emporium.cmd
# The %APPDATA% template already contains the rendered portrait cache, so the
# player's first start needs no image decoding at all.
#
# The whole build stays offline: packages must already be installed for the
# chosen interpreter (PIP_NO_INDEX is set so nothing is fetched by accident).
param(
    [string]$PythonExe = "",
    [string]$Version = "",
    [switch]$SkipAppData,
    [switch]$NoZip,
    [switch]$KeepBuild,
    [switch]$Quick  # skip the PyInstaller step, repackage the existing dist\Emporium
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$env:PIP_NO_INDEX = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$env:PYTHONIOENCODING = "utf-8"

if (-not $PythonExe) {
    $PythonExe = (py -3.15 -c "import sys; print(sys.executable)")
}
if (-not (Test-Path $PythonExe)) { throw "python not found: $PythonExe" }

function Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "   $text" -ForegroundColor DarkGray }

Step "Interpreter"
$PyVersion = & $PythonExe -c "import sys; print(sys.version.split()[0])"
Ok "$PythonExe  (Python $PyVersion)"
& $PythonExe -c "import tkinter, customtkinter, PIL, pydantic, cryptography, PyInstaller; print('   deps ok')"
if ($LASTEXITCODE -ne 0) { throw "offline build dependencies are missing (see requirements-build.txt)" }

Step "Version"
if (-not $Version) {
    $Version = (& $PythonExe -c "import sys; sys.path.insert(0, r'$Root'); from emporium_core import __version__; print(__version__)").Trim()
}
& $PythonExe tools\write_version.py --version $Version
Ok "version $Version"

Step "Assets (icons + app icon)"
$missingIcons = -not (Test-Path "assets\icons\dashboard.png")
$missingIco = -not (Test-Path "assets\emporium.ico")
$portraitsPresent = (Get-ChildItem "assets\portraits" -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count -gt 0
if ($missingIcons -or $missingIco -or -not $portraitsPresent) {
    & $PythonExe tools\prepare_assets.py
    if ($LASTEXITCODE -ne 0) { throw "prepare_assets failed (icons/portraits)" }
} else {
    Ok "icons and portraits present"
}
$portraitCount = (Get-ChildItem "assets\portraits" -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count
if ($portraitCount -eq 0) { throw "assets\portraits is empty: source portraits not found" }
Ok "$portraitCount portrait files"

Step "PyInstaller"
if ($Quick) {
    Ok "skipped (-Quick): repackaging existing $Root\dist\Emporium"
} else {
    $pyinstallerArgs = @("-m", "PyInstaller", "emporium.spec", "--noconfirm", "--distpath", "dist", "--workpath", "build")
    if (-not $KeepBuild) { $pyinstallerArgs += "--clean" }
    # native programs print through redirected stdout: keep the build log on disk
    & $PythonExe @pyinstallerArgs *> (Join-Path $Root "dist\pyinstaller.log")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed - see dist\pyinstaller.log" }
}
$Dist = Join-Path $Root "dist\Emporium"
$Exe = Join-Path $Dist "Emporium.exe"
if (-not (Test-Path $Exe)) { throw "exe not produced: $Exe" }
Ok ("{0:N1} MB, {1} files" -f ((Get-ChildItem $Dist -Recurse -File | Measure-Object Length -Sum).Sum / 1MB),
                                     (Get-ChildItem $Dist -Recurse -File | Measure-Object).Count)

Step "Smoke test (fresh %APPDATA%, all tabs, one week, portraits)"
$smokeLog = Join-Path $Dist "smoke.log"
if (Test-Path $smokeLog) { Remove-Item $smokeLog -Force }
$smoke = Start-Process -FilePath $Exe -ArgumentList "--smoke", "--smoke-log", $smokeLog -PassThru -Wait
if (-not (Test-Path $smokeLog)) { throw "smoke test produced no log (exit $($smoke.ExitCode))" }
Get-Content $smokeLog | ForEach-Object { Ok $_ }
if ($smoke.ExitCode -ne 0) { throw "smoke test failed (exit $($smoke.ExitCode)) - see $smokeLog" }
Remove-Item $smokeLog -Force
Ok "smoke ok"

if (-not $SkipAppData) {
    Step "Prebuilt %APPDATA%\Emporium (portrait cache)"
    $template = Join-Path $Root "dist\appdata"
    if (Test-Path $template) { Remove-Item $template -Recurse -Force }
    # portrait_cache resolves paths from APPDATA on first use: a short-lived
    # interpreter may carry the parent's APPDATA, so pass it explicitly
    $env:APPDATA = $template
    & $PythonExe tools\prewarm_appdata.py --out $template
    if ($LASTEXITCODE -ne 0) { throw "prewarm_appdata failed" }
} else {
    $template = $null
}

Step "Offline instructions"
$readme = Join-Path $Root "offline\README.txt"
if (Test-Path $readme) {
    Copy-Item $readme (Join-Path $Dist "Прочти меня.txt") -Force
    Ok "Прочти меня.txt -> $Dist"
}

Step "Offline package"
$Package = Join-Path $Root "dist\package"
if (Test-Path $Package) { Remove-Item $Package -Recurse -Force }
$AppDir = Join-Path $Package "app"
New-Item -ItemType Directory -Path $AppDir -Force | Out-Null
Copy-Item (Join-Path $Dist "*") $AppDir -Recurse -Force
Copy-Item (Join-Path $Root "offline\README.txt") (Join-Path $Package "Прочти меня.txt") -Force
Copy-Item (Join-Path $Root "offline\Start Emporium.cmd") (Join-Path $Package "Start Emporium.cmd") -Force
if (-not $SkipAppData -and (Test-Path $template)) {
    Copy-Item $template (Join-Path $Package "appdata") -Recurse -Force
}
Ok "package -> $Package"

if (-not $NoZip) {
    Step "Zip"
    $zip = Join-Path $Root "dist\Emporium-offline-win64.zip"
    if (Test-Path $zip) { Remove-Item $zip -Force }
    Compress-Archive -Path (Join-Path $Package "*") -DestinationPath $zip -CompressionLevel Optimal
    $sizeMb = (Get-Item $zip).Length / 1MB
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash
    $lines = @(
        "Emporium $Version offline build",
        ("zip    : {0}  ({1:N1} MB)" -f (Split-Path -Leaf $zip), $sizeMb),
        "sha256 : $hash",
        "python : $PyVersion",
        "built  : $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    )
    $lines | Set-Content -LiteralPath (Join-Path $Root "dist\SHA256.txt") -Encoding UTF8
    $lines | ForEach-Object { Write-Host "   $_" -ForegroundColor Green }
}

Step "Done"
Ok "game folder : $Dist"
Ok "package     : $Package"
if (-not $NoZip) { Ok "archive     : dist\Emporium-offline-win64.zip" }
