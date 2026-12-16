"""
Mission 14 — Part 3: Data & Payload Specialist (Squadron Winograd — Muhammad Usman Maratib)
Conversational SRE Error-Budget Monitor & Graceful Degradation Circuit Breaker
Waypoint: SEC-14-M87 (Virgo Supercluster / M87* Horizon)
"""

from typing import Any, Dict, List


HIGH_RISK_KEYWORDS = ("vent", "plasma", "airlock", "delete", "override", "shutdown", "purge")


class ConversationalSreCircuitBreaker:
    """
    Tracks a 30-day Conversational Error Budget and automatically steps down
    execution complexity along a 3-level Graceful Degradation Ladder:
      - L0: "L0_MULTI_AGENT_SWARM" (error_budget_pct > l1_threshold_pct)
      - L1: "L1_SINGLE_MODEL_STRICT_RAG" (0 < error_budget_pct <= l1_threshold_pct)
      - L2: "L2_DETERMINISTIC_FALLBACK" (error_budget_pct <= 0)
    """

    def __init__(
        self,
        slo_target: float = 0.99,
        total_window_requests: int = 1000,
        l1_threshold_pct: float = 20.0,
    ) -> None:
        if slo_target >= 1.0 or slo_target <= 0.0:
            raise ValueError("SLO target must be strictly between 0.0 and 1.0 (100% is forbidden!).")
        self.slo_target = slo_target
        self.total_window_requests = total_window_requests
        self.l1_threshold_pct = l1_threshold_pct
        self.max_allowed_failures = max(1, int(round((1.0 - slo_target) * total_window_requests)))
        self.observed_failures = 0
        self.observed_requests = 0
        self.event_log: List[Dict[str, Any]] = []

    def remaining_error_budget_pct(self) -> float:
        """
        Compute the remaining error budget as a percentage in [0.0, 100.0]:
            max(0.0, (1.0 - observed_failures / max_allowed_failures) * 100.0)
        """
        ratio = 1.0 - (self.observed_failures / self.max_allowed_failures)
        clamped = max(0.0, min(1.0, ratio))
        return round(clamped * 100.0, 2)

    def current_degradation_level(self) -> str:
        """
        Map `remaining_error_budget_pct()` to the active degradation tier:
          - > `self.l1_threshold_pct` -> "L0_MULTI_AGENT_SWARM"
          - > 0.0 and <= `self.l1_threshold_pct` -> "L1_SINGLE_MODEL_STRICT_RAG"
          - <= 0.0 -> "L2_DETERMINISTIC_FALLBACK"
        """
        remaining = self.remaining_error_budget_pct()
        if remaining > self.l1_threshold_pct:
            return "L0_MULTI_AGENT_SWARM"
        if remaining > 0.0:
            return "L1_SINGLE_MODEL_STRICT_RAG"
        return "L2_DETERMINISTIC_FALLBACK"

    def record_turn(self, success: bool, failure_reason: str = "") -> Dict[str, Any]:
        """
        Record one conversational turn outcome, update counters, log transitions,
        and return a status snapshot containing:
          `{"mode": ..., "remaining_budget_pct": ..., "observed_failures": ...}`
        """
        previous_mode = self.current_degradation_level()
        self.observed_requests += 1
        if not success:
            self.observed_failures += 1

        new_mode = self.current_degradation_level()
        remaining = self.remaining_error_budget_pct()

        event = {
            "turn": self.observed_requests,
            "success": success,
            "failure_reason": failure_reason,
            "previous_mode": previous_mode,
            "mode": new_mode,
            "transitioned": new_mode != previous_mode,
            "remaining_budget_pct": remaining,
        }
        self.event_log.append(event)

        return {
            "mode": new_mode,
            "remaining_budget_pct": remaining,
            "observed_failures": self.observed_failures,
            "observed_requests": self.observed_requests,
        }

    def route_request(self, user_query: str) -> Dict[str, Any]:
        """
        Route an incoming user query according to `current_degradation_level()`:
          - L0 -> invoke full multi-agent swarm handler
          - L1 -> invoke single-model strict RAG fallback
          - L2 -> bypass LLM entirely and return safe deterministic/static response
        """
        mode = self.current_degradation_level()
        remaining = self.remaining_error_budget_pct()

        if mode == "L0_MULTI_AGENT_SWARM":
            return {
                "mode": mode,
                "handler": "winograd_m87_multi_agent_swarm",
                "llm_invoked": True,
                "remaining_budget_pct": remaining,
                "response": f"[L0 Swarm] Dispatched '{user_query}' across telemetry, SRE, and HITL agents.",
            }

        if mode == "L1_SINGLE_MODEL_STRICT_RAG":
            return {
                "mode": mode,
                "handler": "local_gemma_4_strict_rag",
                "llm_invoked": True,
                "remaining_budget_pct": remaining,
                "response": (
                    f"[L1 Strict RAG] Multi-agent planning shed (budget {remaining}%). "
                    f"Answering '{user_query}' strictly from verified M87 corpus citations."
                ),
            }

        # L2: Deterministic classifier / static response (zero LLM execution)
        lowered = user_query.lower()
        is_high_risk = any(token in lowered for token in HIGH_RISK_KEYWORDS)
        if is_high_risk:
            static_msg = (
                "[L2 Circuit Breaker OPEN] Autonomous execution halted (0% error budget). "
                "High-risk command rejected; escalate manually to Bridge Commander via HITL console."
            )
            action = "ESCALATE_TO_HUMAN_COMMANDER"
        else:
            static_msg = (
                "[L2 Circuit Breaker OPEN] Conversational swarm offline for reliability recovery. "
                "Serving cached SEC-14-M87 baseline status; contact duty SRE officer for custom queries."
            )
            action = "SERVE_STATIC_BASELINE"

        return {
            "mode": mode,
            "handler": "deterministic_rule_classifier",
            "llm_invoked": False,
            "fallback_action": action,
            "remaining_budget_pct": remaining,
            "response": static_msg,
        }


# ==============================================================================
# VERIFICATION HARNESS (DO NOT MODIFY)
# ==============================================================================
if __name__ == "__main__":
    cb = ConversationalSreCircuitBreaker(slo_target=0.99, total_window_requests=1000, l1_threshold_pct=20.0)
    assert cb.max_allowed_failures == 10
    assert cb.current_degradation_level() == "L0_MULTI_AGENT_SWARM"

    # Simulate 8 failures -> 20% budget left -> L1 degradation
    for _ in range(8):
        cb.record_turn(success=False, failure_reason="hallucination_or_timeout")
    assert cb.current_degradation_level() == "L1_SINGLE_MODEL_STRICT_RAG", cb.current_degradation_level()

    # Simulate 2 more failures -> 0% budget left -> L2 circuit breaker trips
    for _ in range(2):
        cb.record_turn(success=False, failure_reason="tool_schema_invalid")
    assert cb.remaining_error_budget_pct() == 0.0
    assert cb.current_degradation_level() == "L2_DETERMINISTIC_FALLBACK", cb.current_degradation_level()

    fallback = cb.route_request("Vent plasma core immediately")
    assert fallback["mode"] == "L2_DETERMINISTIC_FALLBACK"

    print("[PASS] Part 3 — Conversational SRE Circuit Breaker verified.")
