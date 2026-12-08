"""
Squadron Winograd — Mission 11, Part 4 (Security & Ethics Sentinel)
Deliverable: deadlock_byzantine_sentinel.py

- WaitForGraphMonitor.detect_cycle: iterative 3-color DFS over a wait-for graph.
  WHITE = unseen, GRAY = on the current path, BLACK = finished.
  Only an edge into a GRAY vertex closes a cycle, so diamond DAG merges are not flagged.
- SupervisorDeadlockArbiter.resolve_deadlock: pre-empts the lowest-priority edge of the cycle.
- ByzantineSwarmFirewall: quarantines readings with a MAD z-score above 3.5, and trips a token budget breaker.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

WHITE, GRAY, BLACK = 0, 1, 2


@dataclass
class Wait:
    waiter: str
    holder: str
    priority: int = 5


@dataclass
class Resolution:
    cycle: List[str]
    preempted: Optional[Wait]
    cycle_after: List[str]


class WaitForGraphMonitor:
    def __init__(self):
        self._edges: Dict[str, List[Wait]] = {}

    def add_wait(self, waiter: str, holder: str, priority: int = 5) -> None:
        self._edges.setdefault(waiter, []).append(Wait(waiter, holder, priority))
        self._edges.setdefault(holder, [])

    def drop_wait(self, waiter: str, holder: str) -> None:
        self._edges[waiter] = [e for e in self._edges.get(waiter, []) if e.holder != holder]

    def detect_cycle(self) -> List[str]:
        colour = {v: WHITE for v in self._edges}
        path: List[str] = []
        index: Dict[str, int] = {}

        for root in sorted(self._edges):
            if colour[root] != WHITE:
                continue
            # Iterative DFS: frames are (vertex, next edge index).
            frames: List[Tuple[str, int]] = [(root, 0)]
            colour[root] = GRAY
            index[root] = 0
            path.append(root)
            while frames:
                vertex, cursor = frames[-1]
                outgoing = self._edges.get(vertex, [])
                if cursor < len(outgoing):
                    frames[-1] = (vertex, cursor + 1)
                    nxt = outgoing[cursor].holder
                    if colour.get(nxt, WHITE) == GRAY:
                        start = index[nxt]
                        return path[start:] + [nxt]
                    if colour.get(nxt, WHITE) == WHITE:
                        colour[nxt] = GRAY
                        index[nxt] = len(path)
                        path.append(nxt)
                        frames.append((nxt, 0))
                else:
                    colour[vertex] = BLACK
                    index.pop(vertex, None)
                    path.pop()
                    frames.pop()
        return []


class SupervisorDeadlockArbiter:
    @staticmethod
    def resolve_deadlock(monitor: WaitForGraphMonitor) -> Resolution:
        cycle = monitor.detect_cycle()
        if not cycle:
            return Resolution([], None, [])
        candidates = []
        for u, v in zip(cycle, cycle[1:]):
            for edge in monitor._edges.get(u, []):
                if edge.holder == v:
                    candidates.append(edge)
                    break
        victim = min(candidates, key=lambda e: (e.priority, e.waiter, e.holder))
        monitor.drop_wait(victim.waiter, victim.holder)
        return Resolution(cycle, victim, monitor.detect_cycle())


class ByzantineSwarmFirewall:
    def __init__(self, z_limit: float = 3.5, token_budget: int = 16000):
        self.z_limit = z_limit
        self.token_budget = token_budget
        self.spent = 0

    def modified_z(self, value: float, median: float, mad: float) -> float:
        return 0.6745 * abs(value - median) / max(mad, 1e-9)

    def split_readings(self, readings: Dict[str, float]) -> Tuple[Dict[str, float], List[str]]:
        values = list(readings.values())
        median = statistics.median(values)
        mad = statistics.median([abs(v - median) for v in values])
        clean, bad = {}, []
        for name, value in readings.items():
            if self.modified_z(value, median, mad) > self.z_limit:
                bad.append(name)
            else:
                clean[name] = value
        return clean, bad

    def spend(self, tokens: int) -> bool:
        """Returns True when the swarm token breaker trips."""
        self.spent += tokens
        return self.spent > self.token_budget


if __name__ == "__main__":
    ring_free = WaitForGraphMonitor()
    ring_free.add_wait("Root", "BranchOne")
    ring_free.add_wait("Root", "BranchTwo")
    ring_free.add_wait("BranchOne", "Merge")
    ring_free.add_wait("BranchTwo", "Merge")
    assert ring_free.detect_cycle() == []
    print("[DAG] diamond merge accepted without a false alarm")

    lock = WaitForGraphMonitor()
    lock.add_wait("Navigator", "Checker", priority=9)
    lock.add_wait("Checker", "Packer", priority=7)
    lock.add_wait("Packer", "Navigator", priority=2)
    res = SupervisorDeadlockArbiter.resolve_deadlock(lock)
    print(f"[Deadlock] cycle={res.cycle} preempted={res.preempted.waiter}->{res.preempted.holder} after={res.cycle_after}")
    assert res.cycle[0] == res.cycle[-1] and set(res.cycle) == {"Navigator", "Checker", "Packer"}
    assert (res.preempted.waiter, res.preempted.holder) == ("Packer", "Navigator")
    assert res.cycle_after == []

    fw = ByzantineSwarmFirewall(z_limit=3.5, token_budget=10000)
    clean, bad = fw.split_readings({"Sonar_1": -21.3, "Sonar_2": -20.8, "Sonar_3": -21.5,
                                    "Sonar_4": -20.9, "Spoofer": 800.0})
    print(f"[Firewall] clean={list(clean)} quarantined={bad}")
    assert bad == ["Spoofer"] and "Spoofer" not in clean
    assert fw.spend(6000) is False and fw.spend(5000) is True
    print("[PASS] Part 4 Security: 3-color DFS, deadlock arbiter and Byzantine firewall verified.")
