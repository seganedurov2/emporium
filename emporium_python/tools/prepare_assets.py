# -*- coding: utf-8 -*-
"""Build 36 state icons for the Tk desktop app + the application icon.

Run:  py -3.15 tools/prepare_assets.py [--icons-only] [--force] [--portrait-limit N]

Icons are drawn with Pillow (no emoji, no font dependencies): every glyph is a
line/shape drawing on a transparent canvas, so the exe renders identically on
any Windows 11 machine without a specific font installed.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "assets" / "icons"
WEB_PORTRAITS = ROOT.parent / "app" / "public" / "portraits"
APP_PORTRAITS = ROOT / "assets" / "portraits"

GOLD = (212, 160, 23, 255)
TEXT = (232, 236, 243, 255)
MUTED = (138, 147, 166, 255)
GREEN = (63, 191, 127, 255)
RED = (224, 85, 90, 255)
BLUE = (94, 165, 255, 255)
VIOLET = (176, 132, 255, 255)

SIZE = 96


def _canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _bg(d: ImageDraw.ImageDraw, colour=GOLD) -> None:
    d.rounded_rectangle((4, 4, SIZE - 4, SIZE - 4), radius=22, outline=(colour[0], colour[1], colour[2], 120), width=4)


def _line(d, pts, colour=TEXT, width=6):
    d.line(pts, fill=colour, width=width, joint="curve")


def _poly(d, pts, colour=TEXT):
    d.polygon(pts, fill=colour)


# --- individual glyphs -------------------------------------------------------
def icon_dashboard(d):
    _bg(d, BLUE)
    for x in (18, 50):
        for y in (18, 50):
            d.rounded_rectangle((x, y, x + 28, y + 28), radius=5, fill=TEXT if (x, y) == (18, 18) else GOLD)


def icon_market(d):
    _bg(d, GOLD)
    _line(d, [(20, 66), (40, 46), (56, 60), (76, 30)], GOLD, 7)
    _poly(d, [(76, 30), (66, 30), (76, 40)], GOLD)
    _line(d, [(20, 76), (76, 76)], MUTED, 4)


def icon_venue(d):
    _bg(d, VIOLET)
    _poly(d, [(48, 18), (80, 40), (16, 40)], GOLD)
    d.rectangle((24, 40, 72, 78), fill=TEXT)
    d.rectangle((42, 56, 54, 78), fill=(20, 24, 33, 255))


def icon_staff(d):
    _bg(d, BLUE)
    d.ellipse((34, 18, 62, 46), fill=TEXT)
    d.rounded_rectangle((18, 52, 78, 80), radius=16, fill=TEXT)
    d.ellipse((22, 30, 40, 48), fill=GOLD)
    d.rounded_rectangle((12, 60, 30, 80), radius=8, fill=GOLD)


def icon_pool(d):
    _bg(d, GREEN)
    for i, x in enumerate((18, 40, 62)):
        d.ellipse((x, 20, x + 16, 36), fill=GOLD if i == 0 else TEXT)
        d.rounded_rectangle((x - 2, 40, x + 18, 62), radius=8, fill=MUTED if i else GOLD)


def icon_school(d):
    _bg(d, GOLD)
    d.rounded_rectangle((16, 46, 80, 80), radius=10, fill=GOLD)
    _poly(d, [(48, 16), (86, 40), (10, 40)], colour=TEXT)
    _line(d, [(70, 24), (70, 40)], TEXT, 5)


def icon_finance(d):
    _bg(d, GREEN)
    d.ellipse((18, 18, 78, 78), outline=GOLD, width=6)
    _line(d, [(48, 28), (48, 68)], GOLD, 6)
    _line(d, [(36, 40), (60, 40)], GOLD, 6)
    _line(d, [(36, 56), (60, 56)], GOLD, 6)


def icon_regions(d):
    _bg(d, BLUE)
    d.ellipse((14, 14, 82, 82), outline=TEXT, width=5)
    _line(d, [(48, 14), (48, 82)], TEXT, 4)
    d.ellipse((30, 24, 66, 72), outline=GOLD, width=5)


def icon_buildings(d):
    _bg(d, MUTED)
    d.rectangle((18, 34, 46, 80), fill=TEXT)
    d.rectangle((50, 18, 80, 80), fill=GOLD)
    for y in (44, 58, 72):
        d.rectangle((56, y, 74, y + 6), fill=(20, 24, 33, 255))


def icon_auction(d):
    _bg(d, GOLD)
    _line(d, [(48, 22), (48, 62)], GOLD, 8)
    _line(d, [(26, 62), (70, 62)], TEXT, 6)
    d.rectangle((36, 62, 60, 78), fill=TEXT)
    _line(d, [(34, 22), (62, 22)], GOLD, 6)


def icon_slaves(d):
    _bg(d, RED)
    d.rectangle((22, 34, 74, 78), fill=TEXT)
    _line(d, [(34, 34), (48, 18), (62, 34)], GOLD, 6)


def icon_supply(d):
    _bg(d, GREEN)
    d.rounded_rectangle((18, 36, 62, 76), radius=8, fill=GOLD)
    _line(d, [(18, 46), (62, 46)], TEXT, 5)
    _line(d, [(76, 40), (76, 70)], TEXT, 6)
    _poly(d, [(70, 64), (82, 64), (76, 74)], TEXT)


def icon_caravans(d):
    _bg(d, GOLD)
    d.rectangle((14, 34, 62, 66), fill=TEXT)
    d.rectangle((62, 44, 82, 66), fill=GOLD)
    d.ellipse((22, 60, 40, 78), fill=(20, 24, 33, 255))
    d.ellipse((58, 60, 76, 78), fill=(20, 24, 33, 255))


def icon_hospital(d):
    _bg(d, RED)
    d.rounded_rectangle((18, 18, 78, 78), radius=12, fill=TEXT)
    d.rectangle((42, 28, 54, 68), fill=RED)
    d.rectangle((28, 42, 68, 54), fill=RED)


def icon_security(d):
    _bg(d, BLUE)
    _poly(d, [(48, 14), (80, 26), (76, 58), (48, 82), (20, 58), (16, 26)], colour=TEXT)
    _poly(d, [(48, 26), (68, 33), (66, 55), (48, 70), (30, 55), (28, 33)], colour=(20, 24, 33, 255))


def icon_calendar(d):
    _bg(d, MUTED)
    d.rounded_rectangle((16, 24, 80, 80), radius=8, fill=TEXT)
    d.rectangle((16, 24, 80, 38), fill=GOLD)
    for x in (30, 46, 62):
        for y in (48, 62):
            d.rectangle((x, y, x + 8, y + 8), fill=(20, 24, 33, 255))


def icon_race(d):
    _bg(d, GREEN)
    for i, x in enumerate((16, 30, 44, 58)):
        d.rectangle((x, 30, x + 10, 60), fill=TEXT if i % 2 else (20, 24, 33, 255))
    _line(d, [(14, 66), (82, 66)], GOLD, 6)


def icon_arena(d):
    _bg(d, RED)
    d.ellipse((16, 30, 80, 78), outline=GOLD, width=6)
    _line(d, [(44, 18), (62, 54)], TEXT, 8)
    _line(d, [(62, 54), (46, 72)], TEXT, 8)


def icon_wasteland(d):
    _bg(d, MUTED)
    _poly(d, [(48, 18), (84, 78), (12, 78)], colour=TEXT)
    _poly(d, [(48, 40), (68, 70), (28, 70)], colour=(20, 24, 33, 255))


def icon_achievements(d):
    _bg(d, GOLD)
    d.ellipse((24, 18, 72, 66), fill=GOLD)
    _poly(d, [(36, 62), (60, 62), (52, 84), (44, 84)], colour=TEXT)
    d.ellipse((38, 30, 58, 50), fill=(20, 24, 33, 255))


def icon_saves(d):
    _bg(d, BLUE)
    d.rounded_rectangle((16, 16, 80, 80), radius=8, fill=TEXT)
    d.rectangle((30, 16, 66, 40), fill=GOLD)
    d.rectangle((26, 50, 70, 78), fill=(20, 24, 33, 255))
    d.rectangle((40, 22, 50, 34), fill=(20, 24, 33, 255))


def icon_settings(d):
    _bg(d, MUTED)
    d.ellipse((30, 30, 66, 66), fill=TEXT)
    d.ellipse((42, 42, 54, 54), fill=(20, 24, 33, 255))
    for i in range(8):
        a = math.pi * 2 * i / 8
        cx, cy = 48, 48
        d.rectangle((cx + 22 * math.cos(a) - 4, cy + 22 * math.sin(a) - 4, cx + 30 * math.cos(a) + 4, cy + 30 * math.sin(a) + 4), fill=GOLD)


def icon_log(d):
    _bg(d, MUTED)
    for y in (26, 40, 54, 68):
        _line(d, [(20, y), (76 if y != 54 else 60, y)], TEXT, 5)


def icon_policies(d):
    _bg(d, VIOLET)
    d.rounded_rectangle((24, 14, 72, 82), radius=6, fill=TEXT)
    for y in (30, 44, 58, 72):
        _line(d, [(34, y), (62, y)], MUTED, 4)
    d.ellipse((58, 56, 86, 84), fill=GOLD)


def icon_help(d):
    _bg(d, BLUE)
    d.ellipse((20, 20, 76, 76), outline=TEXT, width=6)
    _line(d, [(40, 38), (48, 30), (56, 38), (48, 48), (48, 54)], GOLD, 7)
    d.ellipse((44, 60, 52, 68), fill=GOLD)


ICONS_MAP = {
    "dashboard": icon_dashboard,
    "market": icon_market,
    "venue": icon_venue,
    "staff": icon_staff,
    "pool": icon_pool,
    "school": icon_school,
    "finance": icon_finance,
    "regions": icon_regions,
    "buildings": icon_buildings,
    "auction": icon_auction,
    "slaves": icon_slaves,
    "supply": icon_supply,
    "caravans": icon_caravans,
    "hospital": icon_hospital,
    "security": icon_security,
    "calendar": icon_calendar,
    "race": icon_race,
    "arena": icon_arena,
    "wasteland": icon_wasteland,
    "achievements": icon_achievements,
    "saves": icon_saves,
    "settings": icon_settings,
    "log": icon_log,
    "policies": icon_policies,
    "help": icon_help,
}


def build_icons(force: bool = False) -> int:
    ICONS.mkdir(parents=True, exist_ok=True)
    written = 0
    for name, draw_fn in ICONS_MAP.items():
        path = ICONS / f"{name}.png"
        if path.exists() and not force:
            continue
        img, d = _canvas()
        draw_fn(d)
        img.save(path)
        written += 1
    print(f"icons: {len(ICONS_MAP)} total, {written} written -> {ICONS}")
    return len(ICONS_MAP)


def build_app_icon() -> None:
    from tools.make_shortcut import build_icon  # reuse the styled E tile

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    build_icon()


def _has_cli_icon(force: bool) -> bool:
    from tools.make_shortcut import ICO

    return ICO.exists() and not force


def main(argv: list[str]) -> int:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    force = "--force" in argv
    limit = None
    if "--portrait-limit" in argv:
        limit = int(argv[argv.index("--portrait-limit") + 1])
    build_icons(force=force)
    if not _has_cli_icon(force):
        build_app_icon()
    if "--icons-only" not in argv:
        from tools.portraits import build_baseline

        build_baseline(WEB_PORTRAITS, APP_PORTRAITS, limit=limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

