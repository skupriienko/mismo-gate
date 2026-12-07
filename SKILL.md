---
name: uad36-mismo-xml-gate
description: Deterministic Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 Mortgage Appraisal XML, C1-C6/Q1-Q6 Rating, Comparable Sales Adjustment & GSE Cardinality Gate.
---

# uad36-mismo-xml-gate

Validate Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 mortgage appraisal XML files, C1-C6/Q1-Q6 ratings, comparable sales net/gross adjustments, and GSE cardinality with zero runtime dependencies.

## CLI Usage

```bash
# Validate a UAD 3.6 / MISMO v3.6 appraisal XML
uad36-mismo-xml-gate validate appraisal.xml --format json

# Check C1-C6 condition and Q1-Q6 quality ratings
uad36-mismo-xml-gate check-ratings --condition C3 --quality Q3

# Evaluate comparable sale adjustment arithmetic and 15%/25% GSE thresholds
uad36-mismo-xml-gate check-comp --sale-price 450000 --adjusted-price 465000 --net-adj 15000 --gross-adj 35000

# Start MCP stdio JSON-RPC 2.0 server (protocol 2026-07-28)
uad36-mismo-xml-gate-mcp
```

## Deterministic Rules

1. `MISMO-XML-01`: Safe MISMO v3.6 / UAD 3.6 XML parsing with XXE/DOCTYPE rejection.
2. `UAD-CARD-02`: GSE cardinality (MISMO 3.6 version, valuation > 0, address, appraiser, >=3 comps).
3. `UAD-RAT-03`: UAD Condition (`C1`-`C6`) and Quality (`Q1`-`Q6`) rating validation.
4. `UAD-COMP-04`: Comparable sales arithmetic (`SalePrice + NetAdj == AdjustedPrice`) and 15% net / 25% gross thresholds.
5. `UAD-VAL-05`: Reconciled valuation bracketing against comparable adjusted sale prices.
6. `UAD-UCD-06`: US state code, ZIP+4 postal code, and GSE investor type validation.
7. `AUDIT-SHA-07`: Deterministic canonical SHA-256 audit receipt generation and verification.

## MCP Tools (`2026-07-28`)

- `validate_uad36_xml`: Validate UAD 3.6 / MISMO v3.6 appraisal XML and return findings + SHA-256 receipt.
- `check_uad_ratings`: Validate UAD Condition (`C1`-`C6`) and Quality (`Q1`-`Q6`) ratings.
- `check_comparable_adjustments`: Verify comparable adjustment math and 15% net / 25% gross GSE guidelines.
- `verify_audit_receipt`: Recompute and verify canonical SHA-256 receipt for an appraisal XML.
- `check_license_status`: Inspect offline commercial/community license status.
