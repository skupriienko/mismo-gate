"""Example: Validate a UAD 3.6 / MISMO v3.6 appraisal XML and verify its SHA-256 receipt."""

from __future__ import annotations

from mismo_gate import (
    check_comparable_adjustments,
    validate_uad36_xml,
    verify_canonical_receipt,
)

SAMPLE_UAD36_XML = """<?xml version="1.0" encoding="UTF-8"?>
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
      <GrossLivingAreaSquareFeet>2000</GrossLivingAreaSquareFeet>
      <ProximityToSubjectMiles>0.8</ProximityToSubjectMiles>
      <DaysOnMarket>30</DaysOnMarket>
    </COMPARABLE_SALE>
  </COMPARABLE_SALES>
</MESSAGE>
"""


def main() -> None:
    report = validate_uad36_xml(SAMPLE_UAD36_XML)
    print(f"valid={report.valid} errors={report.error_count} warnings={report.warning_count}")
    print(f"receipt_sha256={report.receipt_sha256}")
    assert report.valid, f"Expected valid report, got findings: {report.findings}"  # noqa: S101

    verified = verify_canonical_receipt(SAMPLE_UAD36_XML, report.receipt_sha256)
    print(f"receipt_verified={verified}")
    assert verified  # noqa: S101

    comp_check = check_comparable_adjustments(
        sale_price=450000.0,
        adjusted_price=460000.0,
        net_adjustment=10000.0,
        gross_adjustment=20000.0,
    )
    print(f"comp_check={comp_check}")


if __name__ == "__main__":
    main()
