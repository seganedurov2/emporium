"""Portrait image lookup for generated characters.

The React client keeps thousands of `.webp` avatars under
`app/public/portraits/<region_dir>/<gender>/`. The Python port reuses the same
files so generated characters show a real portrait instead of a blank frame.
"""

from pathlib import Path
import random
from typing import Optional

# E:\emporium\emporium_python\app\engines\portraits.py -> E:\emporium\app\public\portraits
PORTRAITS_DIR = (
    Path(__file__).resolve().parents[3] / "app" / "public" / "portraits"
)

_GENDER_DIRS = {"women": "women", "men": "men", "trans": "trans"}


def _region_dir_candidates(region_id: str) -> list:
    """Return portrait directories whose name starts with the region code."""
    if not region_id:
        return []
    code = region_id.split("_", 1)[0]
    if not code.isdigit():
        return []
    return [d for d in PORTRAITS_DIR.iterdir() if d.is_dir() and d.name.startswith(code)]


def pick_portrait(region_id: Optional[str], gender: Optional[str]) -> str:
    """Pick a random existing portrait path for a region/gender, or '' if none."""
    if not PORTRAITS_DIR.is_dir():
        return ""
    gender_dir = _GENDER_DIRS.get(gender or "", "")
    dirs = _region_dir_candidates(region_id or "")
    random.shuffle(dirs)
    for d in dirs:
        sub = d / gender_dir if gender_dir else None
        search_dirs = [sub] if sub and sub.is_dir() else (
            [d] if not gender_dir else []
        )
        for sd in search_dirs:
            files = [f for f in sd.iterdir() if f.suffix.lower() == ".webp"]
            if files:
                chosen = random.choice(files)
                rel = chosen.relative_to(PORTRAITS_DIR).as_posix()
                return f"/portraits/{rel}"
    return ""