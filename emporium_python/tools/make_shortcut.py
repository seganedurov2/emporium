# -*- coding: utf-8 -*-
"""Create the Emporium desktop shortcut + .ico for the Python port.

Portrait background, gold serif E, one shortcut that starts the Flask app and
opens the browser. Run:  py -3.15 tools/make_shortcut.py
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ICO = ASSETS / "emporium.ico"
LAUNCHER = ASSETS / "launch_emporium.vbs"
DESKTOP = Path(os.path.expanduser("~/Desktop"))
SHORTCUT_NAME = "Эмпориум.lnk"
URL = "http://127.0.0.1:8000/"
PORTRAIT_DIR = ROOT.parent / "app" / "public" / "portraits" / "99_CEO" / "women"

BG = (11, 13, 18)
GOLD = (212, 160, 23)
LIGHT = (232, 236, 243)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("seguisb.ttf", "seguibl.ttf", "arialbd.ttf"):
        path = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _portrait_image() -> Image.Image | None:
    """Use a CEO portrait as the card background when one exists."""
    if not PORTRAIT_DIR.is_dir():
        return None
    files = sorted(PORTRAIT_DIR.glob("*.webp"))
    if not files:
        return None
    img = Image.open(files[0]).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = int((h - side) * 0.12)
    return img.crop((left, top, left + side, top + side))


def _draw(size: int) -> Image.Image:
    canvas = Image.new("RGB", (size, size), BG)
    portrait = _portrait_image()
    if portrait is not None:
        canvas.paste(portrait.resize((size, size), Image.Resampling.LANCZOS), (0, 0))
        # dark vignette so the letter stays readable on any portrait
        shade = Image.new("RGBA", (size, size), (11, 13, 18, 140))
        canvas = Image.alpha_composite(canvas.convert("RGBA"), shade).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    radius = int(size * 0.22)
    draw.rounded_rectangle(
        (int(size * 0.03), int(size * 0.03), size - int(size * 0.03), size - int(size * 0.03)),
        radius=radius,
        outline=GOLD,
        width=max(2, size // 40),
    )
    font = _font(int(size * 0.62))
    text = "E"
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((size - tw) / 2 - box[0], (size - th) / 2 - box[1] - size * 0.03), text, font=font, fill=GOLD)
    # small caption bar at the bottom
    draw.rectangle((0, int(size * 0.9), size, size), fill=(11, 13, 18))
    small = _font(max(8, int(size * 0.11)))
    caption = "ЭМПОРИУМ"
    cb = draw.textbbox((0, 0), caption, font=small)
    draw.text(((size - (cb[2] - cb[0])) / 2, int(size * 0.9) + (size * 0.1 - (cb[3] - cb[1])) / 2 - cb[1]), caption, font=small, fill=LIGHT)
    return canvas


def build_icon() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    master = _draw(256)
    master.save(ICO, format="ICO", sizes=[(s, s) for s in sizes])
    master.save(ASSETS / "emporium.png")
    print("icon:", ICO, ICO.stat().st_size, "bytes")


def vbs_str(text: str) -> str:
    """VBS expression building `text` (quotes included) from ChrW codes."""
    parts = []
    for ch in text:
        if 32 <= ord(ch) <= 126:
            parts.append("ChrW(" + str(ord(ch)) + ")")
        else:
            parts.append(f"ChrW({ord(ch)})")
    return " & ".join(parts)


def build_launcher() -> None:
    """VBS entry point: hidden pythonw server + browser, single instance.

    Paths are written as ChrW-coded string literals: wscript reads a .vbs as ANSI,
    and the user profile here is Cyrillic, so literal Cyrillic becomes mojibake.
    """
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.exists():
        pythonw = Path(sys.executable)
    launch = f'"{pythonw}" -m app.main'
    document = [
        'Option Explicit',
        'Dim sh, http, running, i, u, target',
        'Set sh = CreateObject("WScript.Shell")',
        f'u = "{URL}"',
        f'target = {vbs_str(launch)}',
        f'sh.CurrentDirectory = {vbs_str(str(ROOT))}',
        'Set http = CreateObject("MSXML2.ServerXMLHTTP.6.0")',
        'running = False',
        'On Error Resume Next',
        'http.open "GET", u, False',
        'http.setTimeouts 400, 400, 400, 400',
        'http.send',
        'If Err.Number = 0 Then running = True',
        'Err.Clear',
        'On Error GoTo 0',
        'If Not running Then',
        '    sh.Run target, 0, False',
        '    For i = 1 To 40',
        '        WScript.Sleep 400',
        '        On Error Resume Next',
        '        http.open "GET", u, False',
        '        http.setTimeouts 400, 400, 400, 400',
        '        http.send',
        '        If Err.Number = 0 Then Err.Clear : Exit For',
        '        Err.Clear',
        '        On Error GoTo 0',
        '    Next',
        'End If',
        'On Error Resume Next',
        'sh.Run u, 1, False',
        'If Err.Number <> 0 Then',
        '    sh.Run "explorer.exe", 1, False',
        '    WScript.Sleep 700',
        '    sh.Run u, 1, False',
        'End If',
    ]
    script = "\r\n".join(document)
    LAUNCHER.write_text(script, encoding="ascii")
    print("launcher:", LAUNCHER)


def run_launcher() -> None:
    """Execute the generated launcher once (creates this file if missing)."""
    if not LAUNCHER.exists():
        build_launcher()
    subprocess.run(
        ["cscript.exe", "//nologo", str(LAUNCHER)],
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def build_shortcut() -> None:
    target = DESKTOP / SHORTCUT_NAME
    ps = (
        "$sh = New-Object -ComObject WScript.Shell; "
        f"$s = $sh.CreateShortcut('{target}'); "
        f"$s.TargetPath = 'C:\\Windows\\System32\\wscript.exe'; "
        f"$s.Arguments = '\"{LAUNCHER}\"'; "
        f"$s.WorkingDirectory = '{ROOT}'; "
        f"$s.IconLocation = '{ICO},0'; "
        "$s.Description = 'Эмпориум — Глобальный синдикат (Python port)'; "
        "$s.WindowStyle = 1; $s.Save()"
    )
    result = subprocess.run(["powershell", "-NoProfile", "-Command", ps])
    if result.returncode != 0:
        raise RuntimeError(f"powershell failed with code {result.returncode}")
    print("shortcut:", target)


def main() -> int:
    build_icon()
    build_launcher()

    target = DESKTOP / SHORTCUT_NAME
    if target.exists():
        target.unlink()

    build_shortcut()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
