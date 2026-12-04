"""Parity tests for decrees engine — mirror of src/decreesEngine.test.ts."""

from __future__ import annotations

import re
from dataclasses import asdict
from datetime import UTC, datetime

from emporium_core.engines import decrees as dc

PASSPHRASE = "артель калиновка полночь реестр подпись сургуч конвой касса"


def _fields(**over: object) -> dc.SignedFields:
    base = dict(
        kind="decree", number=1, week=12, date="19.03.1845",
        addressee="Директору по логистике Д. Новаку",
        title="О порядке отгрузки партии",
        body="Партии отгружать только при наличии двух подписей.",
        signerName="Елена Вэнс", signerRole="CEO", rank=3,
    )
    base.update(over)
    return dc.SignedFields(**base)  # type: ignore[arg-type]


def test_sign_and_verify() -> None:
    keys = dc.derive_decree_key_pair(PASSPHRASE)
    document = dc.sign_decree(_fields(), keys, datetime(1845, 3, 19, 9, 0, 0, tzinfo=UTC))
    assert document.signature.algorithm == "Ed25519"
    assert re.match(r"^[0-9a-f]{64}$", document.signature.fingerprint)
    assert document.signature.publicKey == keys.publicKeyBase64
    assert document.id == dc.decree_id(_fields())
    verdict = dc.verify_decree(document, document.signature)
    assert verdict.status == "valid"
    assert verdict.signedAt == "1845-03-19T09:00:00.000Z"


def test_rejects_edited_document() -> None:
    keys = dc.derive_decree_key_pair(PASSPHRASE)
    document = dc.sign_decree(_fields(), keys)
    tampered = dc.SignedDecree(
        kind=document.kind, number=document.number, week=document.week, date=document.date,
        addressee=document.addressee, title=document.title,
        body=document.body + " Плюс сжечь улики.", signerName=document.signerName,
        signerRole=document.signerRole, rank=document.rank, id=document.id, signature=document.signature,
    )
    verdict = dc.verify_decree(tampered, tampered.signature)
    assert verdict.status == "invalid"
    assert re.search(r"документ изменён", verdict.reason or "")


def test_rejects_foreign_key() -> None:
    signer = dc.derive_decree_key_pair(PASSPHRASE)
    other = dc.derive_decree_key_pair("другой ключ без единого общего слова но всё же длинный")
    document = dc.sign_decree(_fields(), signer)
    foreign = dc.DecreeSignature(
        algorithm=document.signature.algorithm,
        publicKey=other.publicKeyBase64,
        signature=document.signature.signature,
        fingerprint=document.signature.fingerprint,
        signedAt=document.signature.signedAt,
    )
    verdict = dc.verify_decree(document, foreign)
    assert verdict.status == "invalid"
    assert re.search(r"не соответствует ключу", verdict.reason or "")


def test_derive_stable() -> None:
    a = dc.derive_decree_key_pair(PASSPHRASE)
    b = dc.derive_decree_key_pair(f"  {PASSPHRASE.upper()}  ")
    c = dc.derive_decree_key_pair("совершенно другая пара слов которых явно больше восьми штук")
    assert a.publicKeyBase64 == b.publicKeyBase64
    assert a.publicKeyBase64 != c.publicKeyBase64


def test_fingerprint_stable_and_grouped() -> None:
    first = dc.fingerprint_of(_fields())
    second = dc.fingerprint_of(_fields())
    changed = dc.fingerprint_of(_fields(number=2))
    assert first == second
    assert changed != first
    assert re.match(r"^([0-9A-F]{4} ){15}[0-9A-F]{4}$", dc.group_fingerprint(first))


def test_hc256_deterministic() -> None:
    key = bytes([1]) * 32
    iv = bytes([2]) * 32
    a = dc.HC256(key, iv).stream(48)
    b = dc.HC256(key, iv).stream(48)
    c = dc.HC256(key, bytes([3]) * 32).stream(48)
    assert list(a) == list(b)
    assert list(a) != list(c)
    assert len(set(a[:16])) > 1


def test_next_number() -> None:
    base = _fields()
    empty_sig = dc.DecreeSignature("", "", "", "", "")
    documents = [
        dc.SignedDecree(**{**asdict(base), "id": "x", "signature": empty_sig}),
        dc.SignedDecree(**{**asdict(base), "id": "y", "number": 2, "signature": empty_sig}),
        dc.SignedDecree(**{**asdict(base), "id": "z", "kind": "order", "signature": empty_sig}),
    ]
    assert dc.next_decree_number(documents, "decree", 12) == 3
    assert dc.next_decree_number(documents, "order", 12) == 2
    assert dc.next_decree_number([], "decree", 13) == 1


def test_passphrase_issue() -> None:
    assert re.search(r"не меньше 8 слов", dc.passphrase_issue("три слова") or "")
    assert dc.passphrase_issue(PASSPHRASE) is None


def test_base64_round_trip() -> None:
    data = bytes([0, 1, 127, 200, 255])
    assert list(dc.base64_to_bytes(dc.bytes_to_base64(data))) == list(data)


def test_normalize() -> None:
    keys = dc.derive_decree_key_pair(PASSPHRASE)
    document = dc.sign_decree(_fields(), keys)
    state = dc.normalize_decree_state(
        {"documents": [asdict(document), {"kind": "decree"}, None, "x"]}
    )
    assert len(state.documents) == 1
    assert state.documents[0].body == _fields().body
    assert dc.verify_decree(state.documents[0], state.documents[0].signature).status == "valid"
    assert dc.normalize_decree_state(None) == dc.empty_decree_state()
    assert dc.normalize_decree_state({"documents": "nope"}) == dc.empty_decree_state()


def test_format_text() -> None:
    keys = dc.derive_decree_key_pair(PASSPHRASE)
    document = dc.sign_decree(_fields(), keys)
    text = dc.format_decree_text(document)
    assert "УКАЗ № 1/12" in text
    assert "Отпечаток: " + document.signature.fingerprint in text
    assert f"Подпись: {document.signature.signature}" in text