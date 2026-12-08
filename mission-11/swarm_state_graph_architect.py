"""
Squadron Winograd — Mission 11, Part 1 (Systems Architect)
Deliverable: swarm_state_graph_architect.py

A small state-graph runtime for multi-agent swarms:
- channel reducers (OVERWRITE, APPEND_LIST, SUM_NUMERIC, MAX_CONFIDENCE)
- sequential edges, conditional routers, and parallel fan-out/gather groups
- a hard step budget (max_steps) against runaway loops
- critical-path latency and the agentic Amdahl speedup
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ReducerMode(enum.Enum):
    OVERWRITE = "overwrite"          # last write wins
    APPEND_LIST = "append_list"      # ordered concatenation
    SUM_NUMERIC = "sum_numeric"      # additive counters
    MAX_CONFIDENCE = "max_confidence"  # keep the (confidence, payload) pair with the highest confidence


@dataclass
class WorkerNode:
    name: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    latency_ms: float
    tokens: int = 0


@dataclass
class ParallelBlock:
    fan_out_from: str
    members: List[str]
    gather_into: str


@dataclass
class RunReport:
    trace: List[str]
    steps: int
    tokens: int
    sequential_ms: float
    critical_path_ms: float
    speedup: float
    state: Dict[str, Any] = field(default_factory=dict)


class SwarmStateGraph:
    def __init__(self, max_steps: int = 20):
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.max_steps = max_steps
        self.workers: Dict[str, WorkerNode] = {}
        self.reducers: Dict[str, ReducerMode] = {}
        self.next_hop: Dict[str, str] = {}
        self.routers: Dict[str, Callable[[Dict[str, Any]], Optional[str]]] = {}
        self.blocks: Dict[str, ParallelBlock] = {}
        self.state: Dict[str, Any] = {}

    # ---- wiring -----------------------------------------------------------
    def add_worker(self, node: WorkerNode) -> None:
        self.workers[node.name] = node

    def set_reducer(self, key: str, mode: ReducerMode) -> None:
        self.reducers[key] = mode

    def add_edge(self, source: str, target: str) -> None:
        self.next_hop[source] = target

    def add_router(self, source: str, router: Callable[[Dict[str, Any]], Optional[str]]) -> None:
        self.routers[source] = router

    def add_parallel_block(self, fan_out_from: str, members: List[str], gather_into: str) -> None:
        self.blocks[fan_out_from] = ParallelBlock(fan_out_from, list(members), gather_into)

    # ---- channel reducers ---------------------------------------------------
    def apply_reduction(self, key: str, value: Any) -> None:
        mode = self.reducers.get(key, ReducerMode.OVERWRITE)
        if mode is ReducerMode.OVERWRITE:
            self.state[key] = value
        elif mode is ReducerMode.APPEND_LIST:
            current = list(self.state.get(key, []))
            current.extend(value if isinstance(value, list) else [value])
            self.state[key] = current
        elif mode is ReducerMode.SUM_NUMERIC:
            self.state[key] = self.state.get(key, 0) + value
        elif mode is ReducerMode.MAX_CONFIDENCE:
            if not (isinstance(value, tuple) and len(value) == 2):
                raise ValueError(f"MAX_CONFIDENCE channel '{key}' expects a (confidence, payload) tuple")
            best = self.state.get(key)
            if best is None or float(value[0]) > float(best[0]):
                self.state[key] = value

    def _merge(self, delta: Dict[str, Any]) -> None:
        for key, value in delta.items():
            self.apply_reduction(key, value)

    # ---- latency model ------------------------------------------------------
    def calculate_amdahl_speedup(self, sequential: List[str], parallel: List[str]) -> float:
        """
        S = T_seq / T_crit with
        T_seq  = l_coord + sum(l_w)
        T_crit = l_coord + max(l_w)
        """
        if not parallel:
            return 1.0
        coord = sum(self.workers[n].latency_ms for n in sequential)
        branch = [self.workers[n].latency_ms for n in parallel]
        t_seq = coord + sum(branch)
        t_crit = coord + max(branch)
        return round(t_seq / t_crit, 4) if t_crit > 0 else 1.0

    # ---- execution ----------------------------------------------------------
    def execute_graph(self, entry: str, initial_state: Optional[Dict[str, Any]] = None) -> RunReport:
        self.state = dict(initial_state or {})
        trace: List[str] = []
        steps = tokens = 0
        t_seq = t_crit = 0.0
        cursor: Optional[str] = entry

        def charge(node: WorkerNode) -> None:
            nonlocal steps, tokens
            steps += 1
            if steps > self.max_steps:
                raise RuntimeError(f"STEP_BUDGET_EXCEEDED: more than {self.max_steps} transitions")
            tokens += node.tokens

        while cursor is not None:
            node = self.workers[cursor]
            charge(node)
            trace.append(node.name)
            self._merge(node.handler(dict(self.state)))
            t_seq += node.latency_ms
            t_crit += node.latency_ms

            if cursor in self.blocks:
                block = self.blocks[cursor]
                snapshot = dict(self.state)
                deltas = []
                branch_ms = []
                for member in block.members:
                    w = self.workers[member]
                    charge(w)
                    trace.append(w.name)
                    deltas.append(w.handler(dict(snapshot)))
                    branch_ms.append(w.latency_ms)
                # Gather barrier: apply worker deltas in declared member order.
                for delta in deltas:
                    self._merge(delta)
                t_seq += sum(branch_ms)
                t_crit += max(branch_ms)
                cursor = block.gather_into
            elif cursor in self.routers:
                cursor = self.routers[cursor](self.state)
            else:
                cursor = self.next_hop.get(cursor)

        speedup = round(t_seq / t_crit, 4) if t_crit > 0 else 1.0
        return RunReport(trace, steps, tokens, round(t_seq, 2), round(t_crit, 2), speedup, dict(self.state))


if __name__ == "__main__":
    graph = SwarmStateGraph(max_steps=15)
    graph.set_reducer("convoy_log", ReducerMode.APPEND_LIST)
    graph.set_reducer("fuel_units", ReducerMode.SUM_NUMERIC)
    graph.set_reducer("best_lane", ReducerMode.MAX_CONFIDENCE)
    graph.set_reducer("route", ReducerMode.OVERWRITE)

    graph.add_worker(WorkerNode("Dispatch", lambda s: {"route": "harbor-7"}, 110.0, tokens=170))
    graph.add_worker(WorkerNode("LaneA", lambda s: {"convoy_log": "lane A clear", "fuel_units": 300, "best_lane": (0.81, "A")}, 240.0, tokens=200))
    graph.add_worker(WorkerNode("LaneB", lambda s: {"convoy_log": "lane B slow", "fuel_units": 275, "best_lane": (0.94, "B")}, 280.0, tokens=210))
    graph.add_worker(WorkerNode("LaneC", lambda s: {"convoy_log": "lane C closed", "fuel_units": 150, "best_lane": (0.67, "C")}, 230.0, tokens=190))
    graph.add_worker(WorkerNode("Settle", lambda s: {"route": f"harbor-7 via {s['best_lane'][1]}"}, 130.0, tokens=150))

    graph.add_parallel_block("Dispatch", ["LaneA", "LaneB", "LaneC"], "Settle")
    report = graph.execute_graph("Dispatch")
    expected = graph.calculate_amdahl_speedup(["Dispatch", "Settle"], ["LaneA", "LaneB", "LaneC"])

    print(f"[Run] steps={report.steps} tokens={report.tokens} T_seq={report.sequential_ms}ms "
          f"T_crit={report.critical_path_ms}ms speedup={report.speedup}x")
    print(f"[Channels] log_items={len(report.state['convoy_log'])} fuel={report.state['fuel_units']} "
          f"best_lane={report.state['best_lane']} route={report.state['route']!r}")

    assert report.trace == ["Dispatch", "LaneA", "LaneB", "LaneC", "Settle"]
    assert len(report.state["convoy_log"]) == 3
    assert report.state["fuel_units"] == 725
    assert report.state["best_lane"] == (0.94, "B")
    assert report.speedup == expected and report.speedup > 1.8
    print("[PASS] Part 1 Architect: state graph, reducers and Amdahl speedup verified.")
