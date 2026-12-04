"""Emporium desktop entry point (native Tk window, no browser, no server).

Run:  pythonw main.py      (no console window)
      py -3.15 main.py     (console, for logs)
Build: pyinstaller emporium.spec
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _log_path() -> Path:
    base = Path(os.environ.get("APPDATA") or Path.home()) / "Emporium" / "logs"
    base.mkdir(parents=True, exist_ok=True)
    return base / "ui.log"


def _arg_value(flag: str) -> str | None:
    """`--flag value` from argv, or None."""
    if flag in sys.argv:
        index = sys.argv.index(flag)
        if index + 1 < len(sys.argv):
            return sys.argv[index + 1]
    return None


def _say(line: str) -> None:
    """print() in a windowed exe has no stdout."""
    try:
        print(line)
    except Exception:
        pass


def main() -> int:
    smoke = "--smoke" in sys.argv
    if smoke:
        # the self test writes a save slot: keep the player's campaign untouched
        sandbox = Path(tempfile.mkdtemp(prefix="emporium-smoke-"))
        os.environ["APPDATA"] = str(sandbox)
        os.environ["EMPORIUM_LOGS"] = str(sandbox)

    from emporium_core.project.desktop.service import CampaignService
    from emporium_core.project.ui.app import EmporiumApp

    if smoke:
        from emporium_core.project.ui import dialogs as dialogs_module

        dialogs_module.AUTO_NEW_GAME = ("Кампания проверки", "medium")
    try:
        service = CampaignService()
        app = EmporiumApp(service)
    except Exception:
        log = _log_path()
        log.write_text(traceback.format_exc(), encoding="utf-8")
        if "--console" in sys.argv or not getattr(sys, "frozen", False):
            traceback.print_exc()
        else:
            _say(traceback.format_exc())
        return 2

    if smoke:
        # headless-ish self test: build every tab, advance a week, close.
        from emporium_core.project.ui.app import TAB_TITLES

        results: dict[str, str] = {}

        for tab_id in TAB_TITLES:
            try:
                app.show_tab(tab_id)
                app.update_idletasks()
                results[tab_id] = "ok"
            except Exception as exc:
                results[tab_id] = f"FAIL {exc}"
        try:
            app.views["dashboard"].pack_forget()
            app.show_tab("dashboard")
            service.next_week()
            app.refresh_all()
            app.update_idletasks()
            results["next_week"] = f"ok (week {service.campaign.week})"
        except Exception as exc:
            results["next_week"] = f"FAIL {exc}"
        try:
            from emporium_core.project.ui.widgets import asset_root, portrait_path, photo

            campaign = service.campaign
            sample = next((c.image for c in campaign.roster + campaign.market_pool if getattr(c, "image", "")), None)
            if sample and not portrait_path(sample):
                # portraits are optional in a dev tree: fall back to any shipped file
                first = next((p for p in (asset_root() / "portraits").rglob("*.jpg")), None)
                if first is not None:
                    sample = f"/portraits/{first.relative_to(asset_root() / 'portraits').as_posix()}"
            resolved = portrait_path(sample)
            results["assets"] = f"ok ({asset_root()})" if asset_root().is_dir() else "FAIL no assets dir"
            results["portrait"] = (
                f"ok ({resolved.name})" if resolved is not None else "FAIL portrait not resolved"
            )
            results["photo"] = "ok" if photo(resolved, 96) is not None else "FAIL photo decode"
        except Exception as exc:
            results["assets"] = f"FAIL {exc}"
        lines = [f"{k}: {v}" for k, v in results.items()]
        log_target = _arg_value("--smoke-log")
        log_file = Path(log_target) if log_target else (_log_path().parent / "smoke.log")
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            log_file.write_text("\n".join(lines), encoding="utf-8")
        except Exception:
            pass
        failures = [line for line in lines if "FAIL" in line]
        for line in lines:
            _say(line)
        app.destroy()
        return 1 if failures else 0

    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
