r"""Live UI probe: open the desktop app against a throw-away %APPDATA%.

    py -3.15 tools\ui_probe.py --out .scratch\probe [--tab dashboard] [--weeks 1]

Creates a campaign without a dialog, optionally walks tabs and advances weeks, and
writes the widget tree of the current tab to `<out>/tree.txt` (runs headless-ish,
no window is left open).
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _arg(flag: str, default: str | None = None) -> str | None:
    if flag in sys.argv:
        index = sys.argv.index(flag)
        if index + 1 < len(sys.argv):
            return sys.argv[index + 1]
    return default


def main() -> int:
    out = Path(_arg("--out", str(ROOT / ".scratch" / "probe")) or "").resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ["APPDATA"] = str(out / "appdata")
    if "--keep-appdata" not in sys.argv:
        os.environ["APPDATA"] = str(Path(tempfile.mkdtemp(prefix="emporium-probe-")))

    lines: list[str] = []
    try:
        from emporium_core.project.desktop.service import CampaignService
        from emporium_core.project.ui import dialogs
        from emporium_core.project.ui.app import EmporiumApp

        dialogs.AUTO_NEW_GAME = ("Проверка", "medium")
        service = CampaignService()
        app = EmporiumApp(service)
        app.update_idletasks()
        app.deiconify()

        for tab_id in (_arg("--tabs", "") or "").split(","):
            if tab_id:
                app.show_tab(tab_id)
                app.update_idletasks()
                lines.append(f"tab {tab_id}: ok")

        target = _arg("--tab", "dashboard") or "dashboard"
        app.show_tab(target)
        app.update_idletasks()

        for _ in range(int(_arg("--weeks", "0") or "0")):
            service.next_week()
            app.refresh_all()
            app.update_idletasks()
            lines.append(f"week -> {service.campaign.week if service.campaign else '?'}")

        lines.append(f"header: {app.lbl_campaign.cget('text')} / {app.lbl_period.cget('text')} / {app.lbl_funds.cget('text')}")

        def walk(widget, depth: int = 0) -> None:
            try:
                text = widget.cget("text")
            except Exception:
                text = ""
            lines.append(f"{'  ' * depth}{widget.winfo_class()} {text!r}"[:160])
            if depth < 6:
                for child in widget.winfo_children():
                    walk(child, depth + 1)

        walk(app.views[target] if target in app.views else app)
        (out / "tree.txt").write_text("\n".join(lines), encoding="utf-8")
        app.destroy()
        return 0
    except Exception:
        (out / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
