import json
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime


SAVE_SLOTS = 10
AUTO_SAVE_INTERVAL_SEC = 300


def get_save_dir() -> Path:
    save_dir = Path.home() / ".emporium" / "saves"
    save_dir.mkdir(parents=True, exist_ok=True)
    return save_dir


def get_save_path(slot: int) -> Path:
    return get_save_dir() / f"save_{slot}.json"


def save_campaign(slot: int, state: Dict[str, Any]) -> bool:
    if not 0 <= slot < SAVE_SLOTS:
        return False
    try:
        path = get_save_path(slot)
        state["_saved_at"] = datetime.now().isoformat()
        state["_slot"] = slot
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def load_campaign(slot: int) -> Optional[Dict[str, Any]]:
    if not 0 <= slot < SAVE_SLOTS:
        return None
    path = get_save_path(slot)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def delete_campaign(slot: int) -> bool:
    if not 0 <= slot < SAVE_SLOTS:
        return False
    path = get_save_path(slot)
    if not path.exists():
        return False
    try:
        path.unlink()
        return True
    except Exception:
        return False


def list_saves() -> List[int]:
    saves = []
    for i in range(SAVE_SLOTS):
        if get_save_path(i).exists():
            saves.append(i)
    return saves


def get_save_info(slot: int) -> Optional[Dict[str, Any]]:
    state = load_campaign(slot)
    if not state:
        return None
    return {
        "slot": slot,
        "saved_at": state.get("_saved_at"),
        "week": state.get("week", 1),
        "funds": state.get("funds", 0),
        "level": state.get("level", 1),
        "campaign_name": state.get("campaign_name", "Unnamed"),
    }