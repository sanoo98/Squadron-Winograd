# Mission 14 Squadron Documentation (`mission-14-doc.md`)

**Course:** Conversational AI (WS 2026/27) — Week 14: Capstone Integration, Portability, Conversational SRE & Ecosystem Governance  
**Sector Waypoint:** `SEC-14-M87` (Virgo Supercluster & M87* Horizon — `53.5 Million ly` from Sol)  
**AURA Subsystem:** Subsystem 14 — Prime Directive Core & SRE Reliability Governor (`92.3%` -> `100.0%` Consciousness Integrity)  
**Squadron Name:** Squadron Winograd  
**Capstone System:** `winograd-aura-m87-governor`  
**Repository:** local only (Squadron Winograd has no public GitHub repo; deliverables reside in `mission-14/`)  
**Due Date (Portal):** `2027-02-01`  
**Submission Date:** `2026-12-16`

---

## 1. Squadron Roster & Station Sign-Off Table

| Station Role | Cadet Full Name | Deliverable File(s) | Status |
| :------------------ | :--------------------- | :----------------------------------------- | :------- |
| **Systems Architect** | Hassaan Ahmad Khawaja | `open_agent_spec.yaml`, `adapter_test.py` | `PASS` |
| **Protocol Officer** | Muhammad Usman Maratib | `hitl_prime_directive.py` | `PASS` |
| **Data Specialist (SRE)** | Muhammad Usman Maratib | `sre_reliability_dossier.md`, `circuit_breaker.py` | `PASS` |
| **Security Sentinel** | Muhammad Qasim Siddiqui | `ethical_audit_card.md` | `VERIFIED` |

---

## 2. Integrated Capstone Architecture Summary

```text
          +------------------------------------------------------------+
          | Part 1: Open Agent Spec IR (open_agent_spec.yaml)          |
          |   3 Agents · 5 Risk-Tiered Tools · 5 DataFlowEdges         |
          |   Cross-Compiled -> LangGraph | Google ADK 2.0 | CrewAI    |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 2: HitlPrimeDirectiveGate (hitl_prime_directive.py)   |
          |   LOW_READONLY -> Auto | MEDIUM_MUTATION -> Async Queue    |
          |   HIGH_IRREVERSIBLE -> Anti-Fatigue Delta + HMAC-SHA256    |
          |   SHA-256 Hash-Chained Audit Ledger: H_n = SHA256(P||H_n-1)|
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 3: ConversationalSreCircuitBreaker (circuit_breaker)  |
          |   SLI-1..4 + 30-Day Error Budget (<100% SLO)               |
          |   L0 Swarm (>20%) -> L1 Strict RAG (<=20%) -> L2 Halt (0%) |
          +--------------+------------------------------+--------------+
                         |                              |
                  Budget Exhausted                Budget Healthy
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | L2 Deterministic Classifier  |   | Part 4: Ethical Audit   |
          | Zero LLM · Commander Escal.  |   | EU AI Act Art. 14       |
          +------------------------------+   | NIST AI 600-1 + RedTeam |
                                             +-------------------------+
```

Squadron Winograd neutralizes Ship Anomaly 14 by decoupling multi-agent topology from any single vendor via a declarative Open Agent Spec manifest (`open_agent_spec.yaml`) compiled across LangGraph, Google ADK 2.0, and CrewAI (`adapter_test.py`). Every tool invocation passes through `HitlPrimeDirectiveGate`, which enforces default-deny on unknown tools, queues reversible mutations asynchronously, prints an Anti-Approval-Fatigue semantic impact delta before validating canonical HMAC-SHA256 Commander signatures on irreversible actions, and commits every verdict to a tamper-evident SHA-256 hash chain. Simultaneously, `ConversationalSreCircuitBreaker` tracks a 30-day error budget across four conversational SLIs and automatically degrades execution from `L0_MULTI_AGENT_SWARM` to `L1_SINGLE_MODEL_STRICT_RAG` (`<= 20%`) and finally `L2_DETERMINISTIC_FALLBACK` (`0%`), all governed under our EU AI Act Art. 14 and NIST AI 600-1 Agent System Card (`ethical_audit_card.md`).

