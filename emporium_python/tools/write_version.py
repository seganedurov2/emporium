# -*- coding: utf-8 -*-
"""Write ``version_info.txt`` (Windows exe version resource) from ``__version__``.

Run by the build script before PyInstaller:

    py -3.15 tools/write_version.py [--version 1.0.6] [--out version_info.txt]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PRODUCT = "Emporium — Global Syndicate"
COMPANY = "Emporium Global Syndicate"
DESCRIPTION = "Emporium: simulation strategy desktop game"

TEMPLATE = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={tuple4},
    prodvers={tuple4},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0),
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', {company!r}),
         StringStruct('FileDescription', {description!r}),
         StringStruct('FileVersion', {text!r}),
         StringStruct('InternalName', 'Emporium'),
         StringStruct('LegalCopyright', {company!r}),
         StringStruct('OriginalFilename', 'Emporium.exe'),
         StringStruct('ProductName', {product!r}),
         StringStruct('ProductVersion', {text!r})])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def version_tuple(text: str) -> tuple[int, int, int, int]:
    parts = [int(p) for p in text.split(".") if p.isdigit()]
    parts = (parts + [0, 0, 0, 0])[:4]
    return tuple(parts)  # type: ignore[return-value]


def render(version: str) -> str:
    return TEMPLATE.format(
        tuple4=version_tuple(version),
        text=version,
        product=PRODUCT,
        company=COMPANY,
        description=DESCRIPTION,
    )


def main(argv: list[str]) -> int:
    from emporium_core import __version__

    version = __version__
    out = ROOT / "version_info.txt"
    if "--version" in argv:
        version = argv[argv.index("--version") + 1]
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
    out.write_text(render(version), encoding="utf-8")
    print(f"version_info.txt: {version} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
