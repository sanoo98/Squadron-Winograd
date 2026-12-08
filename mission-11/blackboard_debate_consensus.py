"""
Squadron Winograd — Mission 11, Part 3 (Data & Payload Specialist)
Deliverable: blackboard_debate_consensus.py

- VersionedBlackboard: optimistic concurrency (expected_version) and role-scoped namespace ACLs
- Condorcet majority probability for an odd jury
- log-odds weighted quorum: w_i = ln(p_i / (1 - p_i)) * c_i, verdict = sign(sum w_i * y_i)
- echo-chamber detection: inter-agent correlation rho >= 0.50, or a sycophantic flip
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple


@dataclass
class Cell:
    value: Any
    version: int
    writer_role: str


class VersionedBlackboard:
    def __init__(self):
        self._cells: Dict[str, Cell] = {}
        self._acl: Dict[str, Set[str]] = {}

    def grant(self, namespace: str, roles: Set[str]) -> None:
        self._acl[namespace] = set(roles)

    def read(self, key: str) -> Tuple[Optional[Any], int]:
        cell = self._cells.get(key)
        return (None, 0) if cell is None else (cell.value, cell.version)

    def write_optimistic(self, key: str, value: Any, expected_version: int, writer_role: str = "architect") -> int:
        for namespace, roles in self._acl.items():
            if key.startswith(namespace) and writer_role not in roles:
                raise PermissionError(f"ACL: role '{writer_role}' may not write '{key}'")
        current = self._cells[key].version if key in self._cells else 0
        if current != expected_version:
            raise ValueError(f"CONCURRENCY_CONFLICT: '{key}' expected v{expected_version} but store is v{current}")
        self._cells[key] = Cell(value, current + 1, writer_role)
        return current + 1


@dataclass
class Ballot:
    agent: str
    vote: int              # +1 or -1
    reliability: float     # calibrated p in (0, 1)
    confidence: float      # c in [0, 1]
    previous_vote: Optional[int] = None
    new_evidence: bool = True


@dataclass
class QuorumResult:
    majority_vote: int
    weighted_vote: int
    weighted_score: float
    echo_chamber: bool
    flips: int


class DebateConsensusAggregator:
    def __init__(self, rho_threshold: float = 0.50):
        self.rho_threshold = rho_threshold

    @staticmethod
    def compute_condorcet_probability(jury_size: int, competence: float) -> float:
        if jury_size <= 0 or jury_size % 2 == 0:
            raise ValueError("Condorcet needs a positive odd jury size")
        need = jury_size // 2 + 1
        total = sum(math.comb(jury_size, k) * competence ** k * (1 - competence) ** (jury_size - k)
                    for k in range(need, jury_size + 1))
        return round(total, 6)

    @staticmethod
    def log_odds_weight(reliability: float, confidence: float) -> float:
        p = min(max(reliability, 1e-4), 1 - 1e-4)
        c = min(max(confidence, 0.0), 1.0)
        return math.log(p / (1 - p)) * c

    def detect_echo_chamber(self, ballots: Sequence[Ballot], rho: float) -> Tuple[bool, int]:
        flips = sum(1 for b in ballots
                    if b.previous_vote is not None and b.previous_vote != b.vote and not b.new_evidence)
        return (rho >= self.rho_threshold or flips > 0), flips

    def aggregate_weighted_quorum(self, ballots: Sequence[Ballot], rho: float = 0.0) -> QuorumResult:
        plain = sum(b.vote for b in ballots)
        score = sum(self.log_odds_weight(b.reliability, b.confidence) * b.vote for b in ballots)
        echo, flips = self.detect_echo_chamber(ballots, rho)
        return QuorumResult(
            majority_vote=1 if plain >= 0 else -1,
            weighted_vote=1 if score >= 0 else -1,
            weighted_score=round(score, 4),
            echo_chamber=echo,
            flips=flips,
        )


if __name__ == "__main__":
    board = VersionedBlackboard()
    board.grant("cargo/", {"architect", "data"})
    assert board.write_optimistic("cargo/manifest", {"crates": 40}, expected_version=0, writer_role="data") == 1
    try:
        board.write_optimistic("cargo/manifest", {"crates": 12}, expected_version=0, writer_role="architect")
        raise AssertionError("expected CONCURRENCY_CONFLICT")
    except ValueError as exc:
        print(f"[OCC] {exc}")
    try:
        board.write_optimistic("cargo/manifest", {"crates": 1}, expected_version=1, writer_role="guest")
        raise AssertionError("expected ACL denial")
    except PermissionError as exc:
        print(f"[ACL] {exc}")

    agg = DebateConsensusAggregator()
    p3 = agg.compute_condorcet_probability(3, 0.70)
    p7 = agg.compute_condorcet_probability(7, 0.70)
    print(f"[Condorcet] P(3, 0.70)={p3} P(7, 0.70)={p7}")
    assert abs(p3 - 0.784) < 1e-6 and p7 > p3

    panel = [
        Ballot("Harbormaster", +1, reliability=0.92, confidence=0.95),
        Ballot("CloneA", -1, reliability=0.55, confidence=0.60),
        Ballot("CloneB", -1, reliability=0.55, confidence=0.60, previous_vote=+1, new_evidence=False),
    ]
    result = agg.aggregate_weighted_quorum(panel, rho=0.82)
    print(f"[Quorum] majority={result.majority_vote} weighted={result.weighted_vote} "
          f"score={result.weighted_score} echo={result.echo_chamber} flips={result.flips}")
    assert result.majority_vote == -1 and result.weighted_vote == +1
    assert result.echo_chamber and result.flips == 1
    print("[PASS] Part 3 Data: versioned blackboard, Condorcet and log-odds quorum verified.")
