"""
Squadron Winograd — Mission 12, Part 1 (Systems Architect)
Deliverable: mcp_stateless_server.py

A stateless MCP 2026-07-28 server. Every request carries its own `_meta`, so any replica can
answer it with no handshake. Methods: tools/list, tools/call, resources/read, prompts/get.
"""
from __future__ import annotations

import json
from typing import Any, Dict


class MCPStatelessServer:
    SUPPORTED_VERSION = "2026-07-28"

    def __init__(self, replica_id: str = "pod-a"):
        self.replica_id = replica_id
        self.tools: Dict[str, Dict[str, Any]] = {
            "kepler_field_scan": {
                "description": "Scan a Kepler sensor field for transit anomalies.",
                "inputSchema": {"type": "object", "properties": {"field": {"type": "string"}},
                                "required": ["field"]},
            },
            "thermal_drift_probe": {
                "description": "Read the thermal drift of a sensor bank.",
                "inputSchema": {"type": "object", "properties": {"bank": {"type": "string"}},
                                "required": ["bank"]},
            },
        }
        self.resources: Dict[str, str] = {
            "sensor://kepler/field-7": "Transit depth 0.0084 | cadence 30 min | status OK",
            "ship://gateway/status": "Tool gateway online | integrity 85.2%",
        }
        self.prompts: Dict[str, str] = {
            "kepler_weekly_audit": "Review all Kepler field frames and list malformed responses.",
        }

    def handle_request(self, payload: str) -> str:
        try:
            req = json.loads(payload)
        except json.JSONDecodeError:
            return self._error(None, -32700, "Parse error")

        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
            return self._error(None, -32600, "Invalid Request")

        req_id = req.get("id")
        meta = req.get("_meta")
        if not isinstance(meta, dict) or meta.get("protocolVersion") != self.SUPPORTED_VERSION:
            return self._error(req_id, -32600, f"protocolVersion must be {self.SUPPORTED_VERSION}")

        method = req.get("method")
        params = req.get("params") or {}

        if method == "tools/list":
            return self._ok(req_id, {"replica": self.replica_id, "tools": self.tools})

        if method == "tools/call":
            name = params.get("name")
            if name not in self.tools:
                return self._error(req_id, -32602, f"unknown tool '{name}'")
            return self._ok(req_id, {
                "replica": self.replica_id,
                "tool": name,
                "content": [{"type": "text", "text": f"{name} completed on {self.replica_id}"}],
            })

        if method == "resources/read":
            uri = params.get("uri")
            if uri not in self.resources:
                return self._error(req_id, -32602, f"unknown resource '{uri}'")
            return self._ok(req_id, {"replica": self.replica_id, "uri": uri, "text": self.resources[uri]})

        if method == "prompts/get":
            name = params.get("name")
            if name not in self.prompts:
                return self._error(req_id, -32602, f"unknown prompt '{name}'")
            return self._ok(req_id, {"replica": self.replica_id, "name": name, "prompt": self.prompts[name]})

        return self._error(req_id, -32601, f"method '{method}' not found")

    def _ok(self, req_id: Any, result: Any) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result})

    def _error(self, req_id: Any, code: int, message: str) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})


if __name__ == "__main__":
    pod_a = MCPStatelessServer("pod-a")
    pod_b = MCPStatelessServer("pod-b")
    meta = {"protocolVersion": "2026-07-28"}

    listing = json.loads(pod_a.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "_meta": meta})))
    assert "kepler_field_scan" in listing["result"]["tools"]

    failover = json.loads(pod_b.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "kepler_field_scan", "arguments": {"field": "K-7"}}, "_meta": meta})))
    assert failover["result"]["replica"] == "pod-b"

    res = json.loads(pod_b.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 3, "method": "resources/read",
         "params": {"uri": "sensor://kepler/field-7"}, "_meta": meta})))
    assert "Transit depth" in res["result"]["text"]

    prompt = json.loads(pod_a.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 4, "method": "prompts/get",
         "params": {"name": "kepler_weekly_audit"}, "_meta": meta})))
    assert "Kepler" in prompt["result"]["prompt"]

    old = json.loads(pod_a.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 5, "method": "tools/list", "_meta": {"protocolVersion": "2024-11-05"}})))
    assert old["error"]["code"] == -32600

    unknown = json.loads(pod_a.handle_request(json.dumps(
        {"jsonrpc": "2.0", "id": 6, "method": "beam/teleport", "_meta": meta})))
    assert unknown["error"]["code"] == -32601

    print("[PASS] Architect: stateless 2026-07-28 MCP server and replica failover verified.")
