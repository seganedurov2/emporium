"""Render the desktop UI to PNG for visual QA.

The capture path is `ImageGrab` on the window's own screen rectangle: Tk 8.6 has no
`photo copy` from a window, so the in-process snapshot trick does not exist. That
means this tool needs an interactive session (it produced black frames when the
desktop was attached to a different session, RDP-detached, or when the window was
not mapped yet — the pump+topmost dance below is what fixed the black frames).

Run:  py -3.15 tools/render.py [--out DIR] [--tabs dashboard,market] [--dialog]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from emporium_core.desktop.service import CampaignService  # noqa: E402
from emporium_core.ui import dialogs as dialogs_module  # noqa: E402
from emporium_core.ui.app import EmporiumApp, TAB_TITLES  # noqa: E402

dialogs_module.AUTO_NEW_GAME = ("Синдикат «Новый рассвет»", "medium")

TITLEBAR = 32


def pump(root, seconds: float = 0.5) -> None:
    """Let Tk build and paint: `update()` alone can return before the first map."""
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.01)
    root.update_idletasks()


def snapshot(widget, titlebar: int = TITLEBAR):
    """Screen pixels of a mapped window (title bar included)."""
    from PIL import ImageGrab

    widget.update_idletasks()
    root = widget.winfo_toplevel()
    if widget is root:
        x, y = root.winfo_rootx(), root.winfo_rooty() - titlebar
        height = root.winfo_height() + titlebar
    else:
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        height = widget.winfo_height() + titlebar
    width = widget.winfo_width()
    if width < 8 or height < 8:
        return None
    return ImageGrab.grab(bbox=(x, y, x + width, y + height), all_screens=True)


def build_app() -> EmporiumApp:
    service = CampaignService()
    service.new_game("Синдикат «Новый рассвет»", "medium")
    for index, char in enumerate(list(service.campaign.market_pool)[:5]):
        service.hire(char.id, "pleasure_house" if index < 3 else "strip_club")
    service.next_week()
    app = EmporiumApp(service, start=False)
    app.deiconify()
    app.geometry("1500x900+40+20")
    app.start_session()
    app.lift()
    app.attributes("-topmost", True)
    pump(app, 1.2)
    app.attributes("-topmost", False)
    app.focus_force()
    pump(app, 0.4)
    return app


def main(argv: list[str]) -> int:
    out_dir = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path(r"E:\emporium\.scratch\shots2")
    out_dir.mkdir(parents=True, exist_ok=True)
    app = build_app()

    if "--dialog" in argv:
        from emporium_core.ui.dialogs import NewGameDialog

        dialog = NewGameDialog(app, app.theme)
        dialog.geometry("+220+160")
        pump(dialog, 0.6)
        image = snapshot(dialog)
        if image is not None:
            image.save(out_dir / "dialog-new-game.png")
            print("saved dialog", image.size)
        else:
            print("no pixel path for dialog")
        return 0

    wanted = None
    if "--tabs" in argv:
        wanted = [t.strip() for t in argv[argv.index("--tabs") + 1].split(",") if t.strip()]
    tabs = wanted or list(TAB_TITLES)
    saved = 0
    for tab_id in tabs:
        app.show_tab(tab_id)
        pump(app, 0.45)
        image = snapshot(app)
        if image is None:
            print(f"SKIP {tab_id}: no pixel path")
            break
        image.save(out_dir / f"{tab_id}.png")
        saved += 1
        print("saved", tab_id, image.size)
    app.destroy()
    return 0 if saved else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
