"""Winograd mission-11 test suite. Run from mission-11/: python -m pytest tests -q"""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from blackboard_debate_consensus import Ballot, DebateConsensusAggregator, VersionedBlackboard  # noqa: E402
from deadlock_byzantine_sentinel import (  # noqa: E402
    ByzantineSwarmFirewall, SupervisorDeadlockArbiter, WaitForGraphMonitor)
from handoff_contract_protocol import ContextScopingGate, DelegationMode, HandoffEnvelope  # noqa: E402
from swarm_state_graph_architect import ReducerMode, SwarmStateGraph, WorkerNode  # noqa: E402


# ---- Part 1 -------------------------------------------------------------
def test_reducers_merge_without_loss():
    g = SwarmStateGraph()
    g.set_reducer("log", ReducerMode.APPEND_LIST)
    g.set_reducer("units", ReducerMode.SUM_NUMERIC)
    g.set_reducer("best", ReducerMode.MAX_CONFIDENCE)
    g.state = {}
    for value in ["a", "b"]:
        g.apply_reduction("log", value)
    g.apply_reduction("units", 3)
    g.apply_reduction("units", 4)
    g.apply_reduction("best", (0.5, "x"))
    g.apply_reduction("best", (0.9, "y"))
    g.apply_reduction("best", (0.2, "z"))
    assert g.state == {"log": ["a", "b"], "units": 7, "best": (0.9, "y")}


def test_max_confidence_rejects_bad_shape():
    g = SwarmStateGraph()
    g.set_reducer("best", ReducerMode.MAX_CONFIDENCE)
    with pytest.raises(ValueError):
        g.apply_reduction("best", 0.9)


def test_step_budget_stops_runaway_loop():
    g = SwarmStateGraph(max_steps=3)
    g.add_worker(WorkerNode("Loop", lambda s: {}, 10.0))
    g.add_edge("Loop", "Loop")
    with pytest.raises(RuntimeError, match="STEP_BUDGET_EXCEEDED"):
        g.execute_graph("Loop")


def test_amdahl_speedup_formula():
    g = SwarmStateGraph()
    for name, ms in [("S", 100.0), ("A", 200.0), ("B", 300.0), ("T", 50.0)]:
        g.add_worker(WorkerNode(name, lambda s: {}, ms))
    # coord = 100 + 50 = 150 ; branch = [200, 300] -> (150+500)/(150+300) = 650/450
    assert g.calculate_amdahl_speedup(["S", "T"], ["A", "B"]) == round(650 / 450, 4)


# ---- Part 2 -------------------------------------------------------------
def _state():
    return {"harbor": "H-1", "manifest": {"n": 3}, "chat": ["x" * 200] * 10, "radar": "R" * 500}


def test_least_context_projection_drops_noise():
    gate = ContextScopingGate("Dispatcher")
    env = HandoffEnvelope("e1", "Dispatcher", "Route", DelegationMode.SUBROUTINE_TOOL,
                          ("harbor",), {}, ("lane",))
    projected = gate.process_handoff(_state(), env)
    assert set(projected) == {"harbor", "_payload"}
    assert gate.ledger[-1].eta_compression > 0.9


def test_subroutine_returns_control_and_peer_does_not():
    gate = ContextScopingGate("Dispatcher")
    sub = HandoffEnvelope("s", "Dispatcher", "Route", DelegationMode.SUBROUTINE_TOOL, (), {}, ("lane",))
    gate.process_handoff(_state(), sub)
    assert gate.return_stack == ["Dispatcher"]
    assert gate.finish(sub, {"lane": "N"}) == "Dispatcher"
    peer = HandoffEnvelope("p", "Dispatcher", "Safety", DelegationMode.PEER_TRANSFER, (), {}, ())
    gate.process_handoff(_state(), peer)
    assert gate.active_agent == "Safety" and gate.return_stack == []


def test_hop_limit_and_contract_violation():
    gate = ContextScopingGate()
    env = HandoffEnvelope("h", "A", "B", DelegationMode.PEER_TRANSFER, (), {}, (), hop_count=6, max_hops=5)
    with pytest.raises(RuntimeError, match="HOP_LIMIT_EXCEEDED"):
        gate.process_handoff({}, env)
    sub = HandoffEnvelope("c", "A", "B", DelegationMode.SUBROUTINE_TOOL, (), {}, ("lane", "eta"))
    with pytest.raises(ValueError, match="CONTRACT_VIOLATION"):
        gate.validate_response(sub, {"lane": "N"})


# ---- Part 3 -------------------------------------------------------------
def test_occ_conflict_and_acl():
    board = VersionedBlackboard()
    board.grant("cargo/", {"architect", "data"})
    assert board.write_optimistic("cargo/k", 1, expected_version=0, writer_role="data") == 1
    with pytest.raises(ValueError, match="CONCURRENCY_CONFLICT"):
        board.write_optimistic("cargo/k", 2, expected_version=0, writer_role="architect")
    with pytest.raises(PermissionError):
        board.write_optimistic("cargo/k", 3, expected_version=1, writer_role="guest")


def test_condorcet_values():
    agg = DebateConsensusAggregator()
    assert agg.compute_condorcet_probability(3, 0.70) == pytest.approx(0.784)
    assert agg.compute_condorcet_probability(1, 0.70) == pytest.approx(0.70)
    with pytest.raises(ValueError):
        agg.compute_condorcet_probability(4, 0.70)


def test_quorum_rescues_minority_and_flags_echo():
    agg = DebateConsensusAggregator()
    panel = [Ballot("E", +1, 0.92, 0.95), Ballot("C1", -1, 0.55, 0.60),
             Ballot("C2", -1, 0.55, 0.60, previous_vote=+1, new_evidence=False)]
    res = agg.aggregate_weighted_quorum(panel, rho=0.82)
    assert res.majority_vote == -1 and res.weighted_vote == +1
    assert res.echo_chamber and res.flips == 1


def test_no_echo_when_diverse_and_no_flip():
    agg = DebateConsensusAggregator()
    res = agg.aggregate_weighted_quorum([Ballot("A", +1, 0.8, 0.9)], rho=0.1)
    assert res.echo_chamber is False


# ---- Part 4 -------------------------------------------------------------
def test_diamond_dag_has_no_false_cycle():
    m = WaitForGraphMonitor()
    for u, v in [("R", "A"), ("R", "B"), ("A", "M"), ("B", "M")]:
        m.add_wait(u, v)
    assert m.detect_cycle() == []


def test_three_cycle_detected_and_preempted():
    m = WaitForGraphMonitor()
    m.add_wait("X", "Y", priority=9)
    m.add_wait("Y", "Z", priority=7)
    m.add_wait("Z", "X", priority=1)
    res = SupervisorDeadlockArbiter.resolve_deadlock(m)
    assert res.cycle[0] == res.cycle[-1] and set(res.cycle) == {"X", "Y", "Z"}
    assert (res.preempted.waiter, res.preempted.holder) == ("Z", "X")
    assert res.cycle_after == []


def test_firewall_quarantine_and_budget():
    fw = ByzantineSwarmFirewall(z_limit=3.5, token_budget=100)
    clean, bad = fw.split_readings({"a": 10.0, "b": 10.2, "c": 9.9, "d": 10.1, "evil": 500.0})
    assert bad == ["evil"] and set(clean) == {"a", "b", "c", "d"}
    assert fw.spend(60) is False and fw.spend(50) is True
