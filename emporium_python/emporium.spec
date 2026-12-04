# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: offline, folder-mode Windows 11 desktop build.

    py -3.15 -m PyInstaller emporium.spec --noconfirm --clean

Layout produced in ``dist/Emporium/``::

    Emporium.exe            windowed (no console), icon + version resource
    _internal/
        emporium_core/      engines, desktop service, ui
        assets/icons/       25 PNG state icons
        assets/portraits/   2432 baseline JPEG portraits
        assets/emporium.ico, assets/emporium.png
        *.pyd, tcl/tk, python3xx.dll ...

No runtime download of anything: tkinter, customtkinter, Pillow, pydantic and
cryptography are bundled. Saves/logs go to %APPDATA%\\Emporium (service.py).
"""
from pathlib import Path

ROOT = Path(SPECPATH)  # noqa: F821 - injected by PyInstaller

version_file = ROOT / "version_info.txt"
if not version_file.is_file():
    raise SystemExit("version_info.txt is missing: run tools/write_version.py")

from emporium_core import __version__ as VERSION  # noqa: E402

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "assets"), "assets"),
    ],
    hiddenimports=[
        "tkinter",
        "tkinter.ttk",
        "tkinter.font",
        "tkinter.messagebox",
        "tkinter.filedialog",
        "customtkinter",
        "PIL._tkinter_finder",  # ImageTk fails in a frozen app without it
        "PIL.Image",
        "PIL.ImageDraw",
        "PIL.ImageTk",
        "pydantic",
        "pydantic_core",
        "cryptography",
        "cryptography.hazmat.backends.openssl",
        "emporium_core.project.ui.app",
        "emporium_core.project.ui.tabs",
        "emporium_core.project.ui.widgets",
        "emporium_core.project.ui.dialogs",
        "emporium_core.project.ui.portrait_cache",
        "emporium_core.project.ui.preload",
        "emporium_core.project.desktop.service",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "_pytest",
        "app",  # legacy Flask pages: not part of the desktop build
        "flask",
        "jinja2",
        "werkzeug",
        "PyQt6",
        "PySide6",
        "flet",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "IPython",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Emporium",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX is the #1 reason Defender quarantines a build
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "emporium.ico"),
    version=str(version_file),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Emporium",
)

# VERSION is imported so the spec fails loudly if the package cannot be imported
_ = VERSION
