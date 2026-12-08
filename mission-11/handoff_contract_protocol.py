"""
Squadron Winograd — Mission 11, Part 2 (Communications & Protocol Officer)
Deliverable: handoff_contract_protocol.py

Typed handoff envelopes for multi-agent delegation:
- least-context projection: a specialist only sees the keys its envelope whitelists
- two delegation modes: PEER_TRANSFER (pointer moves, caller not kept) and
  SUBROUTINE_TOOL (caller is pushed on a return stack, then restored)
- output contracts: a specialist reply must contain the declared fields
- hop budget: HOP_LIMIT_EXCEEDED once a delegation chain is too long
"""
from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List


class DelegationMode(enum.Enum):
    PEER_TRANSFER = "peer_transfer"
    SUBROUTINE_TOOL = "subroutine_tool"


@dataclass(frozen=True)
class HandoffEnvelope:
    envelope_id: str
    sender: str
    recipient: str
    mode: DelegationMode
    whitelist: tuple
    payload: Dict[str, Any]
    required_fields: tuple
    hop_count: int = 0
    max_hops: int = 5


@dataclass
class HandoffRecord:
    envelope_id: str
    active_agent: str
    return_stack: List[str]
    projected_state: Dict[str, Any]
    eta_compression: float


def _size(obj: Any) -> int:
    return len(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str))


class ContextScopingGate:
    def __init__(self, coordinator: str = "Coordinator"):
        self.active_agent = coordinator
        self.return_stack: List[str] = []
        self.ledger: List[HandoffRecord] = []

    def compute_compression_ratio(self, global_state: Dict[str, Any], scoped_state: Dict[str, Any]) -> float:
        """eta = 1 - |serialize(scoped)| / |serialize(global)|  (0 = no savings)."""
        whole = _size(global_state)
        if whole == 0:
            return 0.0
        return round(1.0 - _size(scoped_state) / whole, 4)

    def process_handoff(self, global_state: Dict[str, Any], envelope: HandoffEnvelope) -> Dict[str, Any]:
        if envelope.hop_count > envelope.max_hops:
            raise RuntimeError(
                f"HOP_LIMIT_EXCEEDED: {envelope.envelope_id} reached hop {envelope.hop_count} "
                f"(limit {envelope.max_hops})"
            )

        projected = {key: global_state[key] for key in envelope.whitelist if key in global_state}
        projected["_payload"] = dict(envelope.payload)

        if envelope.mode is DelegationMode.SUBROUTINE_TOOL:
            self.return_stack.append(self.active_agent)
        self.active_agent = envelope.recipient

        self.ledger.append(HandoffRecord(
            envelope_id=envelope.envelope_id,
            active_agent=self.active_agent,
            return_stack=list(self.return_stack),
            projected_state=projected,
            eta_compression=self.compute_compression_ratio(global_state, projected),
        ))
        return projected

    def validate_response(self, envelope: HandoffEnvelope, response: Dict[str, Any]) -> None:
        missing = [f for f in envelope.required_fields if f not in response]
        if missing:
            raise ValueError(f"CONTRACT_VIOLATION: {envelope.recipient} omitted {missing}")

    def finish(self, envelope: HandoffEnvelope, response: Dict[str, Any]) -> str:
        """Close a delegation: validate the reply and return control when the call was a subroutine."""
        self.validate_response(envelope, response)
        if envelope.mode is DelegationMode.SUBROUTINE_TOOL and self.return_stack:
            self.active_agent = self.return_stack.pop()
        return self.active_agent


if __name__ == "__main__":
    gate = ContextScopingGate(coordinator="Dispatcher")
    global_state = {
        "harbor_id": "HBR-07",
        "lane_manifest": {"lanes": 3, "closed": ["C"]},
        "chat_transcript": ["msg-%02d %s" % (i, "." * 140) for i in range(15)],
        "raw_radar_dump": "RADAR " * 300,
        "staff_roster": ["crane ops", "night shift"],
    }

    route_env = HandoffEnvelope(
        envelope_id="W-SUB-01", sender="Dispatcher", recipient="RouteSpecialist",
        mode=DelegationMode.SUBROUTINE_TOOL, whitelist=("harbor_id", "lane_manifest"),
        payload={"task": "pick_lane"}, required_fields=("lane", "eta_min"), hop_count=1,
    )
    projected = gate.process_handoff(global_state, route_env)
    record = gate.ledger[-1]
    print(f"[Subroutine] active={gate.active_agent} stack={gate.return_stack} eta={record.eta_compression}")
    assert "chat_transcript" not in projected and "raw_radar_dump" not in projected
    assert gate.return_stack == ["Dispatcher"] and record.eta_compression > 0.75

    assert gate.finish(route_env, {"lane": "A", "eta_min": 14}) == "Dispatcher"
    assert gate.return_stack == []

    peer_env = HandoffEnvelope(
        envelope_id="W-PEER-02", sender="Dispatcher", recipient="SafetyCritic",
        mode=DelegationMode.PEER_TRANSFER, whitelist=("harbor_id",),
        payload={"lane": "A"}, required_fields=("approved",), hop_count=2,
    )
    gate.process_handoff(global_state, peer_env)
    assert gate.active_agent == "SafetyCritic" and gate.return_stack == []

    try:
        gate.process_handoff(global_state, HandoffEnvelope(
            envelope_id="W-LOOP-99", sender="SafetyCritic", recipient="RouteSpecialist",
            mode=DelegationMode.PEER_TRANSFER, whitelist=(), payload={}, required_fields=(),
            hop_count=6, max_hops=5,
        ))
        raise AssertionError("expected HOP_LIMIT_EXCEEDED")
    except RuntimeError as exc:
        print(f"[Hop guard] {exc}")
        assert "HOP_LIMIT_EXCEEDED" in str(exc)

    try:
        gate.finish(route_env, {"lane": "A"})
        raise AssertionError("expected CONTRACT_VIOLATION")
    except ValueError as exc:
        print(f"[Contract] {exc}")

    print("[PASS] Part 2 Protocol: least-context envelopes, return stack and hop guard verified.")
