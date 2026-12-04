"""Fresh tests for contracts engine (no TS test existed)."""

from __future__ import annotations

from emporium_core.engines.contracts import SAMPLE_CONTRACTS, generate_contract
from emporium_core.rng import create_seeded_random


def test_samples() -> None:
    assert len(SAMPLE_CONTRACTS) == 2
    assert SAMPLE_CONTRACTS[0].id == "contract_vip_01"
    assert SAMPLE_CONTRACTS[0].reward_funds == 45000
    assert SAMPLE_CONTRACTS[1].weeks_remaining == 4


def test_generate_deterministic_with_seed() -> None:
    a = generate_contract(None, create_seeded_random(42).random)
    b = generate_contract(None, create_seeded_random(42).random)
    assert a.id == b.id
    assert a.client_name == b.client_name
    assert a.reward_funds == b.reward_funds


def test_generate_ranges() -> None:
    rng = create_seeded_random(7).random
    for _ in range(50):
        c = generate_contract(None, rng)
        assert c.id.startswith("contract_")
        assert 30000 <= c.reward_funds < 60000
        assert c.reward_reputation == c.reward_funds // 5000
        assert 65 <= c.required_attractiveness < 85
        assert c.status == "active"