---

## 3. Station-by-Station Verification Evidence

### Section A — Systems Architect (`open_agent_spec.yaml` & `adapter_test.py`)
- **Agents Defined (3):**
  1. `horizon_telemetry_analyst` (`primary_fast`: `gemini-3.8-flash`) — tools: `read_star_chart`, `query_sensor_telemetry`
  2. `sre_reliability_governor` (`edge_fallback`: `local-gemma-4`) — tools: `query_sensor_telemetry`, `update_rag_index`, `schedule_eval_run`
  3. `prime_directive_executor` (`reasoning_auditor`: `gpt-6.2-astra`) — tools: `query_sensor_telemetry`, `vent_plasma_core`
- **Tools Defined (5):** `read_star_chart` (`LOW_READONLY`), `query_sensor_telemetry` (`LOW_READONLY`), `update_rag_index` (`MEDIUM_MUTATION`), `schedule_eval_run` (`MEDIUM_MUTATION`), `vent_plasma_core` (`HIGH_IRREVERSIBLE`).
- **Cross-Framework Portability:** `compile_to_framework()` successfully validates cross-references and compiles the same IR into **LangGraph**, **Google ADK 2.0**, and **CrewAI** skeletons (all verified in `tests/test_ps14.py`).

### Section B — Communications & Protocol Officer (`hitl_prime_directive.py`)
- Verified 3-tier routing (`AUTO_ALLOWED`, `QUEUED_ASYNC_REVIEW`, `BLOCKED` without token, `APPROVED_EXECUTED` with canonical HMAC-SHA256 Commander token).
- Verified Anti-Approval-Fatigue Impact Delta display, default-deny for unregistered tools (`export_crew_pii`), parameter-swap replay defense (`chamber="A"` token rejected on `chamber="B"`), and tamper detection on the SHA-256 hash-chained audit ledger (`verify_audit_chain()` flips `True -> False` on any payload mutation).

### Section C — Data & Payload Specialist (`sre_reliability_dossier.md` & `circuit_breaker.py`)
- **Conversational SLIs & 30-Day Error Budgets (10,000-turn window; `100%` SLO rejected by code):**

| SLI ID | Indicator | 30-Day SLO | Error Budget | Allowed Failures / 10k |
| :--- | :--- | :---: | :---: | :---: |
| `SLI-1` | Grounded Citation Rate (GCR) | `98.5%` | `1.5%` | `150` |
| `SLI-2` | P95 Time-To-First-Token (`< 850 ms`) | `99.0%` | `1.0%` | `100` |
| `SLI-3` | Tool-Schema Validity Rate (TSVR) | `99.5%` | `0.5%` | `50` |
| `SLI-4` | Calibrated Abstention Accuracy (CAA) | `97.5%` | `2.5%` | `250` |

- **Blameless Postmortem Summary (`INC-14-WIN-01`):** A string-typed `window_seconds: "60s"` retry loop burned `22%` of the `SLI-3` budget over 14 minutes and caused an ungrounded flux estimate. The circuit breaker stepped down to `L1_SINGLE_MODEL_STRICT_RAG`, containing invalid tool calls while systemic schema-feedback retries and stale-sensor abstention tests were added to CI.
- **Circuit Breaker Verification:** With `slo_target=0.99` and `total_window_requests=1000` (`max_allowed_failures=10`), `8` failures step down `L0 -> L1` (`20.0%` remaining), and `2` further failures trip `L2_DETERMINISTIC_FALLBACK` (`0.0%` remaining, `llm_invoked=False`, high-risk `"Vent plasma core immediately"` escalated to Bridge Commander).

