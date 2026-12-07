"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for uad36-mismo-xml-gate."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .engine import (
    check_comparable_adjustments,
    validate_condition_rating,
    validate_quality_rating,
    validate_uad36_xml,
    verify_canonical_receipt,
)
from .license_guard import check_license_status

MCP_PROTOCOL_VERSION = "2026-07-28"
SERVER_NAME = "uad36-mismo-xml-gate-mcp"
SERVER_VERSION = "0.1.0"
MAX_PAYLOAD_BYTES = 4 * 1024 * 1024  # 4 MiB payload guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "validate_uad36_xml",
        "description": (
            "Validate a Fannie Mae / Freddie Mac UAD 3.6 & UCD MISMO v3.6 appraisal XML document."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"xml": {"type": "string"}},
            "required": ["xml"],
        },
    },
    {
        "name": "check_uad_ratings",
        "description": "Validate UAD Condition (C1-C6) and Quality (Q1-Q6) ratings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "condition": {"type": "string"},
                "quality": {"type": "string"},
            },
        },
    },
    {
        "name": "check_comparable_adjustments",
        "description": (
            "Verify comparable sale adjustment arithmetic and 15% net / 25% gross GSE thresholds."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "sale_price": {"type": "number"},
                "adjusted_price": {"type": "number"},
                "net_adjustment": {"type": "number"},
                "gross_adjustment": {"type": "number"},
            },
            "required": ["sale_price", "adjusted_price", "net_adjustment", "gross_adjustment"],
        },
    },
    {
        "name": "verify_audit_receipt",
        "description": (
            "Recompute and verify the canonical SHA-256 audit receipt for an appraisal XML."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml": {"type": "string"},
                "expected_sha256": {"type": "string"},
            },
            "required": ["xml", "expected_sha256"],
        },
    },
    {
        "name": "check_license_status",
        "description": "Check offline commercial/community license status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "license_key": {"type": "string"},
                "employees": {"type": "integer"},
                "arr_usd": {"type": "integer"},
            },
        },
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_response(data: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(data, sort_keys=True)}],
        "isError": is_error,
    }


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "validate_uad36_xml":
        xml_text = arguments.get("xml")
        if not isinstance(xml_text, str) or not xml_text.strip():
            return _tool_text_response({"error": "Missing or empty 'xml' string"}, is_error=True)
        report = validate_uad36_xml(xml_text)
        return _tool_text_response(report.to_dict(), is_error=not report.valid)

    if name == "check_uad_ratings":
        out: dict[str, Any] = {}
        if isinstance(arguments.get("condition"), str):
            out["condition_valid"] = validate_condition_rating(arguments["condition"])
        if isinstance(arguments.get("quality"), str):
            out["quality_valid"] = validate_quality_rating(arguments["quality"])
        all_ok = bool(out) and all(bool(v) for v in out.values())
        out["valid"] = all_ok
        return _tool_text_response(out, is_error=not all_ok)

    if name == "check_comparable_adjustments":
        try:
            sp = float(arguments["sale_price"])
            ap = float(arguments["adjusted_price"])
            na = float(arguments["net_adjustment"])
            ga = float(arguments["gross_adjustment"])
        except (KeyError, TypeError, ValueError):
            return _tool_text_response({"error": "Invalid numeric arguments"}, is_error=True)
        res = check_comparable_adjustments(sp, ap, na, ga)
        return _tool_text_response(res, is_error=not res["arithmetic_ok"])

    if name == "verify_audit_receipt":
        xml_text = arguments.get("xml")
        expected = arguments.get("expected_sha256")
        if not isinstance(xml_text, str) or not isinstance(expected, str):
            return _tool_text_response(
                {"error": "'xml' and 'expected_sha256' strings required"}, is_error=True
            )
        matched = verify_canonical_receipt(xml_text, expected)
        return _tool_text_response({"matched": matched, "expected_sha256": expected})

    if name == "check_license_status":
        lic_key = arguments.get("license_key")
        employees = arguments.get("employees")
        arr_usd = arguments.get("arr_usd")
        status = check_license_status(
            license_key=lic_key if isinstance(lic_key, str) else None,
            employees=employees if isinstance(employees, int) else None,
            arr_usd=arr_usd if isinstance(arr_usd, int) else None,
        )
        return _tool_text_response(status.to_dict(), is_error=not status.licensed)

    raise KeyError(name)


def handle_raw_line(raw_line: str) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request line with a 4 MiB payload guard."""
    encoded_len = len(raw_line.encode("utf-8"))
    if encoded_len > MAX_PAYLOAD_BYTES:
        return _jsonrpc_error(
            None,
            -32600,
            f"Payload exceeds 4 MiB limit ({encoded_len} bytes > {MAX_PAYLOAD_BYTES})",
        )
    try:
        req = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        return _jsonrpc_error(None, -32700, f"Parse error: {exc}")

    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Missing method name")

    if req_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _jsonrpc_error(req_id, -32602, "params must be an object")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tool name or arguments")
        try:
            res = _dispatch_tool(tool_name, arguments)
            return _jsonrpc_result(req_id, res)
        except KeyError:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run blocking stdio JSON-RPC 2.0 loop."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        stripped = line.strip()
        if not stripped:
            continue
        response = handle_raw_line(stripped)
        if response is not None:
            out_stream.write(json.dumps(response, separators=(",", ":")) + "\n")
            out_stream.flush()
    return 0


def main() -> int:
    """MCP server entrypoint."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
