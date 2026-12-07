"""Unit tests for UAD 3.6 & UCD MISMO v3.6 appraisal rules."""

from __future__ import annotations

from uad36_mismo_xml_gate.engine import (
    check_comparable_adjustments,
    validate_condition_rating,
    validate_quality_rating,
    validate_uad36_xml,
    verify_canonical_receipt,
)

VALID_UAD36_XML = """<?xml version="1.0" encoding="UTF-8"?>
<MESSAGE MISMOReferenceModelIdentifier="3.6">
  <AppraisalIdentifier>UAD-2026-8801</AppraisalIdentifier>
  <ValuationEffectiveDate>2026-05-10</ValuationEffectiveDate>
  <PropertyValuationAmount>460000.00</PropertyValuationAmount>
  <AppraisalConditionType>AsIs</AppraisalConditionType>
  <GSEInvestorType>FNMA</GSEInvestorType>
  <AppraiserLicenseIdentifier>CA-AR-123456</AppraiserLicenseIdentifier>
  <AppraiserName>Jane Doe, SRA</AppraiserName>
  <SUBJECT_PROPERTY>
    <AddressLineText>123 Oak Ridge Way</AddressLineText>
    <CityName>Sacramento</CityName>
    <StateCode>CA</StateCode>
    <PostalCode>95814</PostalCode>
    <PropertyConditionRating>C3</PropertyConditionRating>
    <PropertyQualityRating>Q3</PropertyQualityRating>
    <GrossLivingAreaSquareFeet>2100</GrossLivingAreaSquareFeet>
  </SUBJECT_PROPERTY>
  <COMPARABLE_SALES>
    <COMPARABLE_SALE>
      <ComparableSaleIdentifier>1</ComparableSaleIdentifier>
      <SalePriceAmount>450000.00</SalePriceAmount>
      <NetAdjustmentAmount>10000.00</NetAdjustmentAmount>
      <GrossAdjustmentAmount>20000.00</GrossAdjustmentAmount>
      <AdjustedSalePriceAmount>460000.00</AdjustedSalePriceAmount>
      <PropertyConditionRating>C3</PropertyConditionRating>
      <PropertyQualityRating>Q3</PropertyQualityRating>
      <GrossLivingAreaSquareFeet>2050</GrossLivingAreaSquareFeet>
      <ProximityToSubjectMiles>0.4</ProximityToSubjectMiles>
      <DaysOnMarket>18</DaysOnMarket>
    </COMPARABLE_SALE>
    <COMPARABLE_SALE>
      <ComparableSaleIdentifier>2</ComparableSaleIdentifier>
      <SalePriceAmount>475000.00</SalePriceAmount>
      <NetAdjustmentAmount>-10000.00</NetAdjustmentAmount>
      <GrossAdjustmentAmount>25000.00</GrossAdjustmentAmount>
      <AdjustedSalePriceAmount>465000.00</AdjustedSalePriceAmount>
      <PropertyConditionRating>C2</PropertyConditionRating>
      <PropertyQualityRating>Q3</PropertyQualityRating>
      <GrossLivingAreaSquareFeet>2200</GrossLivingAreaSquareFeet>
      <ProximityToSubjectMiles>0.6</ProximityToSubjectMiles>
      <DaysOnMarket>22</DaysOnMarket>
    </COMPARABLE_SALE>
    <COMPARABLE_SALE>
      <ComparableSaleIdentifier>3</ComparableSaleIdentifier>
      <SalePriceAmount>440000.00</SalePriceAmount>
      <NetAdjustmentAmount>15000.00</NetAdjustmentAmount>
      <GrossAdjustmentAmount>25000.00</GrossAdjustmentAmount>
      <AdjustedSalePriceAmount>455000.00</AdjustedSalePriceAmount>
      <PropertyConditionRating>C3</PropertyConditionRating>
      <PropertyQualityRating>Q3</PropertyQualityRating>
      <GrossLivingAreaSquareFeet>1980</GrossLivingAreaSquareFeet>
      <ProximityToSubjectMiles>0.8</ProximityToSubjectMiles>
      <DaysOnMarket>14</DaysOnMarket>
    </COMPARABLE_SALE>
  </COMPARABLE_SALES>
</MESSAGE>
"""


def test_valid_uad36_xml_passes() -> None:
    report = validate_uad36_xml(VALID_UAD36_XML)
    assert report.valid is True
    assert report.error_count == 0
    assert report.warning_count == 0
    assert report.comp_count == 3
    assert len(report.receipt_sha256) == 64
    assert verify_canonical_receipt(VALID_UAD36_XML, report.receipt_sha256) is True


def test_condition_and_quality_ratings() -> None:
    for c in ("C1", "C2", "C3", "C4", "C5", "C6"):
        assert validate_condition_rating(c) is True
    assert validate_condition_rating("C7") is False
    for q in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
        assert validate_quality_rating(q) is True
    assert validate_quality_rating("Q0") is False


def test_comparable_adjustment_guidelines() -> None:
    ok = check_comparable_adjustments(400000.0, 420000.0, 20000.0, 40000.0)
    assert ok["arithmetic_ok"] is True
    assert ok["net_within_guideline"] is True
    assert ok["gross_within_guideline"] is True

    warn = check_comparable_adjustments(400000.0, 480000.0, 80000.0, 120000.0)
    assert warn["arithmetic_ok"] is True
    assert warn["net_within_guideline"] is False
    assert warn["gross_within_guideline"] is False
