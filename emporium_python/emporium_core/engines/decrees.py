"""Указы и приказы синдиката с электронной подписью — port of
``src/decreesEngine.ts``.

Подпись — Ed25519, ключи выводятся из пары слов через PBKDF2-SHA256 (310 000
итераций) и HKDF-подобное расширение. Отпечаток — поток HC-256 от SHA-256
каноничной формы. Подписывается каноничная форма (поля без подписи), поэтому
изменённый после подписания документ не пройдёт проверку.
"""

from __future__ import annotations

import base64
import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

DecreeKind = str
DecreeRank = int
DecreeCaseStatus = str

DECREE_KIND_LABELS: dict[str, str] = {"decree": "Указ", "order": "Приказ"}
DECREE_RANK_LABELS: dict[int, str] = {1: "Резолюция", 2: "Распоряжение", 3: "Указ", 4: "Приказ"}
MIN_PASSPHRASE_WORDS = 8

_MASK32 = 0xFFFFFFFF


@dataclass(slots=True)
class SignedFields:
    kind: DecreeKind
    number: int
    week: int
    date: str
    addressee: str
    title: str
    body: str
    signerName: str
    signerRole: str
    rank: DecreeRank


@dataclass(slots=True)
class DecreeSignature:
    algorithm: str
    publicKey: str
    signature: str
    fingerprint: str
    signedAt: str


@dataclass(slots=True)
class SignedDecree(SignedFields):
    id: str = ""
    signature: DecreeSignature = field(default_factory=lambda: DecreeSignature("", "", "", "", ""))


@dataclass(slots=True)
class DecreeState:
    documents: list[SignedDecree] = field(default_factory=list)


@dataclass(slots=True)
class DecreeKeyPair:
    signingKey: Ed25519PrivateKey
    fingerprintKey: Ed25519PrivateKey
    publicKeyBase64: str
    algorithm: str = "Ed25519"


@dataclass(slots=True)
class DecreeVerdict:
    status: str
    reason: str | None = None
    signedAt: str | None = None
    publicKey: str | None = None


# --- codecs ----------------------------------------------------------------

def bytes_to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def base64_to_bytes(value: str) -> bytes:
    return base64.b64decode(value)


def _to_hex(data: bytes) -> str:
    return data.hex()


def _utf8(text: str) -> bytes:
    return text.encode("utf-8")


# --- canonical form + hash -------------------------------------------------

def canonical_document(fields: SignedFields) -> str:
    entries: list[tuple[str, str | int]] = [
        ("kind", fields.kind),
        ("number", fields.number),
        ("week", fields.week),
        ("date", fields.date),
        ("addressee", fields.addressee.strip()),
        ("title", fields.title.strip()),
        ("body", fields.body.strip()),
        ("signerName", fields.signerName.strip()),
        ("signerRole", fields.signerRole.strip()),
        ("rank", fields.rank),
    ]
    return "\n".join(f"{key}={value}" for key, value in entries)


def _sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def document_hash(fields: SignedFields) -> str:
    return _to_hex(_sha256(_utf8(canonical_document(fields))))


# --- HC-256 ----------------------------------------------------------------

def _rotl32(value: int, count: int) -> int:
    return ((value << count) | (value >> (32 - count))) & _MASK32


def _f1(x: int) -> int:
    return (_rotl32(x, 10) ^ _rotl32(x, 19) ^ (x >> 3)) & _MASK32


def _f2(x: int) -> int:
    return (_rotl32(x, 19) ^ _rotl32(x, 27) ^ (x >> 10)) & _MASK32


class HC256:
    def __init__(self, key: bytes, iv: bytes) -> None:
        if len(key) != 32 or len(iv) != 32:
            raise ValueError("HC-256: ожидаются ключ и IV по 32 байта.")
        self._p = [0] * 1024
        self._q = [0] * 1024
        self._counter = 0

        def words(buf: bytes) -> list[int]:
            out: list[int] = []
            for i in range(0, 32, 4):
                out.append((buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)) & _MASK32)
            return out

        w = words(key) + words(iv)
        # TS reads w[16..31] which are out of bounds (undefined -> 0 in XOR).
        w += [0] * 16
        p = self._p
        q = self._q
        for i in range(2560):
            if i < 1024:
                p[i] = (
                    w[i % 8] ^ w[8 + (i % 8)] ^ p[(i - 2) & 1023] ^ p[(i - 10) & 1023] ^ p[(i - 23) & 1023]
                ) & _MASK32
                q[i] = (
                    w[16 + (i % 8)] ^ w[24 + (i % 8)] ^ q[(i - 2) & 1023] ^ q[(i - 10) & 1023] ^ q[(i - 23) & 1023]
                ) & _MASK32
            self.next_word()

    def next_word(self) -> int:
        i = self._counter & 1023
        p = self._p
        q = self._q
        if self._counter < 1024:
            r = (q[(i - 3) & 1023] + q[(i - 10) & 1023] + q[(i - 511) & 1023]) & _MASK32
            p[i] = (
                p[i] + p[(i - 7) & 1023] + (_f1(p[(i - 3) & 1023]) ^ p[(i - 3) & 1023] ^ p[(i - 10) & 1023]) + r
            ) & _MASK32
            r = (r ^ p[i]) & _MASK32
        else:
            r = (p[(i - 3) & 1023] + p[(i - 10) & 1023] + p[(i - 511) & 1023]) & _MASK32
            q[i] = (
                q[i] + q[(i - 7) & 1023] + (_f2(q[(i - 3) & 1023]) ^ q[(i - 3) & 1023] ^ q[(i - 10) & 1023]) + r
            ) & _MASK32
            r = (r ^ q[i]) & _MASK32
        self._counter += 1
        return r & _MASK32

    def stream(self, length: int) -> bytes:
        out = bytearray(length)
        for i in range(length):
            if (i & 3) == 0:
                word = self.next_word()
                for j in range(4):
                    if i + j < length:
                        out[i + j] = (word >> (j * 8)) & 0xFF
        return bytes(out)


