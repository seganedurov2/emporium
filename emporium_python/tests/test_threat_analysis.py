"""Parity tests for ``emporium_core.security.threat_analysis``."""
from __future__ import annotations

from emporium_core.security import threat_analysis as ta


def test_tables() -> None:
    assert len(ta.PROTECTION_METHODS) == 10
    assert len(ta.THREATS) == 10
    implemented = ta.implementedProtectionIds()
    assert implemented == ["enc_at_rest", "tls_wss", "audit_log"]


def test_lookups() -> None:
    assert ta.threatById("T01") is not None
    assert ta.threatById("nope") is None
    assert ta.protectionById("rbac") is not None
    assert ta.protectionById("nope") is None


def test_filters() -> None:
    access = ta.threatsByCategory("access")
    assert {t.id for t in access} == {"T01", "T05", "T09", "T10"}
    critical = ta.threatsBySeverity("critical")
    assert {t.id for t in critical} == {"T01", "T06"}


def test_protections_for_threat() -> None:
    prots = ta.protectionsForThreat("T01")
    assert [p.id for p in prots] == ["rbac", "mfa", "physical_access_control", "audit_log"]
    assert ta.protectionsForThreat("nope") == []


def test_severity_rank() -> None:
    assert ta.severityRank("low") == 0
    assert ta.severityRank("critical") == 3
    assert ta.severityRank("bogus") == 0  # type: ignore[arg-type]


def test_all_protections_implemented_false() -> None:
    assert ta.allProtectionsImplemented() is False
