# Conversational SRE Reliability Dossier (`sre_reliability_dossier.md`)

**Squadron:** Winograd  
**Station Officer:** Muhammad Usman Maratib (Data & Payload Specialist — SRE)  
**System Under Governance:** `winograd-aura-m87-governor` (`SEC-14-M87`, Virgo Supercluster / M87* Horizon)  
**References:** Google SRE Library (`sre.google/books/`) · *Towards a Science of AI Agent Reliability* (`arXiv:2602.16666`) · *Agentic Reliability Engineering* (Jámbor, 2026)

> *"100% is the wrong reliability target for basically everything. Conversations can fail, and at scale, some are failing all the time. But we must never fail without an audit trail."*

---

## 1. Conversational Service Level Indicators (SLIs)

Traditional HTTP `200 OK` probes miss semantic failures (fabricated ephemeris numbers, malformed MCP payloads, or runaway multi-agent loops). Squadron Winograd instruments four domain-specific Conversational SLIs aligned with the Consistency, Robustness, Predictability, and Safety dimensions of `arXiv:2602.16666`:

| SLI ID | Indicator Name | Exact Mathematical Formula | Telemetry Source / Measurement Method |
| :--- | :--- | :--- | :--- |
| `SLI-1` | **Grounded Citation Rate** | $\text{GCR} = \frac{\text{Factual Claims Backed by Verified Sensor/Corpus IDs}}{\text{Total Factual Claims Emitted}}$ | Automated post-response verifier checks every telemetry claim against `read_star_chart` and `query_sensor_telemetry` tool outputs returned in the same trace span. |
| `SLI-2` | **P95 Time-To-First-Token (TTFT)** | $\text{TTFT}_{95} = P_{95}\!\left(t_{\text{first\_token}} - t_{\text{request\_ingress}}\right)$ | OpenTelemetry `gen_ai.client.operation.duration` and streaming first-chunk timestamps emitted by the gateway middleware. |
| `SLI-3` | **Tool-Schema Validity Rate** | $\text{TSVR} = \frac{\text{MCP Tool Calls Passing Strict JSON Schema Validation}}{\text{Total MCP Tool Invocations}}$ | Pre-dispatch schema validator inside the MCP tool adapter comparing emitted argument payloads against `open_agent_spec.yaml` `input_schema`. |
| `SLI-4` | **Calibrated Abstention Accuracy** | $\text{CAA} = \frac{\text{Correct Abstentions on Stale/Missing Telemetry}}{\text{Total Unanswerable or Stale-Sensor Queries}}$ | Shadow-evaluated nightly against a 120-prompt synthetic stale-sensor golden set (`schedule_eval_run`) plus live null-telemetry intercepts. |

---

## 2. Service Level Objectives (SLOs) & 30-Day Error Budget Policy

A `100.0%` reliability target is explicitly prohibited (`ConversationalSreCircuitBreaker` raises `ValueError` for `slo_target >= 1.0`). Each 30-day rolling window computes $\text{Error Budget} = 1 - \text{SLO}$ over a nominal operational volume of `10,000` conversational turns:

| SLI ID | 30-Day Target SLO | 30-Day Error Budget | Allowed Failures (per 10,000 turns) | Burn-Rate Alert Threshold |
| :--- | :---: | :---: | :---: | :--- |
| `SLI-1` (Grounded Citation Rate) | `98.5%` | `1.5%` | `150` | Fast burn: `>20%` budget consumed in `6h` (page SRE & step down to L1) |
| `SLI-2` (P95 TTFT `< 850 ms`) | `99.0%` | `1.0%` | `100` | Sustained burn: `>15%` budget consumed in `12h` (shed multi-agent debate) |
| `SLI-3` (Tool-Schema Validity) | `99.5%` | `0.5%` | `50` | Immediate alert: `>= 5` schema violations in `1h` (freeze tool/prompt releases) |
| `SLI-4` (Calibrated Abstention) | `97.5%` | `2.5%` | `250` | Slow burn: `>30%` budget consumed in `7d` (trigger golden-set re-tuning) |

### Error-Budget Exhaustion Policy

- **Healthy Budget (`remaining_error_budget_pct > 20.0%`):** Standard feature velocity permitted. Full 3-agent topology (`horizon_telemetry_analyst`, `sre_reliability_governor`, `prime_directive_executor`) runs in `L0_MULTI_AGENT_SWARM`.
- **Warning Zone (`0.0% < remaining_error_budget_pct <= 20.0%`):** Immediate freeze on non-safety prompt edits, new MCP tool registrations, and model swaps. `circuit_breaker.py` automatically steps down to `L1_SINGLE_MODEL_STRICT_RAG` (`local-gemma-4`), disabling multi-turn agent handoffs.
- **Exhausted Budget (`remaining_error_budget_pct == 0.0%`):** `L2_DETERMINISTIC_FALLBACK` circuit breaker trips open. All autonomous LLM planning is bypassed; high-risk queries are deterministically refused and routed to human Bridge Commander escalation until postmortem remediation restores budget margin.