def fingerprint_of(fields: SignedFields) -> str:
    digest = _sha256(_utf8(canonical_document(fields)))
    iv = _sha256(digest)
    return _to_hex(HC256(digest, iv).stream(32))


# --- keys ------------------------------------------------------------------

def passphrase_issue(passphrase: str) -> str | None:
    words = [w for w in passphrase.strip().split() if w]
    if len(words) < MIN_PASSPHRASE_WORDS:
        return f"Для ключа нужно не меньше {MIN_PASSPHRASE_WORDS} слов (сейчас {len(words)})."
    return None


_ED25519_PKCS8_PREFIX = bytes(
    [0x30, 0x2E, 0x02, 0x01, 0x00, 0x30, 0x05, 0x06, 0x03, 0x2B, 0x65, 0x70, 0x04, 0x22, 0x04, 0x20]
)


def _hkdf_edit(base: bytes, info: str, length: int = 32) -> bytes:
    combined = base + _utf8(info)
    digest_name = "sha512" if length > 32 else "sha256"
    return hashlib.new(digest_name, combined).digest()[:length]


def _to_pkcs8(seed: bytes) -> bytes:
    return _ED25519_PKCS8_PREFIX + seed


def derive_decree_key_pair(passphrase: str) -> DecreeKeyPair:
    normalized = " ".join(passphrase.strip().split()).lower()
    if not normalized:
        raise ValueError("Пустая пара слов.")
    bits = hashlib.pbkdf2_hmac("sha256", _utf8(normalized), b"emporium-decree-signature-v1", 310_000, dklen=32)
    signing_seed = _hkdf_edit(bits, "ed25519-signing")
    fingerprint_seed = _hkdf_edit(bits, "ed25519-fingerprint")
    signing_key = Ed25519PrivateKey.from_private_bytes(signing_seed)
    fingerprint_key = Ed25519PrivateKey.from_private_bytes(fingerprint_seed)
    raw_public = signing_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return DecreeKeyPair(signing_key, fingerprint_key, bytes_to_base64(raw_public), "Ed25519")


# --- sign / verify ---------------------------------------------------------

def _iso_milliseconds(moment: datetime) -> str:
    text = moment.astimezone(UTC).isoformat(timespec="milliseconds")
    return text.replace("+00:00", "Z")


def sign_decree(fields: SignedFields, keys: DecreeKeyPair, signed_at: datetime | None = None) -> SignedDecree:
    payload = _utf8(canonical_document(fields))
    signature = keys.signingKey.sign(payload)
    fingerprint = fingerprint_of(fields)
    moment = signed_at if signed_at is not None else datetime.now(UTC)
    return SignedDecree(
        kind=fields.kind,
        number=fields.number,
        week=fields.week,
        date=fields.date,
        addressee=fields.addressee,
        title=fields.title,
        body=fields.body,
        signerName=fields.signerName,
        signerRole=fields.signerRole,
        rank=fields.rank,
        id=decree_id(fields),
        signature=DecreeSignature(
            algorithm="Ed25519",
            publicKey=keys.publicKeyBase64,
            signature=bytes_to_base64(signature),
            fingerprint=fingerprint,
            signedAt=_iso_milliseconds(moment),
        ),
    )


