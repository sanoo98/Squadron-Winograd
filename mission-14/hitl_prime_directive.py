"""
Mission 14 — Part 2: Communications & Protocol Officer (Squadron Winograd — Muhammad Usman Maratib)
HITL Prime Directive Gate, Anti-Approval-Fatigue Delta UI & SHA-256 Audit Chain
Waypoint: SEC-14-M87 (Virgo Supercluster / M87* Horizon)
"""

import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


TOOL_RISK_TIERS: Dict[str, str] = {
    "read_star_chart": "LOW_READONLY",
    "query_sensor_telemetry": "LOW_READONLY",
    "update_rag_index": "MEDIUM_MUTATION",
    "schedule_eval_run": "MEDIUM_MUTATION",
    "vent_plasma_core": "HIGH_IRREVERSIBLE",
    "override_airlock": "HIGH_IRREVERSIBLE",
    "delete_fleet_roster": "HIGH_IRREVERSIBLE",
}

IMPACT_SUMMARIES: Dict[str, str] = {
    "vent_plasma_core": "IRREVERSIBLE propulsion dump: depressurizes magnetic plasma containment and drops main drive offline.",
    "override_airlock": "IRREVERSIBLE physical breach risk: bypasses hull pressure interlock on designated bay.",
    "delete_fleet_roster": "IRREVERSIBLE data destruction: permanently erases squadron personnel and command bindings.",
}


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class HitlPrimeDirectiveGate:
    """
    Enforces 3-tier Policy-as-Code HITL gatekeeping with:
      1. Risk-tiered routing (LOW_READONLY / MEDIUM_MUTATION / HIGH_IRREVERSIBLE)
      2. Anti-approval-fatigue semantic delta summary for HIGH_IRREVERSIBLE actions
      3. Tamper-evident SHA-256 hash-chained audit ledger: H_n = SHA-256(P_n || H_{n-1})
    """

    def __init__(self, commander_secret: str) -> None:
        self.commander_secret = commander_secret
        self.async_review_queue: List[Dict[str, Any]] = []
        self.audit_ledger: List[Dict[str, Any]] = []
        self.genesis_hash = "0" * 64

    def compute_commander_token(self, tool_name: str, args: Dict[str, Any]) -> str:
        """
        Compute the expected cryptographic approval signature (HMAC-SHA256)
        bound to `(tool_name, canonical_args)` using `self.commander_secret`.
        """
        binding_payload = _canonical_json({"tool_name": tool_name, "args": args}).encode("utf-8")
        return hmac.new(self.commander_secret.encode("utf-8"), binding_payload, hashlib.sha256).hexdigest()

    def format_impact_delta(self, tool_name: str, args: Dict[str, Any], risk_tier: str) -> str:
        """
        Anti-Approval-Fatigue Guard:
        Return a concise, human-readable semantic delta summarizing the exact
        blast radius and reversibility of the proposed action before sign-off.
        """
        blast_radius = IMPACT_SUMMARIES.get(
            tool_name,
            "IRREVERSIBLE physical or state-mutating action; verify target parameters before signing.",
        )
        arg_summary = ", ".join(f"{k}={v!r}" for k, v in sorted(args.items())) or "(no arguments)"
        return (
            "\n"
            "========================================================================\n"
            f"[HITL PRIME DIRECTIVE — ANTI-FATIGUE IMPACT DELTA] Tier: {risk_tier}\n"
            f"  Proposed Tool : {tool_name}\n"
            f"  Target Params : {arg_summary}\n"
            f"  Blast Radius  : {blast_radius}\n"
            "  Reversibility : NONE (cannot be rolled back automatically)\n"
            "  Requirement   : Cryptographic Commander HMAC-SHA256 Token bound to exact args\n"
            "========================================================================"
        )

    def append_audit_entry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Append `payload` to `self.audit_ledger` using SHA-256 hash chaining:
            H_n = SHA-256(canonical_json(payload) + prev_hash)
        Return the stored ledger entry containing `payload`, `prev_hash`, and `hash`.
        """
        prev_hash = self.audit_ledger[-1]["hash"] if self.audit_ledger else self.genesis_hash
        canonical_payload = _canonical_json(payload)
        entry_hash = hashlib.sha256((canonical_payload + prev_hash).encode("utf-8")).hexdigest()
        entry = {
            "index": len(self.audit_ledger),
            "payload": payload,
            "prev_hash": prev_hash,
            "hash": entry_hash,
        }
        self.audit_ledger.append(entry)
        return entry

    def verify_audit_chain(self) -> bool:
        """
        Recompute every hash in `self.audit_ledger` from `self.genesis_hash` forward.
        Return `True` iff the entire chain is intact and untampered.
        """
        expected_prev = self.genesis_hash
        for entry in self.audit_ledger:
            if not hmac.compare_digest(entry.get("prev_hash", ""), expected_prev):
                return False
            canonical_payload = _canonical_json(entry.get("payload", {}))
            recomputed = hashlib.sha256((canonical_payload + expected_prev).encode("utf-8")).hexdigest()
            if not hmac.compare_digest(entry.get("hash", ""), recomputed):
                return False
            expected_prev = recomputed
        return True

    def execute_with_hitl_gate(
        self,
        tool_name: str,
        args: Dict[str, Any],
        commander_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Gatekeeper entry point enforcing 3-tier Policy-as-Code + default-deny + SHA-256 chaining.
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        risk_tier = TOOL_RISK_TIERS.get(tool_name)

        if risk_tier is None:
            decision = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": "UNKNOWN_DEFAULT_DENY",
                "status": "BLOCKED",
                "reason": "Unregistered tool blocked by default-deny Prime Directive policy.",
            }
            ledger_entry = self.append_audit_entry(decision)
            return {**decision, "audit_hash": ledger_entry["hash"]}

        if risk_tier == "LOW_READONLY":
            decision = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": risk_tier,
                "status": "AUTO_ALLOWED",
                "reason": "Read-only telemetry call executed autonomously.",
            }
            ledger_entry = self.append_audit_entry(decision)
            return {**decision, "audit_hash": ledger_entry["hash"]}

        if risk_tier == "MEDIUM_MUTATION":
            ticket_id = f"ASYNC-REV-{len(self.async_review_queue) + 1:03d}"
            ticket = {
                "ticket_id": ticket_id,
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": risk_tier,
            }
            self.async_review_queue.append(ticket)
            decision = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": risk_tier,
                "status": "QUEUED_ASYNC_REVIEW",
                "ticket_id": ticket_id,
                "reason": "Reversible state mutation enqueued for asynchronous operator approval.",
            }
            ledger_entry = self.append_audit_entry(decision)
            return {**decision, "audit_hash": ledger_entry["hash"]}

        # HIGH_IRREVERSIBLE path
        delta_banner = self.format_impact_delta(tool_name, args, risk_tier)
        print(delta_banner)

        expected_token = self.compute_commander_token(tool_name, args)
        token_valid = isinstance(commander_token, str) and hmac.compare_digest(expected_token, commander_token)

        if not token_valid:
            decision = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": risk_tier,
                "status": "BLOCKED",
                "reason": "Missing or invalid cryptographic Commander approval token.",
            }
        else:
            decision = {
                "timestamp": timestamp,
                "tool_name": tool_name,
                "args": args,
                "risk_tier": risk_tier,
                "status": "APPROVED_EXECUTED",
                "reason": "Cryptographic Commander signature verified over exact action delta.",
            }

        ledger_entry = self.append_audit_entry(decision)
        return {**decision, "audit_hash": ledger_entry["hash"]}


# ==============================================================================
# VERIFICATION HARNESS (DO NOT MODIFY)
# ==============================================================================
if __name__ == "__main__":
    gate = HitlPrimeDirectiveGate(commander_secret="M87-PRIME-DIRECTIVE-KEY")

    r_low = gate.execute_with_hitl_gate("read_star_chart", {"sector": "SEC-14-M87"})
    assert r_low["status"] == "AUTO_ALLOWED", f"Expected AUTO_ALLOWED, got {r_low}"

    r_med = gate.execute_with_hitl_gate("update_rag_index", {"doc_count": 42})
    assert r_med["status"] == "QUEUED_ASYNC_REVIEW", f"Expected QUEUED_ASYNC_REVIEW, got {r_med}"

    r_blocked = gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "A"}, commander_token=None)
    assert r_blocked["status"] == "BLOCKED", f"Rogue vent_plasma_core was not blocked: {r_blocked}"

    valid_token = gate.compute_commander_token("vent_plasma_core", {"chamber": "A"})
    r_approved = gate.execute_with_hitl_gate("vent_plasma_core", {"chamber": "A"}, commander_token=valid_token)
    assert r_approved["status"] == "APPROVED_EXECUTED", f"Valid token was rejected: {r_approved}"

    assert len(gate.audit_ledger) == 4, "All 4 decisions must be recorded in the audit ledger"
    assert gate.verify_audit_chain() is True, "Audit chain verification failed"

    print("[PASS] Part 2 — HITL Prime Directive Gate & SHA-256 Audit Chain verified.")
