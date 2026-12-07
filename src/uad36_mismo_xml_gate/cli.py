"""CLI entrypoint for uad36-mismo-xml-gate."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .engine import (
    check_comparable_adjustments,
    validate_condition_rating,
    validate_quality_rating,
    validate_uad36_xml,
    verify_canonical_receipt,
)
from .license_guard import check_license_status


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="uad36-mismo-xml-gate",
        description="Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 Appraisal Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate a UAD 3.6 / MISMO v3.6 appraisal XML file")
    p_val.add_argument("xml_file", type=Path)
    p_val.add_argument("--format", choices=["json", "text"], default="json")

    p_rec = sub.add_parser("verify-receipt", help="Verify canonical SHA-256 audit receipt")
    p_rec.add_argument("xml_file", type=Path)
    p_rec.add_argument("sha256")

    p_rat = sub.add_parser("check-ratings", help="Check UAD C1-C6 and Q1-Q6 ratings")
    p_rat.add_argument("--condition", default=None)
    p_rat.add_argument("--quality", default=None)

    p_comp = sub.add_parser("check-comp", help="Check comparable sale adjustment math & GSE limits")
    p_comp.add_argument("--sale-price", type=float, required=True)
    p_comp.add_argument("--adjusted-price", type=float, required=True)
    p_comp.add_argument("--net-adj", type=float, required=True)
    p_comp.add_argument("--gross-adj", type=float, required=True)

    p_lic = sub.add_parser("license", help="Check offline commercial/community license status")
    p_lic.add_argument("--license-key", default=None)
    p_lic.add_argument("--employees", type=int, default=None)
    p_lic.add_argument("--arr-usd", type=int, default=None)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run CLI and return POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "validate":
        xml_path: Path = args.xml_file
        if not xml_path.is_file():
            print(json.dumps({"error": f"File not found: {xml_path}"}), file=sys.stderr)
            return 2
        xml_text = xml_path.read_text(encoding="utf-8")
        report = validate_uad36_xml(xml_text)
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            status = "VALID" if report.valid else "INVALID"
            print(
                f"{status} errors={report.error_count} warnings={report.warning_count} "
                f"receipt={report.receipt_sha256}"
            )
            for finding in report.findings:
                print(
                    f"  - [{finding.severity.value}] {finding.rule_id} "
                    f"({finding.field_path}): {finding.message}"
                )
        return 0 if report.valid else 1

    if args.command == "verify-receipt":
        xml_path = args.xml_file
        if not xml_path.is_file():
            print(json.dumps({"error": f"File not found: {xml_path}"}), file=sys.stderr)
            return 2
        xml_text = xml_path.read_text(encoding="utf-8")
        matched = verify_canonical_receipt(xml_text, args.sha256)
        print(json.dumps({"matched": matched, "expected": args.sha256}))
        return 0 if matched else 1

    if args.command == "check-ratings":
        results: dict[str, bool] = {}
        if args.condition is not None:
            results["condition_valid"] = validate_condition_rating(args.condition)
        if args.quality is not None:
            results["quality_valid"] = validate_quality_rating(args.quality)
        print(json.dumps(results, indent=2))
        return 0 if bool(results) and all(results.values()) else 1

    if args.command == "check-comp":
        res = check_comparable_adjustments(
            sale_price=args.sale_price,
            adjusted_price=args.adjusted_price,
            net_adjustment=args.net_adj,
            gross_adjustment=args.gross_adj,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["arithmetic_ok"] else 1

    if args.command == "license":
        lic = check_license_status(
            license_key=args.license_key,
            employees=args.employees,
            arr_usd=args.arr_usd,
        )
        print(json.dumps(lic.to_dict(), indent=2))
        return 0 if lic.licensed else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
