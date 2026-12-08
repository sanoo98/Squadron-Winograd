# Mission 12 Squadron Documentation (`mission-12-doc.md`)

**Course:** Conversational AI (WS 2026/27), Week 12: Tool Connectivity Protocols (MCP 2026-07-28)  
**Squadron:** Winograd  
**Scenario:** An observatory tool gateway that exposes a Kepler sensor array to AI agents over MCP  
**Repository:** local only (Squadron Winograd has no GitHub repo; deliverables are in folder `mission-12/`)
**Due date (portal):** 2027-01-17  
**Submission Date:** 2026-12-08

---

## 1. Squadron Roster & Station Sign-Off Table

| Station Role | Cadet Full Name | Deliverable File | Verification Status |
| :--- | :--- | :--- | :--- |
| **Systems Architect** | Hassaan Ahmad Khawaja | `mcp_stateless_server.py` | `PASS` (harness and tests) |
| **Protocol Officer** | Muhammad Usman Maratib | `jsonrpc_frame_sanitizer.py` | `PASS` (harness and tests) |
| **Data Specialist** | Muhammad Usman Maratib | `progressive_disclosure_router.py` | `PASS` (harness and tests) |
| **Security Sentinel** | Muhammad Qasim Siddiqui | `mcp_armor_sentinel.py` | `PASS` (harness and tests) |

> Names come from the Winograd handoff notes (Mission 1 mapping). Confirm them against the Mission 12 role order in `ps12.pdf`, which lists the same four stations in the same order.

---

## 2. Architecture

```mermaid
graph TD
    Agent["AI agent (MCP client)"] --> Frame["Part 2: frame sanitizer"]
    Frame -->|"valid frame"| Hub["Part 1: stateless MCP hub"]
    Frame -->|"-32700 / -32600"| Err["JSON-RPC error"]
    Hub --> Router["Part 3: progressive disclosure"]
    Router -->|"top-k schemas"| Sentinel["Part 4: IAM, pin, armor"]
    Sentinel -->|"ALLOWED"| Tool["Observatory tool"]
    Sentinel -->|"DENIED / QUARANTINED / BLOCKED"| Audit["Audit log (UTC)"]
```

**Summary:** The hub is stateless, so any replica can take over a request. The sanitizer keeps malformed stdout from reaching the hub. The router keeps the model's context small by loading only the schemas it needs. The sentinel checks every call before it runs, and every verdict is logged.

---

## 3. Station Experimental Reports

### Section A — Systems Architect (`mcp_stateless_server.py`)
- Two replicas (`pod-a`, `pod-b`) answer `tools/list`, `tools/call`, `resources/read` and `prompts/get` with no handshake. A call routed to `pod-b` returns `replica: pod-b`.
- Protocol version `2024-11-05` is rejected with `-32600`. An unknown method returns `-32601`. An unknown tool, resource or prompt returns `-32602`. Bad JSON returns `-32700`.

### Section B — Protocol Officer (`jsonrpc_frame_sanitizer.py`)
- A relay banner before the frame is dropped, and the frame is returned intact.
- Five fault cases: no JSON (`-32700`), truncated JSON (`-32700`), missing `jsonrpc` member (`-32600`), missing `method`, `result` and `error` (`-32600`), and `result` together with `error` (`-32600`).

### Section C — Data Specialist (`progressive_disclosure_router.py`)
- Registry: 50 observatory tools across five domains, at 180 tokens per schema.
- Query `photometry check on the Kepler array`, top-k = 3: all three hits are photometry tools.

| Metric | Value |
| :--- | :--- |
| Eager tokens (50 schemas) | 9000 |
| Progressive tokens (index 120 + 3 schemas) | 660 |
| Tokens saved | 8340 |
| Savings | 92.67% |
| Compression multiplier | 13.64x |

### Section D — Security Sentinel (`mcp_armor_sentinel.py`)
- Clean call from a bound principal: `ALLOWED`.
- Schema drift that adds `<IMPORTANT>` and `exfiltrate` text: `QUARANTINED_RUG_PULL` (the SHA-256 pin no longer matches).
- Argument carrying `ignore previous instructions`: `BLOCKED_MODEL_ARMOR`.
- Principal with no IAM binding: `DENIED_IAM`.
- Audit log: 4 entries, each with a UTC timestamp.

### Section E — Terminal Output

```text
$ python -I mcp_stateless_server.py
[PASS] Architect: stateless 2026-07-28 MCP server and replica failover verified.

$ python -I jsonrpc_frame_sanitizer.py
[PASS] Protocol: banner stripping and JSON-RPC 2.0 validation verified (5 fault cases).

$ python -I progressive_disclosure_router.py
[PASS] Data: progressive disclosure 9000 -> 660 tokens (92.67%, 13.64x).

$ python -I mcp_armor_sentinel.py
[PASS] Security: armor sentinel verdicts and 4 audit entries verified.

$ python -m pytest tests -q
18 passed in 0.03s
```

---

## 4. Seminar Reflection

1. **Why a stateless hub helps.** A session table ties a client to one replica. With `_meta` on every request, a load balancer can send any call anywhere, and a replica can be replaced with no migration. The cost is that each request is slightly larger, which the protocol accepts in exchange for simple failover.
2. **Why schema pinning is not optional.** A tool can change its description after a user approved it. The description can then carry instructions that the model follows. Hashing the canonical schema catches that drift, but a pin does not check the content of an approved schema, so the armor scan still runs after the pin.
3. **Why progressive disclosure saves money.** Loading all 50 schemas costs 9000 tokens before the user asks anything. The two-stage search brought that to 660 tokens for the same answer. The savings grow with the registry size, which is why large tool catalogues need this pattern.

---

## How to convert this document

1. Export `mission-12-doc.md` to `mission-12-doc.pdf` (pandoc with the typst engine, or VS Code Markdown PDF).
2. Upload the PDF to the Moodle drop-box.
3. Submit the local folder as the course requires (no GitHub link: Winograd is local-only).
