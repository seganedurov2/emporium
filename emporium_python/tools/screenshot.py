"""Capture the desktop window (one PNG per tab) for visual QA.

Run:  py -3.15 tools/screenshot.py [--out DIR] [--tabs dashboard,market]

Uses Pillow's ImageGrab on the window's own geometry, so it needs an interactive
session (it does not work over a service/RDP-detached desktop).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from emporium_core.project.desktop.service import CampaignService  # noqa: E402
from emporium_core.project.ui.app import EmporiumApp, TAB_TITLES  # noqa: E402


def main(argv: list[str]) -> int:
    from PIL import ImageGrab

    out_dir = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path(r"E:\emporium\.scratch\shots")
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = None
    if "--tabs" in argv:
        wanted = [t.strip() for t in argv[argv.index("--tabs") + 1].split(",") if t.strip()]

    service = CampaignService()
    service.new_game("Синдикат «Новый рассвет»", "medium")
    # a couple of hires so the roster is not empty in the shots
    for char in list(service.campaign.market_pool)[:3]:
        service.hire(char.id, "pleasure_house")
    service.next_week()

    app = EmporiumApp(service, start=False)
    app.start_session()
    app.geometry("1500x940+40+30")
    app.update()
    time.sleep(0.6)

    tabs = wanted or list(TAB_TITLES)
    saved: list[str] = []

    def shoot(tab_id: str) -> None:
        app.show_tab(tab_id)
        app.update_idletasks()
        app.update()
        time.sleep(0.25)
        x = app.winfo_rootx()
        y = app.winfo_rooty()
        w = app.winfo_width()
        h = app.winfo_height()
        image = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)
        path = out_dir / f"{tab_id}.png"
        image.save(path)
        saved.append(str(path))

    for tab_id in tabs:
        try:
            shoot(tab_id)
        except Exception as exc:  # a broken tab must not stop the capture run
            print(f"FAIL {tab_id}: {exc}")

    print("\n".join(saved))
    app.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
