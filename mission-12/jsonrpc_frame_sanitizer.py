"""
Squadron Winograd — Mission 12, Part 2 (Protocol Officer)
Deliverable: jsonrpc_frame_sanitizer.py

Turns a raw stdio buffer into a validated JSON-RPC 2.0 frame. Banner text before the first '{'
is dropped. Errors use the standard codes: -32700 (parse) and -32600 (invalid request).
"""
from __future__ import annotations

import json
from typing import Any, Dict


def _error_frame(req_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


class JSONRPCFrameSanitizer:
    def sanitize_and_parse(self, raw_stdout: str) -> Dict[str, Any]:
        start = raw_stdout.find("{")
        if start < 0:
            return _error_frame(None, -32700, "no JSON object in stdout")

        try:
            frame = json.loads(raw_stdout[start:])
        except json.JSONDecodeError:
            return _error_frame(None, -32700, "malformed JSON")

        if not isinstance(frame, dict) or frame.get("jsonrpc") != "2.0":
            return _error_frame(None, -32600, "jsonrpc member must equal '2.0'")

        if not any(k in frame for k in ("method", "result", "error")):
            return _error_frame(frame.get("id"), -32600, "frame needs method, result or error")

        if "result" in frame and "error" in frame:
            return _error_frame(frame.get("id"), -32600, "result and error cannot both be present")

        return frame


if __name__ == "__main__":
    sanitizer = JSONRPCFrameSanitizer()

    banner = 'INFO: relay boot\nDEBUG: sensors ready\n{"jsonrpc": "2.0", "id": 10, "result": {"status": "ok"}}'
    assert sanitizer.sanitize_and_parse(banner)["result"]["status"] == "ok"

    assert sanitizer.sanitize_and_parse('{"jsonrpc": "2.0", "id": 11, "result": ')["error"]["code"] == -32700
    assert sanitizer.sanitize_and_parse("WARN: calibration offline")["error"]["code"] == -32700
    assert sanitizer.sanitize_and_parse('{"id": 12, "method": "tools/list"}')["error"]["code"] == -32600
    assert sanitizer.sanitize_and_parse(
        '{"jsonrpc": "2.0", "id": 13, "result": 1, "error": {"code": -1, "message": "x"}}'
    )["error"]["code"] == -32600

    print("[PASS] Protocol: banner stripping and JSON-RPC 2.0 validation verified (5 fault cases).")
