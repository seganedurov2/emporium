# -*- coding: utf-8 -*-
"""Copy the canonical web bundle 1:1 and restore the two Flask-era engines."""
import filecmp
import shutil
from pathlib import Path

CANON = Path(r"E:\emporium\app\python_core\src\emporium_core")
LOCAL = Path(r"E:\emporium\emporium_python\emporium_core")
COMPAT = LOCAL / "legacy" / "import_compat"

canon = {p.relative_to(CANON).as_posix(): p for p in CANON.rglob("*.py")}
copied = 0
for rel, src in canon.items():
    dst = LOCAL / rel
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    copied += 1
print("copied from canonical:", copied)

# restore the Flask-era engines the local tests / Flask app import
restore = [
    "engines/game_engine.py",
    "engines/venue_engines.py",
    "engines/market_economy.py",
    "engines/city_economy.py",
    "engines/employees_engine.py",
    "engines/buildings_engine.py",
]
for rel in restore:
    src = COMPAT / rel
    dst = LOCAL / rel
    if not src.exists():
        print("MISSING backup:", rel)
        continue
    if rel == "engines/market_economy.py" and (LOCAL / rel).exists():
        # canonical already has market_economy.py -> keep canonical, it is the port
        print("keeping canonical markets")
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print("restored:", rel)

missing = sorted(set(canon) - {p.relative_to(LOCAL).as_posix() for p in LOCAL.rglob("*.py")})
print("canonical files missing locally:", missing)
