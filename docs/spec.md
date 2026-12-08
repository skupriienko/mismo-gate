# `mismo-gate` Technical Specification

Version: `0.1.1`  
Standard Scope: Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6

## 1. Deterministic Rule Families

| Rule ID | Scope | Enforcement |
| :--- | :--- | :--- |
| `MISMO-XML-01` | XML parsing & XXE guard | Rejects `<!DOCTYPE` / `<!ENTITY` before `ElementTree` parsing; enforces well-formed UTF-8 XML. |
| `UAD-CARD-02` | GSE cardinality | Requires MISMO `3.6`, positive `PropertyValuationAmount`, subject address, appraiser license ID, and `>= 3` closed comparable sales. |
| `UAD-RAT-03` | UAD condition & quality | Validates `C1`–`C6` condition and `Q1`–`Q6` quality ratings on subject and comparables. |
| `UAD-COMP-04` | Comparable adjustments | Verifies `SalePriceAmount + NetAdjustmentAmount == AdjustedSalePriceAmount` (within `$0.01` tolerance) and flags `> 15%` net or `> 25%` gross adjustments. |
| `UAD-VAL-05` | Valuation bracketing | Verifies reconciled `PropertyValuationAmount` is bracketed by comparable `AdjustedSalePriceAmount` min/max. |
| `UAD-UCD-06` | UCD geography & investor | Validates US state code, 5-digit or `ZIP+4` postal code, and GSE investor type (`FNMA` / `FHLMC`). |
| `AUDIT-SHA-07` | Canonical audit receipt | Computes deterministic SHA-256 over normalized appraisal fields for tamper-evident verification. |

## 2. CLI Surface

- `mismo-gate validate <xml_file> [--format json|text]` (exit `0` valid, `1` invalid, `2` missing file)
- `mismo-gate verify-receipt <xml_file> <sha256>`
- `mismo-gate check-ratings [--condition C1..C6] [--quality Q1..Q6]`
- `mismo-gate check-comp --sale-price <FLOAT> --adjusted-price <FLOAT> --net-adj <FLOAT> --gross-adj <FLOAT>`
- `mismo-gate license [--license-key <KEY>] [--employees <INT>] [--arr-usd <INT>]`

## 3. MCP Stdio Server (`mismo-gate-mcp`)

- Protocol: MCP `2026-07-28` JSON-RPC 2.0 over stdio with a `4 MiB` frame guard.
- Methods: `initialize`, `ping`, `tools/list`, `tools/call`.
- Tools: `validate_uad36_xml`, `check_uad_ratings`, `check_comparable_adjustments`, `verify_audit_receipt`, `check_license_status`.

## 4. Licensing

- Community tier: free for organizations with `< 200` employees and `< $10M` ARR.
- Enterprise tier: offline HMAC-SHA256 license key (`MISMO_GATE_LICENSE_KEY` / `MISMO_GATE_HMAC_SECRET`).