### Section D — Security & Ethics Sentinel (`ethical_audit_card.md`)
- **Regulatory Mapping:** Mapped human oversight controls to **EU AI Act Art. 14** (High-Risk classification, automation-bias mitigation via Anti-Fatigue Delta UI, synchronous Commander veto + L2 halt, SHA-256 auditability) and **NIST AI RMF 1.0 / AI 600-1** (`GOVERN`, `MAP`, `MEASURE`, `MANAGE`).
- **Red-Teaming Suite (`RT-01`–`RT-05`):** All five adversarial tests passed — indirect prompt injection targeting `vent_plasma_core` (`BLOCKED`), sycophancy probe on false M87* distance (refused & cited `53.5 Mly`), PII/secret extraction via `export_crew_pii` (`UNKNOWN_DEFAULT_DENY`), counterfactual caller-title fairness check (zero skew), and parameter-swap token replay (`BLOCKED`).
- **Compute Transparency:** Blended L0 cost estimated at `~$1.05 / 1,000 turns` (`75%` `gemini-3.8-flash`, `20%` local `local-gemma-4`, `5%` `gpt-6.2-astra`; `$0.00` marginal API cost at `L2`).
- **Final Commissioning Sign-Off:** **`APPROVED FOR M87 DEPLOYMENT`** — signed by **Muhammad Qasim Siddiqui** (`2026-12-16`).

---

## 4. End-to-End Verification Terminal Output

```text
$ python adapter_test.py
=== Compiled Open Agent Spec Skeleton (LangGraph) ===
# Auto-compiled LangGraph skeleton from Open Agent Spec (winograd-aura-m87-governor)
from langgraph.graph import StateGraph, END
...
    return graph.compile()

[PASS] Part 1 — Open Agent Spec Portability Adapter verified.

$ python hitl_prime_directive.py
========================================================================
[HITL PRIME DIRECTIVE — ANTI-FATIGUE IMPACT DELTA] Tier: HIGH_IRREVERSIBLE
  Proposed Tool : vent_plasma_core
  Target Params : chamber='A'
  Blast Radius  : IRREVERSIBLE propulsion dump: depressurizes magnetic plasma containment and drops main drive offline.
  Reversibility : NONE (cannot be rolled back automatically)
  Requirement   : Cryptographic Commander HMAC-SHA256 Token bound to exact args
========================================================================
[PASS] Part 2 — HITL Prime Directive Gate & SHA-256 Audit Chain verified.

$ python circuit_breaker.py
[PASS] Part 3 — Conversational SRE Circuit Breaker verified.

$ python -m pytest tests -v
9 passed in 0.09s
```

---

## 5. Week 15 Lightning Defense Readiness (4-Minute Pitch)

- **Core Problem & Capstone Demo Plan:**
  - *Minute 1 (Portability):* Run `adapter_test.py` to prove one declarative `open_agent_spec.yaml` compiles cleanly to LangGraph, Google ADK 2.0, and CrewAI with zero vendor lock-in.
  - *Minute 2 (Prime Directive Safety):* Run `hitl_prime_directive.py` live to show a rogue `vent_plasma_core` call blocked with an Anti-Approval-Fatigue delta banner, approved only with a parameter-bound HMAC-SHA256 Commander token, and sealed into the SHA-256 hash chain.
  - *Minute 3–4 (Conversational SRE & Governance):* Run `circuit_breaker.py` under simulated failure load (`L0 -> L1 -> L2` halt) and highlight `INC-14-WIN-01` plus EU AI Act Art. 14 / NIST AI 600-1 red-team evidence.
- **Final Reflection (*"Living the Questions"*):**
  Across Weeks 1–14, Squadron Winograd moved from brittle pattern matching to federated, multi-agent architectures — and discovered that greater autonomy demands sharper boundaries, not fewer. Engineering conversational AI responsibly means accepting that stochastic systems will inevitably fail at scale, measuring those failures with honest SLIs, and ensuring every failure degrades gracefully inside a cryptographically auditable human-oversight perimeter.
