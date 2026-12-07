"""Property-based invariant tests for UAD 3.6 adjustments and receipt determinism."""

from __future__ import annotations

import random

from tests.unit.test_uad_rules import VALID_UAD36_XML
from uad36_mismo_xml_gate.engine import check_comparable_adjustments, validate_uad36_xml


def test_property_receipt_determinism() -> None:
    first = validate_uad36_xml(VALID_UAD36_XML)
    for _ in range(10):
        nxt = validate_uad36_xml(VALID_UAD36_XML)
        assert nxt.receipt_sha256 == first.receipt_sha256
        assert nxt.findings == first.findings


def test_property_comp_adjustment_scaling_invariant() -> None:
    rng = random.Random(3636)
    for _ in range(50):
        sale_price = round(rng.uniform(100000.0, 2000000.0), 2)
        net_adj = round(sale_price * rng.uniform(-0.14, 0.14), 2)
        gross_adj = round(abs(net_adj) + sale_price * rng.uniform(0.0, 0.08), 2)
        adjusted = round(sale_price + net_adj, 2)
        res = check_comparable_adjustments(sale_price, adjusted, net_adj, gross_adj)
        assert res["arithmetic_ok"] is True
        assert res["net_within_guideline"] is True
        assert res["gross_within_guideline"] is True


def test_property_exceeding_15_percent_net_flags_guideline() -> None:
    rng = random.Random(1525)
    for _ in range(25):
        sale_price = round(rng.uniform(150000.0, 900000.0), 2)
        net_adj = round(sale_price * rng.uniform(0.16, 0.35), 2)
        res = check_comparable_adjustments(sale_price, sale_price + net_adj, net_adj, net_adj)
        assert res["arithmetic_ok"] is True
        assert res["net_within_guideline"] is False
