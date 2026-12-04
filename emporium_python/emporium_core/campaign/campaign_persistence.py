"""Campaign save/load I/O — port of ``src/campaignPersistence.ts`` (TS).

The functions here only touch an injected key-value store and the data-
protection layer; they never touch React. The storage format is byte-for-byte
identical to what the web app wrote before the extraction:
- the same slot key (``emporium_save_slot_<n>``), the same legacy fallback
  (``emporium_save_06`` for slot 1);
- the same plain JSON body when encryption at rest is off;
- the same iv||ciphertext body when it is on and a session key exists.

Migration (``migrateCampaignState``) stays in ``save_state.py``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Protocol

from emporium_core.support.shared import slotRecency  # noqa: F401  (re-export)

LEGACY_SLOT_1_KEY = "emporium_save_06"

SAVE_SLOTS: tuple[int, ...] = (1, 2, 3, 4)


def getSlotKey(slotNum: int) -> str:
    return f"emporium_save_slot_{slotNum}"


@dataclass
class SaveSlotInfo:
    slotNumber: int
    campaignName: str
    week: int
    funds: float
    timestamp: str
    exists: bool


@dataclass
class SlotReadOk:
    ok: Literal[True]
    data: Any
    slotNum: int


@dataclass
class SlotReadFail:
    ok: Literal[False]
    reason: Literal["empty", "undecryptable", "corrupt"]
    slotNum: int


SlotReadResult = SlotReadOk | SlotReadFail


class _AuditStore(Protocol):
    """The data-protection layer of the deterministic core: the audit trail and
    the encryption gate are dicts, so a fake is trivial in tests."""

    def audit(self, action: str, detail: str = "") -> None: ...

    def loadDataProtection(self) -> dict[str, Any]: ...

    def hasSessionKey(self) -> bool: ...

    def encrypt(self, plaintext: str) -> str: ...

    def decrypt(self, payload: str) -> str: ...

    def now(self) -> str:
        """``new Date().toLocaleString()`` stand-in."""
        ...


class _NullDataProtection:
    """No-op data protection used when the host passes nothing."""

    def audit(self, action: str, detail: str = "") -> None:
        pass

    def loadDataProtection(self) -> dict[str, Any]:
        return {"encryption_at_rest": False, "tls_wss": False, "audit_log": False}

    def hasSessionKey(self) -> bool:
        return False

    def encrypt(self, plaintext: str) -> str:
        return plaintext

    def decrypt(self, payload: str) -> str:
        return payload

    def now(self) -> str:
        return ""


class _MemStore:
    """In-memory key-value store with the ``localStorage`` shape."""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def getItem(self, key: str) -> str | None:
        return self.data.get(key)

    def setItem(self, key: str, value: str) -> None:
        self.data[key] = value

    def removeItem(self, key: str) -> None:
        self.data.pop(key, None)


def _dump(obj: Any) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False)


def _load(text: str) -> Any:
    import json

    return json.loads(text)


def readSlotText(slotNum: int, store: Any) -> str | None:
    return store.getItem(getSlotKey(slotNum)) or (
        store.getItem(LEGACY_SLOT_1_KEY) if slotNum == 1 else None
    )


def serializeCampaign(state: Any, dp: _AuditStore | None = None) -> str:
    dp = dp or _NullDataProtection()
    protection = dp.loadDataProtection()
    if protection.get("encryption_at_rest") and dp.hasSessionKey():
        return dp.encrypt(_dump(state))
    return _dump(state)


def writeSlot(slotNum: int, state: Any, store: Any, dp: _AuditStore | None = None) -> str:
    serialized = serializeCampaign(state, dp)
    store.setItem(getSlotKey(slotNum), serialized)
    return serialized


def getSlotInfo(slotNum: int, store: Any) -> SaveSlotInfo:
    """Slot summaries for the load/save dialog. Nothing is migrated here."""
    data = readSlotText(slotNum, store)
    if not data:
        return SaveSlotInfo(slotNum, "Пустой слот", 0, 0, "", False)
    try:
        parsed = _load(data)
        return SaveSlotInfo(
            slotNumber=slotNum,
            campaignName=parsed.get("campaignName") or "Без названия",
            week=parsed.get("week") or 1,
            funds=parsed.get("funds") or 0,
            timestamp=parsed.get("timestamp") or "",
            exists=True,
        )
    except Exception:
        return SaveSlotInfo(slotNum, "Повреждённое сохранение", 0, 0, "", False)


def readSlot(slotNum: int, store: Any, dp: _AuditStore | None = None) -> SlotReadResult:
    """Reads and decrypts a slot. The caller runs ``migrateCampaignState`` on
    the returned value, so the migration rules stay in ``save_state.py``."""
    dp = dp or _NullDataProtection()
    raw = readSlotText(slotNum, store)
    if not raw:
        return SlotReadFail(ok=False, reason="empty", slotNum=slotNum)
    text = raw
    protection = dp.loadDataProtection()
    if protection.get("encryption_at_rest") and dp.hasSessionKey():
        try:
            decrypted = dp.decrypt(raw)
            if decrypted == raw:
                return SlotReadFail(ok=False, reason="undecryptable", slotNum=slotNum)
            text = decrypted
        except Exception:
            return SlotReadFail(ok=False, reason="undecryptable", slotNum=slotNum)
    try:
        return SlotReadOk(ok=True, data=_load(text), slotNum=slotNum)
    except Exception:
        return SlotReadFail(ok=False, reason="corrupt", slotNum=slotNum)


def deleteSlot(slotNum: int, store: Any) -> None:
    store.removeItem(getSlotKey(slotNum))


def backupSlot(slotNum: int, store: Any) -> bool:
    """Backs up an existing slot before it is overwritten. Returns ``True`` if
    a backup was made."""
    data = readSlotText(slotNum, store)
    if not data:
        return False
    try:
        store.setItem(f"{getSlotKey(slotNum)}.bak", data)
        return True
    except Exception:
        return False


def restoreSlotFromBackup(slotNum: int, store: Any) -> bool:
    """Restores a previously backed-up slot, removing the backup."""
    backup_key = f"{getSlotKey(slotNum)}.bak"
    data = store.getItem(backup_key)
    if not data:
        return False
    try:
        store.setItem(getSlotKey(slotNum), data)
        store.removeItem(backup_key)
        return True
    except Exception:
        return False


def autosaveCampaign(state: dict[str, Any], store: Any, dp: _AuditStore | None = None) -> str:
    """Autosave: writes the current campaign to its own slot. The timestamp is
    part of the saved body, as it always was."""
    dp = dp or _NullDataProtection()
    slotNum = state.get("slot") or 1
    body = {**state, "timestamp": dp.now()}
    serialized = writeSlot(slotNum, body, store, dp)
    dp.audit("campaign_auto_save", f"slot {slotNum}")
    return serialized


def saveCampaignToSlot(slotNum: int, state: Any, store: Any, dp: _AuditStore | None = None) -> str:
    """Manual save into a slot, without the autosave audit entry."""
    dp = dp or _NullDataProtection()
    serialized = writeSlot(slotNum, state, store, dp)
    dp.audit("campaign_save_slot", str(slotNum))
    return serialized


def auditSlotLoad(slotNum: int, dp: _AuditStore | None = None) -> None:
    """Records a successful manual load in the audit trail."""
    (dp or _NullDataProtection()).audit("campaign_load_slot", str(slotNum))


def slotRecencyKey(info: SaveSlotInfo) -> float:
    """Sort key for slots by recency; stale or missing timestamps go last."""
    return slotRecency(info.timestamp)