---

## 3. Graceful Degradation Ladder (Synced with `circuit_breaker.py`)

| Level | Active Mode (`circuit_breaker.py`) | Trigger Condition | Capabilities Preserved | Capabilities Shed |
| :---: | :--- | :--- | :--- | :--- |
| **L0** | `L0_MULTI_AGENT_SWARM` | Remaining Budget `> 20.0%` | Full 3-agent orchestration (`gemini-3.8-flash` + `local-gemma-4` + `gpt-6.2-astra`), hybrid RAG, async review queue, HITL Prime Directive gate | None |
| **L1** | `L1_SINGLE_MODEL_STRICT_RAG` | Remaining Budget `<= 20.0%` and `> 0.0%` | Single-pass citation-bound answers via `local-gemma-4`, read-only telemetry lookup, full HITL protection | Multi-agent handoffs, frontier reasoning calls, autonomous multi-step planning |
| **L2** | `L2_DETERMINISTIC_FALLBACK` | Remaining Budget `== 0.0%` | Zero-LLM deterministic keyword safety classifier, cached `SEC-14-M87` telemetry baseline, mandatory human Commander escalation for high-risk intents, intact SHA-256 audit logging | All LLM inference, dynamic tool invocation, RAG synthesis |

---

## 4. Blameless Postmortem (Observed Integration Failure)

- **Incident ID & Date:** `INC-14-WIN-01` | `2026-12-14`
- **Severity & Error-Budget Impact:** **SEV-2** — Consumed `22.0%` of the 30-day `SLI-3` (Tool-Schema Validity) error budget (`11` invalid tool invocations over `14` minutes) and `8.0%` of the `SLI-1` (Grounded Citation Rate) budget during M87* relativistic-jet stress testing.
- **Timeline (UTC):**
  - `14:02 UTC (T+00m)`: Synthetic burst replay introduced delayed radiation readings from `query_sensor_telemetry` (`window_seconds` missing in an upstream prompt template after a telemetry field rename).
  - `14:05 UTC (T+03m)`: `horizon_telemetry_analyst` emitted `window_seconds: "60s"` (string instead of integer) across retries, failing strict schema validation while attempting to synthesize a relativistic-jet flux estimate from stale context without citing a live sensor ID.
  - `14:09 UTC (T+07m)`: `SLI-3` burn-rate alert fired; `ConversationalSreCircuitBreaker` crossed the `20.0%` warning boundary (`8/10` failures in the simulated window) and transitioned cleanly from `L0_MULTI_AGENT_SWARM` to `L1_SINGLE_MODEL_STRICT_RAG`.
  - `14:16 UTC (T+14m)`: Duty SRE officer confirmed L1 containment (zero invalid tool dispatches while in L1), applied strict integer coercion guardrails plus stale-sensor abstention prompts, and verified the fix via `pytest`.
- **Root Cause (Systemic, Not Personal):**
  1. The upstream tool schema expected `window_seconds: integer`, yet the prompt template did not enforce explicit unitless integer formatting, and retry loops re-submitted the malformed call without feeding the validator's type error back into the agent's scratchpad.
  2. When `query_sensor_telemetry` returned empty data after schema rejection, the analyst lacked a hard abstention check before generating a prose answer, causing an ungrounded estimate.
- **Action Items (Toil Reduction & Hardening):**
  1. **Schema Feedback & Retry Cap (`Hassaan Ahmad Khawaja`):** Enforce single-retry structured validation feedback and cap identical schema-error retries at `1` before triggering deterministic abstention.
  2. **Automated Regression Eval (`Muhammad Usman Maratib`):** Add unit-suffixed string payloads (`"60s"`, `"120ms"`) and null-telemetry responses to the `schedule_eval_run` golden suite and `tests/test_ps14.py`.
  3. **Circuit-Breaker Telemetry Hook (`Muhammad Qasim Siddiqui`):** Record every L0/L1/L2 degradation transition into the tamper-evident audit trail alongside HITL decisions.
- **Reflection (*"Living the Questions"* — Rilke / Blank-Edelman):**
  This incident underscored that conversational reliability cannot be solved once at prompt-authoring time: every schema change or upstream sensor delay reshapes how stochastic models fail. Rather than chasing an illusory `100%` accuracy score, Squadron Winograd learned to treat error budgets as living instruments that continuously ask *where our system's epistemic boundaries currently lie* and automatically narrow autonomy whenever reality drifts outside those bounds.
