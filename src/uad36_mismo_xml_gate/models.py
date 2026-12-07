"""Data models for uad36-mismo-xml-gate."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    """Finding severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True, slots=True)
class SubjectProperty:
    """Normalized subject property metadata."""

    street_address: str | None
    city: str | None
    state_code: str | None
    postal_code: str | None
    condition_rating: str | None
    quality_rating: str | None
    gla_sqft: float | None = None


@dataclass(frozen=True, slots=True)
class ComparableSale:
    """Normalized comparable sale record."""

    comp_id: str
    sale_price: float | None
    adjusted_sale_price: float | None
    net_adjustment: float
    gross_adjustment: float
    condition_rating: str | None
    quality_rating: str | None
    gla_sqft: float | None = None
    proximity_miles: float | None = None
    days_on_market: int | None = None


@dataclass(frozen=True, slots=True)
class UadAppraisalDocument:
    """Normalized UAD 3.6 / MISMO v3.6 appraisal document."""

    mismo_version: str | None
    appraisal_id: str | None
    effective_date: str | None
    valuation_amount: float | None
    valuation_condition: str | None
    gse_investor: str | None
    appraiser_license: str | None
    appraiser_name: str | None
    subject: SubjectProperty | None
    comparables: tuple[ComparableSale, ...] = ()


@dataclass(frozen=True, slots=True)
class RuleFinding:
    """Single deterministic compliance rule finding."""

    rule_id: str
    severity: Severity
    message: str
    field_path: str = "document"

    def to_dict(self) -> dict[str, Any]:
        """Convert finding to a JSON-serializable dictionary."""
        return {
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "message": self.message,
            "field_path": self.field_path,
        }


@dataclass(frozen=True, slots=True)
class ValidationReport:
    """Complete deterministic UAD 3.6 / MISMO v3.6 validation report."""

    valid: bool
    appraisal_id: str | None
    mismo_version: str | None
    valuation_amount: float | None
    comp_count: int
    findings: tuple[RuleFinding, ...] = field(default_factory=tuple)
    receipt_sha256: str = ""
    rules_evaluated: tuple[str, ...] = field(default_factory=tuple)

    @property
    def error_count(self) -> int:
        """Count error-level findings."""
        return sum(1 for f in self.findings if f.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        """Count warning-level findings."""
        return sum(1 for f in self.findings if f.severity == Severity.WARNING)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to a JSON-serializable dictionary."""
        return {
            "valid": self.valid,
            "appraisal_id": self.appraisal_id,
            "mismo_version": self.mismo_version,
            "valuation_amount": self.valuation_amount,
            "comp_count": self.comp_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "rules_evaluated": list(self.rules_evaluated),
            "findings": [f.to_dict() for f in self.findings],
            "receipt_sha256": self.receipt_sha256,
        }
