"""Mutation tests verifying each UAD 3.6 / MISMO rule catches targeted faults."""

from __future__ import annotations

from tests.unit.test_uad_rules import VALID_UAD36_XML
from uad36_mismo_xml_gate.engine import validate_uad36_xml


def test_mutation_wrong_mismo_version_triggers_card_02() -> None:
    mutated = VALID_UAD36_XML.replace(
        'MISMOReferenceModelIdentifier="3.6"',
        'MISMOReferenceModelIdentifier="3.4"',
    )
    report = validate_uad36_xml(mutated)
    assert report.valid is False
    assert any(f.rule_id == "UAD-CARD-02" for f in report.findings)


def test_mutation_c6_asis_triggers_rat_03() -> None:
    mutated = VALID_UAD36_XML.replace(
        "<PropertyConditionRating>C3</PropertyConditionRating>",
        "<PropertyConditionRating>C6</PropertyConditionRating>",
        1,
    )
    report = validate_uad36_xml(mutated)
    assert report.valid is False
    assert any(f.rule_id == "UAD-RAT-03" for f in report.findings)


def test_mutation_comp_arithmetic_mismatch_triggers_comp_04() -> None:
    mutated = VALID_UAD36_XML.replace(
        "<AdjustedSalePriceAmount>460000.00</AdjustedSalePriceAmount>",
        "<AdjustedSalePriceAmount>500000.00</AdjustedSalePriceAmount>",
    )
    report = validate_uad36_xml(mutated)
    assert report.valid is False
    assert any(f.rule_id == "UAD-COMP-04" for f in report.findings)


def test_mutation_unbracketed_valuation_triggers_val_05_warning() -> None:
    mutated = VALID_UAD36_XML.replace(
        "<PropertyValuationAmount>460000.00</PropertyValuationAmount>",
        "<PropertyValuationAmount>650000.00</PropertyValuationAmount>",
    )
    report = validate_uad36_xml(mutated)
    assert report.warning_count >= 1
    assert any(f.rule_id == "UAD-VAL-05" for f in report.findings)


def test_mutation_invalid_state_and_zip_trigger_ucd_06() -> None:
    mutated = VALID_UAD36_XML.replace("<StateCode>CA</StateCode>", "<StateCode>ZZ</StateCode>")
    mutated = mutated.replace("<PostalCode>95814</PostalCode>", "<PostalCode>ABCDE</PostalCode>")
    report = validate_uad36_xml(mutated)
    assert report.valid is False
    ucd_findings = [f for f in report.findings if f.rule_id == "UAD-UCD-06"]
    assert len(ucd_findings) >= 2
