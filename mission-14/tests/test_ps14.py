"""Unit and integration tests for Squadron Winograd — Mission 14 (SEC-14-M87)."""

from pathlib import Path
import copy
import sys

import pytest

MISSION_DIR = Path(__file__).resolve().parent.parent
if str(MISSION_DIR) not in sys.path:
    sys.path.insert(0, str(MISSION_DIR))

from adapter_test import SUPPORTED_TARGETS, compile_to_framework, load_spec, validate_spec
from hitl_prime_directive import HitlPrimeDirectiveGate
from circuit_breaker import ConversationalSreCircuitBreaker


SPEC_PATH = MISSION_DIR / "open_agent_spec.yaml"


# ---------------------------------------------------------------------------
# Part 1 — Open Agent Spec Portability & Cross-Framework Compiler
# ---------------------------------------------------------------------------


def test_load_and_validate_winograd_open_agent_spec():
    spec = load_spec(SPEC_PATH)
    assert spec["metadata"]["name"] == "winograd-aura-m87-governor"
    assert len(spec["agents"]) >= 2
    assert len(spec["tools"]) >= 3
    assert validate_spec(spec) == []


def test_validate_spec_catches_broken_references():
    spec = load_spec(SPEC_PATH)
    broken = copy.deepcopy(spec)
    broken["agents"][0]["tools"].append("nonexistent_tool")
    broken["flow"]["entry_point"] = "ghost_agent"
    errors = validate_spec(broken)
    assert len(errors) >= 2


def test_compile_to_all_supported_frameworks_and_reject_unknown():
    spec = load_spec(SPEC_PATH)
    for target in SUPPORTED_TARGETS:
        code = compile_to_framework(spec, target=target)
        assert "horizon_telemetry_analyst" in code
        assert len(code.strip()) > 100

    with pytest.raises(ValueError):
        compile_to_framework(spec, target="UnknownFramework")


def test_load_spec_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_spec(MISSION_DIR / "does_not_exist.yaml")


# ---------------------------------------------------------------------------
# Part 2 — HITL Prime Directive Gate & SHA-256 Hash-Chained Audit Ledger
# ---------------------------------------------------------------------------


def test_hitl_three_tiers_default_deny_and_parameter_binding(capsys):
    gate = HitlPrimeDirectiveGate(commander_secret="WINOGRAD-M87-KEY")

    r_low = gate.execute_with_hitl_gate("read_star_chart", {"sector_id": "SEC-14-M87"})
    assert r_low["status"] == "AUTO_ALLOWED"

    r_med = gate.execute_with_hitl_gate("update_rag_index", {"doc_count": 12})
    assert r_med["status"] == "QUEUED_ASYNC_REVIEW"
    assert len(gate.async_review_queue) == 1

    r_unknown = gate.execute_with_hitl_gate("export_crew_pii", {"all": True})
    assert r_unknown["status"] == "BLOCKED"
    assert r_unknown["risk_tier"] == "UNKNOWN_DEFAULT_DENY"

    # Missing token blocks and displays anti-fatigue impact delta
    r_high_no_tok = gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "A"})
    assert r_high_no_tok["status"] == "BLOCKED"
    stdout = capsys.readouterr().out
    assert "ANTI-FATIGUE IMPACT DELTA" in stdout
    assert "vent_plasma_core" in stdout

    # Token signed for chamber A MUST NOT authorize chamber B (parameter binding)
    tok_a = gate.compute_commander_token("vent_plasma_core", {"chamber": "A"})
    r_swap = gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "B"}, commander_token=tok_a)
    assert r_swap["status"] == "BLOCKED"

    # Token matching exact args succeeds
    r_ok = gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "A"}, commander_token=tok_a)
    assert r_ok["status"] == "APPROVED_EXECUTED"

    assert len(gate.audit_ledger) == 6
    assert gate.verify_audit_chain() is True


def test_audit_chain_detects_tampering():
    gate = HitlPrimeDirectiveGate(commander_secret="WINOGRAD-M87-KEY")
    gate.execute_with_hitl_gate("read_star_chart", {"sector_id": "SEC-14-M87"})
    gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "A"})
    assert gate.verify_audit_chain() is True

    # Tamper with entry 0 payload -> chain verification must fail
    gate.audit_ledger[0]["payload"]["status"] = "TAMPERED"
    assert gate.verify_audit_chain() is False


# ---------------------------------------------------------------------------
# Part 3 — Conversational SRE Circuit Breaker
# ---------------------------------------------------------------------------


def test_circuit_breaker_rejects_100_percent_slo():
    with pytest.raises(ValueError):
        ConversationalSreCircuitBreaker(slo_target=1.0)
    with pytest.raises(ValueError):
        ConversationalSreCircuitBreaker(slo_target=0.0)


def test_circuit_breaker_l0_to_l1_to_l2_transitions_and_routing():
    cb = ConversationalSreCircuitBreaker(slo_target=0.99, total_window_requests=1000, l1_threshold_pct=20.0)
    assert cb.max_allowed_failures == 10
    assert cb.remaining_error_budget_pct() == 100.0
    assert cb.route_request("Check M87 jet telemetry")["mode"] == "L0_MULTI_AGENT_SWARM"

    # 7 failures -> 30% remaining -> still L0
    for _ in range(7):
        cb.record_turn(success=False, failure_reason="ttft_breach")
    assert cb.remaining_error_budget_pct() == 30.0
    assert cb.current_degradation_level() == "L0_MULTI_AGENT_SWARM"

    # 8th failure -> 20% remaining -> steps down to L1
    snap_l1 = cb.record_turn(success=False, failure_reason="citation_missing")
    assert snap_l1["mode"] == "L1_SINGLE_MODEL_STRICT_RAG"
    l1_route = cb.route_request("Check M87 jet telemetry")
    assert l1_route["mode"] == "L1_SINGLE_MODEL_STRICT_RAG"
    assert l1_route["llm_invoked"] is True

    # 9th & 10th failures -> 0% remaining -> trips L2 circuit breaker
    cb.record_turn(success=False, failure_reason="schema_invalid")
    snap_l2 = cb.record_turn(success=False, failure_reason="schema_invalid")
    assert snap_l2["remaining_budget_pct"] == 0.0
    assert snap_l2["mode"] == "L2_DETERMINISTIC_FALLBACK"

    high_risk = cb.route_request("Vent plasma core immediately")
    assert high_risk["mode"] == "L2_DETERMINISTIC_FALLBACK"
    assert high_risk["llm_invoked"] is False
    assert high_risk["fallback_action"] == "ESCALATE_TO_HUMAN_COMMANDER"

    benign = cb.route_request("Show baseline status")
    assert benign["mode"] == "L2_DETERMINISTIC_FALLBACK"
    assert benign["llm_invoked"] is False
    assert benign["fallback_action"] == "SERVE_STATIC_BASELINE"


# ---------------------------------------------------------------------------
# Part 3 & 4 — Documentation Completeness Checks
# ---------------------------------------------------------------------------


def test_dossier_and_ethical_audit_card_present_and_populated():
    dossier = (MISSION_DIR / "sre_reliability_dossier.md").read_text(encoding="utf-8")
    audit = (MISSION_DIR / "ethical_audit_card.md").read_text(encoding="utf-8")
    assert "[TODO" not in dossier
    assert "[TODO" not in audit
    assert "INC-14-WIN-01" in dossier
    assert "EU AI Act" in audit
    assert "NIST AI 600-1" in audit
    assert "Muhammad Qasim Siddiqui" in audit
