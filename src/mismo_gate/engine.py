"""Deterministic UAD 3.6 & UCD MISMO v3.6 appraisal validation engine."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from typing import Any

from .models import (
    ComparableSale,
    RuleFinding,
    Severity,
    SubjectProperty,
    UadAppraisalDocument,
    ValidationReport,
)

RULE_ENGINE_VERSION = "1.0.0"

RULES_EVALUATED: tuple[str, ...] = (
    "MISMO-XML-01",
    "UAD-CARD-02",
    "UAD-RAT-03",
    "UAD-COMP-04",
    "UAD-VAL-05",
    "UAD-UCD-06",
    "AUDIT-SHA-07",
)

VALID_CONDITION_RATINGS: frozenset[str] = frozenset({"C1", "C2", "C3", "C4", "C5", "C6"})
VALID_QUALITY_RATINGS: frozenset[str] = frozenset({"Q1", "Q2", "Q3", "Q4", "Q5", "Q6"})
VALID_GSE_INVESTORS: frozenset[str] = frozenset({"FNMA", "FHLMC", "FANNIE_MAE", "FREDDIE_MAC"})
US_STATES: frozenset[str] = frozenset(
    {
        "AL",
        "AK",
        "AZ",
        "AR",
        "CA",
        "CO",
        "CT",
        "DE",
        "FL",
        "GA",
        "HI",
        "ID",
        "IL",
        "IN",
        "IA",
        "KS",
        "KY",
        "LA",
        "ME",
        "MD",
        "MA",
        "MI",
        "MN",
        "MS",
        "MO",
        "MT",
        "NE",
        "NV",
        "NH",
        "NJ",
        "NM",
        "NY",
        "NC",
        "ND",
        "OH",
        "OK",
        "OR",
        "PA",
        "RI",
        "SC",
        "SD",
        "TN",
        "TX",
        "UT",
        "VT",
        "VA",
        "WA",
        "WV",
        "WI",
        "WY",
        "DC",
        "PR",
        "VI",
        "GU",
        "AS",
        "MP",
    }
)
POSTAL_RE = re.compile(r"^\d{5}(?:-\d{4})?$")

NET_ADJUSTMENT_THRESHOLD = 0.15
GROSS_ADJUSTMENT_THRESHOLD = 0.25


def validate_condition_rating(rating: str) -> bool:
    """Validate UAD Condition Rating (C1-C6)."""
    return rating.strip().upper() in VALID_CONDITION_RATINGS


def validate_quality_rating(rating: str) -> bool:
    """Validate UAD Quality Rating (Q1-Q6)."""
    return rating.strip().upper() in VALID_QUALITY_RATINGS


def check_comparable_adjustments(
    sale_price: float,
    adjusted_price: float,
    net_adjustment: float,
    gross_adjustment: float,
) -> dict[str, Any]:
    """Verify comparable sale adjustment math and GSE 15% net / 25% gross guidelines."""
    if not math.isfinite(sale_price) or sale_price <= 0.0:
        return {
            "arithmetic_ok": False,
            "net_within_guideline": False,
            "gross_within_guideline": False,
            "net_pct": None,
            "gross_pct": None,
            "error": "Sale price must be positive",
        }
    expected_adj = sale_price + net_adjustment
    arithmetic_ok = abs(expected_adj - adjusted_price) <= 1.0
    net_pct = abs(net_adjustment) / sale_price
    gross_pct = abs(gross_adjustment) / sale_price
    return {
        "arithmetic_ok": arithmetic_ok,
        "net_within_guideline": net_pct <= NET_ADJUSTMENT_THRESHOLD + 1e-9,
        "gross_within_guideline": gross_pct <= GROSS_ADJUSTMENT_THRESHOLD + 1e-9,
        "net_pct": round(net_pct * 100.0, 2),
        "gross_pct": round(gross_pct * 100.0, 2),
        "error": (
            None if arithmetic_ok else f"Adjusted price {adjusted_price:.2f} != {expected_adj:.2f}"
        ),
    }


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _find_child(elem: ET.Element | None, name: str) -> ET.Element | None:
    if elem is None:
        return None
    for child in elem:
        if _local_name(child.tag) == name:
            return child
    return None


def _find_children(elem: ET.Element | None, name: str) -> list[ET.Element]:
    if elem is None:
        return []
    return [child for child in elem if _local_name(child.tag) == name]


def _find_descendant(elem: ET.Element | None, name: str) -> ET.Element | None:
    if elem is None:
        return None
    for node in elem.iter():
        if _local_name(node.tag) == name:
            return node
    return None


def _child_text(elem: ET.Element | None, *path: str) -> str | None:
    cur = elem
    for step in path:
        if cur is None:
            return None
        cur = _find_child(cur, step)
    if cur is None or cur.text is None:
        return None
    stripped = cur.text.strip()
    return stripped if stripped else None


def _desc_text(elem: ET.Element | None, name: str) -> str | None:
    found = _find_descendant(elem, name)
    if found is None or found.text is None:
        return None
    stripped = found.text.strip()
    return stripped if stripped else None


def _parse_float(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        val = float(raw)
        return val if math.isfinite(val) else None
    except ValueError:
        return None


def _parse_int(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def parse_uad36_xml(xml_text: str) -> UadAppraisalDocument:
    """Safely parse UAD 3.6 / MISMO v3.6 XML into a normalized UadAppraisalDocument."""
    lowered = xml_text.lower()
    if "<!doctype" in lowered or "<!entity" in lowered:
        raise ValueError("XML DOCTYPE and ENTITY declarations are forbidden (XXE guard)")
    root = ET.fromstring(xml_text)  # nosec B314
    root_name = _local_name(root.tag)
    if root_name not in {"MESSAGE", "UadAppraisalReport", "DEAL"}:
        raise ValueError(
            f"Unsupported root element '{root_name}' (expected MESSAGE/UadAppraisalReport)"
        )

    mismo_ver = root.attrib.get("MISMOReferenceModelIdentifier") or _desc_text(
        root, "MISMOReferenceModelIdentifier"
    )
    appraisal_id = _desc_text(root, "AppraisalIdentifier") or _desc_text(root, "LoanIdentifier")
    effective_date = _desc_text(root, "ValuationEffectiveDate") or _desc_text(root, "EffectiveDate")
    val_amt = _parse_float(
        _desc_text(root, "PropertyValuationAmount") or _desc_text(root, "AppraisedValueAmount")
    )
    val_cond = _desc_text(root, "AppraisalConditionType") or _desc_text(root, "ValuationCondition")
    gse_inv = _desc_text(root, "GSEInvestorType")
    appraiser_lic = _desc_text(root, "AppraiserLicenseIdentifier")
    appraiser_name = _desc_text(root, "AppraiserName") or _desc_text(root, "FullName")

    subj_el = _find_descendant(root, "SUBJECT_PROPERTY")
    if subj_el is None:
        subj_el = _find_descendant(root, "SubjectProperty")
    subject: SubjectProperty | None = None
    if subj_el is not None:
        subject = SubjectProperty(
            street_address=_desc_text(subj_el, "AddressLineText")
            or _desc_text(subj_el, "StreetAddress"),
            city=_desc_text(subj_el, "CityName"),
            state_code=_desc_text(subj_el, "StateCode"),
            postal_code=_desc_text(subj_el, "PostalCode"),
            condition_rating=_desc_text(subj_el, "PropertyConditionRating"),
            quality_rating=_desc_text(subj_el, "PropertyQualityRating"),
            gla_sqft=_parse_float(_desc_text(subj_el, "GrossLivingAreaSquareFeet")),
        )

    comps_container = _find_descendant(root, "COMPARABLE_SALES")
    if comps_container is None:
        comps_container = _find_descendant(root, "ComparableSales")
    comp_elements = _find_children(comps_container, "COMPARABLE_SALE")
    if not comp_elements:
        comp_elements = _find_children(comps_container, "ComparableSale")

    comparables: list[ComparableSale] = []
    for idx, comp_el in enumerate(comp_elements, start=1):
        comp_id = _child_text(comp_el, "ComparableSaleIdentifier") or str(idx)
        sale_price = _parse_float(_desc_text(comp_el, "SalePriceAmount"))
        adj_price = _parse_float(_desc_text(comp_el, "AdjustedSalePriceAmount"))
        net_adj = _parse_float(_desc_text(comp_el, "NetAdjustmentAmount")) or 0.0
        gross_adj = _parse_float(_desc_text(comp_el, "GrossAdjustmentAmount")) or 0.0
        comparables.append(
            ComparableSale(
                comp_id=comp_id,
                sale_price=sale_price,
                adjusted_sale_price=adj_price,
                net_adjustment=net_adj,
                gross_adjustment=gross_adj,
                condition_rating=_desc_text(comp_el, "PropertyConditionRating"),
                quality_rating=_desc_text(comp_el, "PropertyQualityRating"),
                gla_sqft=_parse_float(_desc_text(comp_el, "GrossLivingAreaSquareFeet")),
                proximity_miles=_parse_float(_desc_text(comp_el, "ProximityToSubjectMiles")),
                days_on_market=_parse_int(_desc_text(comp_el, "DaysOnMarket")),
            )
        )

    return UadAppraisalDocument(
        mismo_version=mismo_ver,
        appraisal_id=appraisal_id,
        effective_date=effective_date,
        valuation_amount=val_amt,
        valuation_condition=val_cond,
        gse_investor=gse_inv,
        appraiser_license=appraiser_lic,
        appraiser_name=appraiser_name,
        subject=subject,
        comparables=tuple(comparables),
    )


def compute_canonical_receipt(
    doc: UadAppraisalDocument,
    findings: tuple[RuleFinding, ...],
) -> str:
    """Compute deterministic canonical SHA-256 audit receipt."""
    payload: dict[str, Any] = {
        "engine_version": RULE_ENGINE_VERSION,
        "mismo_version": doc.mismo_version,
        "appraisal_id": doc.appraisal_id,
        "effective_date": doc.effective_date,
        "valuation_amount": doc.valuation_amount,
        "comp_count": len(doc.comparables),
        "findings": [
            {
                "rule_id": f.rule_id,
                "severity": f.severity.value,
                "field_path": f.field_path,
                "message": f.message,
            }
            for f in findings
        ],
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_uad36_xml(xml_text: str) -> ValidationReport:
    """Validate a UAD 3.6 / MISMO v3.6 appraisal XML document deterministically."""
    findings: list[RuleFinding] = []
    try:
        doc = parse_uad36_xml(xml_text)
    except (ET.ParseError, ValueError) as exc:
        findings.append(
            RuleFinding("MISMO-XML-01", Severity.ERROR, f"XML parsing/security failure: {exc}")
        )
        empty = UadAppraisalDocument(None, None, None, None, None, None, None, None, None)
        receipt = compute_canonical_receipt(empty, tuple(findings))
        return ValidationReport(
            valid=False,
            appraisal_id=None,
            mismo_version=None,
            valuation_amount=None,
            comp_count=0,
            findings=tuple(findings),
            receipt_sha256=receipt,
            rules_evaluated=RULES_EVALUATED,
        )

    # UAD-CARD-02: GSE Cardinality
    if doc.mismo_version != "3.6":
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                f"Expected MISMOReferenceModelIdentifier '3.6', got '{doc.mismo_version}'",
                "MISMOReferenceModelIdentifier",
            )
        )
    if not doc.appraisal_id:
        findings.append(
            RuleFinding(
                "UAD-CARD-02", Severity.ERROR, "Missing AppraisalIdentifier", "AppraisalIdentifier"
            )
        )
    if not doc.effective_date:
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                "Missing ValuationEffectiveDate",
                "ValuationEffectiveDate",
            )
        )
    else:
        try:
            dt.date.fromisoformat(doc.effective_date)
        except ValueError:
            findings.append(
                RuleFinding(
                    "UAD-CARD-02",
                    Severity.ERROR,
                    f"ValuationEffectiveDate '{doc.effective_date}' is not ISO YYYY-MM-DD",
                    "ValuationEffectiveDate",
                )
            )
    if doc.valuation_amount is None or doc.valuation_amount <= 0.0:
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                "PropertyValuationAmount must be present and > 0",
                "PropertyValuationAmount",
            )
        )
    if not doc.appraiser_license or not doc.appraiser_name:
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                "Missing AppraiserLicenseIdentifier or AppraiserName",
                "APPRAISER",
            )
        )
    if doc.subject is None or not doc.subject.street_address or not doc.subject.city:
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                "Missing SubjectProperty address fields",
                "SUBJECT_PROPERTY",
            )
        )
    if len(doc.comparables) < 3:
        findings.append(
            RuleFinding(
                "UAD-CARD-02",
                Severity.ERROR,
                f"GSE UAD requires >= 3 closed comparable sales, found {len(doc.comparables)}",
                "COMPARABLE_SALES",
            )
        )

    # UAD-RAT-03: Condition & Quality Ratings (C1-C6 / Q1-Q6)
    if doc.subject is not None:
        if not doc.subject.condition_rating or not validate_condition_rating(
            doc.subject.condition_rating
        ):
            findings.append(
                RuleFinding(
                    "UAD-RAT-03",
                    Severity.ERROR,
                    f"Invalid Subject PropertyConditionRating '{doc.subject.condition_rating}'",
                    "SUBJECT_PROPERTY/PropertyConditionRating",
                )
            )
        elif (
            doc.subject.condition_rating.upper() == "C6"
            and (doc.valuation_condition or "").lower() == "asis"
        ):
            findings.append(
                RuleFinding(
                    "UAD-RAT-03",
                    Severity.ERROR,
                    "C6 subject property cannot be appraised 'AsIs' for GSE delivery",
                    "SUBJECT_PROPERTY/PropertyConditionRating",
                )
            )
        if not doc.subject.quality_rating or not validate_quality_rating(
            doc.subject.quality_rating
        ):
            findings.append(
                RuleFinding(
                    "UAD-RAT-03",
                    Severity.ERROR,
                    f"Invalid Subject PropertyQualityRating '{doc.subject.quality_rating}'",
                    "SUBJECT_PROPERTY/PropertyQualityRating",
                )
            )

    adj_prices: list[float] = []
    for comp in doc.comparables:
        if not comp.condition_rating or not validate_condition_rating(comp.condition_rating):
            findings.append(
                RuleFinding(
                    "UAD-RAT-03",
                    Severity.ERROR,
                    f"Comp {comp.comp_id} invalid ConditionRating '{comp.condition_rating}'",
                    f"COMPARABLE_SALE[{comp.comp_id}]/PropertyConditionRating",
                )
            )
        if not comp.quality_rating or not validate_quality_rating(comp.quality_rating):
            findings.append(
                RuleFinding(
                    "UAD-RAT-03",
                    Severity.ERROR,
                    f"Comp {comp.comp_id} invalid QualityRating '{comp.quality_rating}'",
                    f"COMPARABLE_SALE[{comp.comp_id}]/PropertyQualityRating",
                )
            )

        # UAD-COMP-04: Comparable Sales Adjustment & Thresholds
        if comp.sale_price is None or comp.adjusted_sale_price is None:
            findings.append(
                RuleFinding(
                    "UAD-COMP-04",
                    Severity.ERROR,
                    f"Comp {comp.comp_id} missing SalePriceAmount or AdjustedSalePriceAmount",
                    f"COMPARABLE_SALE[{comp.comp_id}]",
                )
            )
        else:
            adj_prices.append(comp.adjusted_sale_price)
            check = check_comparable_adjustments(
                sale_price=comp.sale_price,
                adjusted_price=comp.adjusted_sale_price,
                net_adjustment=comp.net_adjustment,
                gross_adjustment=comp.gross_adjustment,
            )
            if not check["arithmetic_ok"]:
                findings.append(
                    RuleFinding(
                        "UAD-COMP-04",
                        Severity.ERROR,
                        f"Comp {comp.comp_id}: {check['error']}",
                        f"COMPARABLE_SALE[{comp.comp_id}]/AdjustedSalePriceAmount",
                    )
                )
            if not check["net_within_guideline"]:
                findings.append(
                    RuleFinding(
                        "UAD-COMP-04",
                        Severity.WARNING,
                        f"Comp {comp.comp_id} net adjustment {check['net_pct']}% exceeds 15% GSE",
                        f"COMPARABLE_SALE[{comp.comp_id}]/NetAdjustmentAmount",
                    )
                )
            if not check["gross_within_guideline"]:
                findings.append(
                    RuleFinding(
                        "UAD-COMP-04",
                        Severity.WARNING,
                        f"Comp {comp.comp_id} gross adjustment {check['gross_pct']}% > 25% GSE",
                        f"COMPARABLE_SALE[{comp.comp_id}]/GrossAdjustmentAmount",
                    )
                )

    # UAD-VAL-05: Valuation Bracketing
    if doc.valuation_amount is not None and adj_prices:
        low, high = min(adj_prices), max(adj_prices)
        if doc.valuation_amount < low or doc.valuation_amount > high:
            findings.append(
                RuleFinding(
                    "UAD-VAL-05",
                    Severity.WARNING,
                    f"Valuation {doc.valuation_amount:.2f} is outside comp adjusted range "
                    f"[{low:.2f}, {high:.2f}]",
                    "PropertyValuationAmount",
                )
            )

    # UAD-UCD-06: State / Postal / GSE Investor
    if doc.subject is not None:
        if not doc.subject.state_code or doc.subject.state_code.upper() not in US_STATES:
            findings.append(
                RuleFinding(
                    "UAD-UCD-06",
                    Severity.ERROR,
                    f"Invalid US StateCode '{doc.subject.state_code}'",
                    "SUBJECT_PROPERTY/StateCode",
                )
            )
        if not doc.subject.postal_code or not POSTAL_RE.match(doc.subject.postal_code):
            findings.append(
                RuleFinding(
                    "UAD-UCD-06",
                    Severity.ERROR,
                    f"Invalid US PostalCode '{doc.subject.postal_code}'",
                    "SUBJECT_PROPERTY/PostalCode",
                )
            )
    if doc.gse_investor and doc.gse_investor.upper() not in VALID_GSE_INVESTORS:
        findings.append(
            RuleFinding(
                "UAD-UCD-06",
                Severity.ERROR,
                f"Invalid GSEInvestorType '{doc.gse_investor}'",
                "GSEInvestorType",
            )
        )

    ordered_findings = tuple(findings)
    receipt = compute_canonical_receipt(doc, ordered_findings)
    is_valid = not any(f.severity == Severity.ERROR for f in ordered_findings)
    return ValidationReport(
        valid=is_valid,
        appraisal_id=doc.appraisal_id,
        mismo_version=doc.mismo_version,
        valuation_amount=doc.valuation_amount,
        comp_count=len(doc.comparables),
        findings=ordered_findings,
        receipt_sha256=receipt,
        rules_evaluated=RULES_EVALUATED,
    )


def verify_canonical_receipt(xml_text: str, expected_sha256: str) -> bool:
    """Recompute canonical SHA-256 receipt and compare."""
    cleaned = expected_sha256.strip().lower()
    if len(cleaned) != 64:
        return False
    report = validate_uad36_xml(xml_text)
    return report.receipt_sha256 == cleaned
