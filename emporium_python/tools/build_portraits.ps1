param(
  [int]$Limit = 0,
  [string]$Source = "e:\emporium\app\public\portraits",
  [string]$Dest = "e:\emporium\emporium_python\assets\portraits"
)
# Baseline portraits for the desktop build: WebP -> 512px JPEG (~0.27x size).
$env:PYTHONIOENCODING = "utf-8"
$code = @"
import sys
sys.path.insert(0, r'e:\emporium\emporium_python')
from pathlib import Path
from tools.portraits import build_baseline
limit = $Limit or None
build_baseline(Path(r'$Source'), Path(r'$Dest'), limit=limit)
"@
Set-Content -LiteralPath "$env:TEMP\build_portraits.py" -Value $code -Encoding UTF8
py -3.15 "$env:TEMP\build_portraits.py"
