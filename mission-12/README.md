# Mission 12 — Observatory Tool Gateway: Stateless MCP, Frame Sanitizing & Tool Armor

**Squadron Winograd** · Conversational AI (WS 2026/27) · Week 12: Tool Connectivity Protocols (MCP 2026-07-28)

## Modules

| Part | Station | File | What it does |
| :-- | :-- | :-- | :-- |
| 1 | Systems Architect | `mcp_stateless_server.py` | Stateless MCP 2026-07-28 hub: every request carries `_meta`, so any replica answers. Methods: `tools/list`, `tools/call`, `resources/read`, `prompts/get` |
| 2 | Protocol Officer | `jsonrpc_frame_sanitizer.py` | Strips stdout banners before the first `{`; returns `-32700` (parse) or `-32600` (invalid request) |
| 3 | Data Specialist | `progressive_disclosure_router.py` | Two-stage tool discovery over a 50-tool observatory registry, with token-savings accounting |
| 4 | Security Sentinel | `mcp_armor_sentinel.py` | IAM check, then SHA-256 schema pinning (anti rug-pull), then a Model Armor style signature scan, with an audit log |

## Run

```bash
pip install -r requirements.txt
python -I mcp_stateless_server.py
python -I jsonrpc_frame_sanitizer.py
python -I progressive_disclosure_router.py
python -I mcp_armor_sentinel.py
python -m pytest tests -q
```

Each harness ends with a `[PASS]` line. The pytest suite has 18 tests.

## Design notes

- **Stateless core:** no `initialize` handshake and no session table. The protocol version rides in each request's `_meta`, so failover needs no shared state.
- **Pinning uses canonical JSON:** `sort_keys=True` and compact separators before SHA-256, so key order cannot cause a false alarm.
- **Check order matters:** IAM runs before the pin, and the pin runs before the armor scan. A denied caller never reaches the scanner.