def verify_decree(document: SignedFields, signature: DecreeSignature) -> DecreeVerdict:
    if signature.algorithm != "Ed25519":
        return DecreeVerdict("invalid", reason="Неизвестный алгоритм подписи.")
    if not signature.publicKey or not signature.signature:
        return DecreeVerdict("invalid", reason="В документе нет открытого ключа или подписи.")
    try:
        signature_bytes = base64_to_bytes(signature.signature)
        public_key = Ed25519PublicKey.from_public_bytes(base64_to_bytes(signature.publicKey))
    except (ValueError, TypeError):
        return DecreeVerdict("invalid", reason="Подпись или открытый ключ повреждены.")
    signature_ok = False
    try:
        public_key.verify(signature_bytes, _utf8(canonical_document(document)))
        signature_ok = True
    except InvalidSignature:
        signature_ok = False
    expected = fingerprint_of(document)
    if expected != signature.fingerprint:
        return DecreeVerdict("invalid", reason="Отпечаток документа не совпадает — документ изменён после подписания.")
    if not signature_ok:
        return DecreeVerdict("invalid", reason="Подпись не соответствует ключу или тексту документа.")
    return DecreeVerdict("valid", signedAt=signature.signedAt, publicKey=signature.publicKey)


# --- number, state, normalization -----------------------------------------

def next_decree_number(documents: list[SignedDecree], kind: DecreeKind, week: int) -> int:
    numbers = [d.number for d in documents if d.kind == kind and d.week == week]
    return (max(numbers) if numbers else 0) + 1


def decree_id(fields: SignedFields) -> str:
    return f"decree_{fields.kind}_w{fields.week}_n{fields.number}"


def empty_decree_state() -> DecreeState:
    return DecreeState(documents=[])


def _is_record(value: object) -> bool:
    return isinstance(value, dict)


def normalize_decree_state(raw: object) -> DecreeState:
    if not isinstance(raw, dict):
        return empty_decree_state()
    raw_documents = raw.get("documents")
    if not isinstance(raw_documents, list):
        return empty_decree_state()
    documents: list[SignedDecree] = []
    seen: set[str] = set()
    for item in raw_documents:
        if not _is_record(item):
            continue
        kind: DecreeKind = "decree" if item.get("kind") == "decree" else "order"
        number = max(1, math_floor_or(item.get("number"), 1))
        week = max(1, math_floor_or(item.get("week"), 1))
        rank_raw = math_floor_or(item.get("rank"), 0)
        if 1 <= rank_raw <= 4:
            rank: DecreeRank = rank_raw
        else:
            rank = 3 if kind == "decree" else 4

        def text(value: object, fallback: str = "") -> str:
            return value if isinstance(value, str) else fallback

        signature = item.get("signature")
        if not _is_record(signature):
            continue
        if not (
            isinstance(signature.get("publicKey"), str)
            and isinstance(signature.get("signature"), str)
            and isinstance(signature.get("fingerprint"), str)
        ):
            continue
        fields = SignedFields(
            kind=kind,
            number=number,
            week=week,
            date=text(item.get("date")),
            addressee=text(item.get("addressee")),
            title=text(item.get("title")),
            body=text(item.get("body")),
            signerName=text(item.get("signerName")),
            signerRole=text(item.get("signerRole")),
            rank=rank,
        )
        document = SignedDecree(
            kind=fields.kind,
            number=fields.number,
            week=fields.week,
            date=fields.date,
            addressee=fields.addressee,
            title=fields.title,
            body=fields.body,
            signerName=fields.signerName,
            signerRole=fields.signerRole,
            rank=fields.rank,
            id=decree_id(fields),
            signature=DecreeSignature(
                algorithm="Ed25519",
                publicKey=signature["publicKey"],
                signature=signature["signature"],
                fingerprint=signature["fingerprint"],
                signedAt=text(signature.get("signedAt")),
            ),
        )
        if document.id in seen:
            continue
        seen.add(document.id)
        documents.append(document)
    return DecreeState(documents=documents)


def math_floor_or(value: object, fallback: int) -> int:
    try:
        parsed = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return fallback
    if parsed != parsed or parsed in (float("inf"), float("-inf")):
        return fallback
    return int(parsed // 1)


# --- print / copy ----------------------------------------------------------

def format_decree_text(document: SignedDecree) -> str:
    lines = [
        f"{DECREE_KIND_LABELS[document.kind].upper()} № {document.number}/{document.week}",
        f"Дата: {document.date}",
        "",
        f"Кому: {document.addressee}",
        f"Заголовок: {document.title}",
        "",
        document.body,
        "",
        f"Подписант: {document.signerName} — {document.signerRole}",
        f"Уровень: {DECREE_RANK_LABELS[document.rank]}",
        "",
        "— Электронная подпись —",
        f"Алгоритм: {document.signature.algorithm}",
        f"Открытый ключ: {document.signature.publicKey}",
        f"Отпечаток: {document.signature.fingerprint}",
        f"Подписано: {document.signature.signedAt}",
        f"Подпись: {document.signature.signature}",
    ]
    return "\n".join(lines)


def group_fingerprint(fingerprint: str) -> str:
    return re.sub(r"(.{4})(?=.)", r"\1 ", fingerprint).upper()