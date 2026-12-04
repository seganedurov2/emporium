# -*- coding: utf-8 -*-
"""Render a tab and save a PNG — visual QA without a screenshot tool.

    py -3.15 tools/snap.py --out .scratch/snap.png --tab dashboard [--weeks 3]
                           [--appdata DIR] [--python PATH_TO_PYTHON]

Needs an interactive desktop session (Tk opens a real window briefly); nothing is
left running. Pass --python to use the interpreter that has customtkinter/Pillow.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INNER = r'''
import os, sys, time
from pathlib import Path
sys.path.insert(0, r"{root}")
os.environ["APPDATA"] = r"{appdata}"
out = Path(r"{out}")
out.parent.mkdir(parents=True, exist_ok=True)

from emporium_core.project.desktop.service import CampaignService
from emporium_core.project.ui import dialogs
from emporium_core.project.ui.app import EmporiumApp
from PIL import ImageGrab

dialogs.AUTO_NEW_GAME = ("Отчётная кампания", "medium")
service = CampaignService()
app = EmporiumApp(service)
app.update_idletasks()
app.geometry("1440x900+20+20")
for _ in range({weeks}):
    try:
        service.next_week()
    except Exception as exc:
        print("week failed:", exc)
app.show_tab({tab!r})
for _ in range(6):
    app.update()
    time.sleep(0.25)
x, y = app.winfo_rootx(), app.winfo_rooty()
w, h = app.winfo_width(), app.winfo_height()
img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
img.save(out)
print(f"saved {{w}}x{{h}} -> {{out}}")
app.destroy()
'''


def _opt(argv: list[str], flag: str, default: str) -> str:
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv: list[str]) -> int:
    out = Path(_opt(argv, "--out", str(ROOT / ".scratch" / "snap.png"))).resolve()
    appdata = Path(_opt(argv, "--appdata", str(ROOT / ".scratch" / "snap-appdata"))).resolve()
    python = _opt(argv, "--python", sys.executable)
    code = INNER.format(
        root=str(ROOT),
        appdata=str(appdata),
        out=str(out),
        tab=_opt(argv, "--tab", "dashboard"),
        weeks=int(_opt(argv, "--weeks", "0")),
    )
    result = subprocess.run(
        [python, "-c", code], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    print(result.stdout.strip())
    if result.returncode != 0:
        print(result.stderr[-3000:])
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
