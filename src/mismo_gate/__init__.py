"""Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 Mortgage Appraisal Gate."""

from __future__ import annotations

from .engine import (
    check_comparable_adjustments,
    compute_canonical_receipt,
    parse_uad36_xml,
    validate_condition_rating,
    validate_quality_rating,
    validate_uad36_xml,
    verify_canonical_receipt,
)
from .license_guard import LicenseStatus, check_license_status, create_license_key
from .models import (
    ComparableSale,
    RuleFinding,
    Severity,
    SubjectProperty,
    UadAppraisalDocument,
    ValidationReport,
)

__version__ = "0.1.1"

__all__ = [
    "ComparableSale",
    "LicenseStatus",
    "RuleFinding",
    "Severity",
    "SubjectProperty",
    "UadAppraisalDocument",
    "ValidationReport",
    "__version__",
    "check_comparable_adjustments",
    "check_license_status",
    "compute_canonical_receipt",
    "create_license_key",
    "parse_uad36_xml",
    "validate_condition_rating",
    "validate_quality_rating",
    "validate_uad36_xml",
    "verify_canonical_receipt",
]
