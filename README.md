# mismo-gate

![Version](https://img.shields.io/badge/version-0.1.1-blue)

**Stop GSE appraisal rejections before submission.** A single mismatched comparable adjustment, missing `C1`–`C6`/`Q1`–`Q6` rating, or unbracketed valuation bounces a Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 XML package back into manual underwriting. `mismo-gate` catches those defects locally in milliseconds with zero runtime dependencies.

## Verified Examples

Run the bundled example:

```bash
python examples/validate_appraisal.py
```

CLI verification:

```bash
mismo-gate check-ratings --condition C3 --quality Q3
mismo-gate check-comp --sale-price 450000 --adjusted-price 460000 --net-adj 10000 --gross-adj 20000
mismo-gate validate appraisal.xml --format json
mismo-gate-mcp
```

Python API:

```python
from mismo_gate import validate_uad36_xml, verify_canonical_receipt

report = validate_uad36_xml(xml_text)
assert report.valid
assert verify_canonical_receipt(xml_text, report.receipt_sha256)
```

## Technical Architecture & Specialist Reference

- **Zero-Dependency Stdlib Core (`src/mismo_gate/engine.py`):** Pure Python 3.11+ `xml.etree.ElementTree` gated by pre-parse `<!DOCTYPE` / `<!ENTITY` XXE rejection (`MISMO-XML-01`).
- **7 Deterministic Rule Families:** `MISMO-XML-01` (XXE/XML), `UAD-CARD-02` (MISMO 3.6 cardinality, `>=3` comps), `UAD-RAT-03` (`C1`–`C6`/`Q1`–`Q6`), `UAD-COMP-04` (adjustment math + `15%` net / `25%` gross GSE thresholds), `UAD-VAL-05` (valuation bracketing), `UAD-UCD-06` (US state/ZIP+4/`FNMA`\|`FHLMC`), `AUDIT-SHA-07` (canonical SHA-256 receipt).
- **MCP `2026-07-28` Stdio Server (`mismo-gate-mcp`):** 4 MiB frame guard exposing `validate_uad36_xml`, `check_uad_ratings`, `check_comparable_adjustments`, `verify_audit_receipt`, and `check_license_status`.
- **Full Specification:** See [docs/spec.md](docs/spec.md).

## When NOT to Use

- Do not use `mismo-gate` as a substitute for Fannie Mae UCDP / Freddie Mac LCA live portal submission or licensed appraiser review.
- Do not use it for non-US mortgage schemas or legacy UAD 2.6 flat-file formats.

## License

Dual-licensed under Apache-2.0 (`LICENSE`) and Commercial Enterprise Terms (`LICENSE-COMMERCIAL.md`). Free for organizations with `<200` employees and `<$10M` ARR.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
