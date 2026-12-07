# uad36-mismo-xml-gate

Deterministic compliance gate for **Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6** mortgage appraisal XML, **C1-C6 / Q1-Q6** condition and quality ratings, **Comparable Sales Adjustment** arithmetic and GSE thresholds, and **GSE Cardinality**.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library.
- **7 Deterministic Rule Families**:
  1. `MISMO-XML-01`: Safe MISMO v3.6 / UAD 3.6 XML parsing with DOCTYPE/ENTITY XXE rejection.
  2. `UAD-CARD-02`: GSE cardinality (MISMO 3.6 version, subject address, appraiser license, `>=3` closed comps).
  3. `UAD-RAT-03`: UAD Condition (`C1`-`C6`) and Quality (`Q1`-`Q6`) rating validation.
  4. `UAD-COMP-04`: Comparable sales adjustment arithmetic and 15% net / 25% gross GSE guidelines.
  5. `UAD-VAL-05`: Reconciled valuation bracketing against comparable adjusted sale prices.
  6. `UAD-UCD-06`: US state code, postal code, and GSE investor type (`FNMA` / `FHLMC`) checks.
  7. `AUDIT-SHA-07`: Deterministic canonical SHA-256 audit receipt generation and verification.
- **MCP 2026-07-28 Stdio Server**: 4 MiB payload guard, `initialize`, `ping`, `tools/list`, and `tools/call` with 5 domain tools.
- **Offline Commercial License Guard**: Free for organizations with `<200` employees and `<$10M` ARR; offline HMAC-SHA256 license key support for enterprise deployments.

## Quick Start

```bash
PYTHONPATH=src python3 -m uad36_mismo_xml_gate.cli validate appraisal.xml
PYTHONPATH=src python3 -m uad36_mismo_xml_gate.mcp_server
PYTHONPATH=src pytest -W error
```

## License

Dual-licensed under Apache-2.0 (`LICENSE`) and Commercial Enterprise Terms (`LICENSE-COMMERCIAL.md`).
