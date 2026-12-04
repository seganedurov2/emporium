"""Emporium Documentation Module

Provides programmatic access to project documentation in docs/ and docs/archive/.
"""

from pathlib import Path
from typing import Dict, List, Optional


DOCS_DIR = Path(__file__).parent
ARCHIVE_DIR = DOCS_DIR / "archive"


def _md_files(directory: Path) -> List[Path]:
    if not directory.exists():
        return []
    return sorted(directory.glob("*.md"))


def list_docs(include_archive: bool = False) -> List[str]:
    """Return sorted list of documentation files (optionally including archive)."""
    names = [f.name for f in _md_files(DOCS_DIR)]
    if include_archive:
        names += [f"archive/{f.name}" for f in _md_files(ARCHIVE_DIR)]
    return names


def read_doc(name: str) -> Optional[str]:
    """Read a documentation file by name (with or without .md extension)."""
    if not name.endswith(".md"):
        name += ".md"
    for base in (DOCS_DIR, ARCHIVE_DIR):
        path = base / name
        if path.exists():
            return path.read_text(encoding="utf-8")
    return None


def get_doc_names() -> Dict[str, str]:
    """Return dict mapping stem to full filename (current docs only)."""
    return {f.stem: f.name for f in _md_files(DOCS_DIR)}


def search_docs(query: str, case_sensitive: bool = False,
                include_archive: bool = True) -> List[Dict[str, str]]:
    """Search docs for query string. Returns list of {file, matches}."""
    results = []
    search_term = query if case_sensitive else query.lower()
    files = _md_files(DOCS_DIR)
    if include_archive:
        files += _md_files(ARCHIVE_DIR)
    for f in files:
        content = f.read_text(encoding="utf-8")
        search_content = content if case_sensitive else content.lower()
        if search_term in search_content:
            lines = content.splitlines()
            matches = []
            for i, line in enumerate(lines):
                check_line = line if case_sensitive else line.lower()
                if search_term in check_line:
                    rel = f"archive/{f.name}" if f.parent == ARCHIVE_DIR else f.name
                    matches.append(f"{i+1}: {line.strip()}")
                    if len(matches) >= 5:
                        break
            rel = f"archive/{f.name}" if f.parent == ARCHIVE_DIR else f.name
            results.append({"file": rel, "stem": f.stem, "matches": matches})
    return results


def get_changelog() -> str:
    return read_doc("CHANGELOG.md") or ""


def get_python_port_plan() -> str:
    return read_doc("PLAN_PYTHON_PORT.md") or ""


def get_latest_release_plan() -> str:
    plans = [f.name for f in _md_files(DOCS_DIR) if f.name.startswith("RELEASE_PLAN_")]
    if not plans:
        return ""
    plans.sort()
    return read_doc(plans[-1]) or ""