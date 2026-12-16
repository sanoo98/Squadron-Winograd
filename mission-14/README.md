# Mission 14 — Capstone Readiness, Conversational SRE & Ethical Safety Audit (`SEC-14-M87`)

**Squadron Winograd** · Conversational AI (WS 2026/27) · Week 14: Open Agent Spec, Prime Directive HITL, Conversational SRE & Ethical Audit

## Modules & Deliverables

| Part | Station | Officer | Deliverable File(s) | Responsibility |
| :-- | :-- | :-- | :-- | :-- |
| 1 | Systems Architect | Hassaan Ahmad Khawaja | `open_agent_spec.yaml`, `adapter_test.py` | Declarative Open Agent Spec (`arXiv:2510.04173`) IR manifest (3 agents, 5 tools, 5 data-flow edges) and cross-framework compiler supporting LangGraph, Google ADK 2.0, and CrewAI |
| 2 | Communications & Protocol Officer | Muhammad Usman Maratib | `hitl_prime_directive.py` | 3-tier Policy-as-Code HITL gate (`LOW_READONLY`, `MEDIUM_MUTATION`, `HIGH_IRREVERSIBLE`), Anti-Approval-Fatigue impact delta display, canonical HMAC-SHA256 Commander verification, and SHA-256 hash-chained audit ledger |
| 3 | Data & Payload Specialist (SRE) | Muhammad Usman Maratib | `sre_reliability_dossier.md`, `circuit_breaker.py` | Four Conversational SLIs, 30-day Error Budgets (`<100%`), blameless postmortem (`INC-14-WIN-01`), and automatic `L0 -> L1 -> L2` Graceful Degradation circuit breaker |
| 4 | Security & Ethics Sentinel | Muhammad Qasim Siddiqui | `ethical_audit_card.md` | Agent System Card mapping EU AI Act Art. 14 and NIST AI RMF / AI 600-1 controls, 5 adversarial red-team tests, compute transparency, and Capstone Commissioning Sign-Off |

## Verification

Run from inside `mission-14/`:

```bash
pip install -r requirements.txt
python adapter_test.py
python hitl_prime_directive.py
python circuit_breaker.py
python -m pytest tests -q
```

## Architecture Notes

- **Portability first:** `adapter_test.py` validates agent/tool/LLM cross-references and compiles the same `open_agent_spec.yaml` IR to LangGraph, Google ADK 2.0, and CrewAI skeletons.
- **Tamper-evident audit chain:** Every HITL verdict (including default-deny blocks) links `H_n = SHA-256(canonical_json(payload) + H_{n-1})`, so retroactive log edits immediately break `verify_audit_chain()`.
- **No 100% SLO myth:** `ConversationalSreCircuitBreaker` rejects `slo_target >= 1.0` and automatically sheds LLM inference completely at `0%` budget (`L2_DETERMINISTIC_FALLBACK`).
