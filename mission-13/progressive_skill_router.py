"""
Mission 13 — Part 3: Data & Payload Specialist (Squadron Winograd — Muhammad Usman Maratib)
Three-Tier Progressive Disclosure Skill Router & Collision Benchmark
Waypoint: SEC-13-M104 (Sombrero Galaxy / Messier 104)
"""

import re
from typing import Any, Dict, List, Set


def _tokenize(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def build_starship_skill_catalog() -> List[Dict[str, Any]]:
    """Construct a 60-skill Tier 1 catalog mirroring the USSE Noosphere library."""
    specialists = [
        {
            "name": "sombrero-astrometry",
            "description": "Compute Messier 104 globular cluster parallax distance modulus and heliocentric radial velocity.",
            "tags": ["m104", "sombrero", "parallax", "astrometry", "globular", "velocity"],
            "negative_triggers": ["mcp", "sql", "firewall", "jws"],
        },
        {
            "name": "a2a-card-signer",
            "description": "Canonicalize agent-card.json with RFC 8785 JCS and verify RFC 7515 JWS cryptographic signatures.",
            "tags": ["a2a", "agent-card", "jcs", "jws", "signature", "discovery"],
            "negative_triggers": ["parallax", "spectroscopy", "dockerfile"],
        },
        {
            "name": "skillscan-supply-audit",
            "description": "Audit third-party SKILL.md bundles and scripts for .env exfiltration, curl pipes, and prompt injections.",
            "tags": ["skillscan", "audit", "exfiltration", "quarantine", "injection", "security"],
            "negative_triggers": ["parallax", "commit", "plotting"],
        },
        {
            "name": "mcp-streamable-bridge",
            "description": "Configure stateless 2026-07-28 MCP Streamable HTTP tool servers, IAM scopes, and Model Armor.",
            "tags": ["mcp", "streamable", "jsonrpc", "iam", "bigquery", "tools"],
            "negative_triggers": ["a2a", "parallax", "skillscan"],
        },
        {
            "name": "ambiguous-cluster-helper",
            "description": "Compute M104 globular cluster parallax and velocity lookup helper.",
            "tags": ["m104", "globular", "cluster", "parallax", "velocity"],
            "negative_triggers": [],
        },
    ]

    # Populate 55 additional distinct shipboard skills to reach N = 60 total skills
    domains = [
        "propulsion", "cryogenics", "hydroponics", "optics", "gravimetrics",
        "neutrino", "shields", "navigation", "telemetry", "medbay", "comms",
    ]
    filler: List[Dict[str, Any]] = []
    idx = 1
    for dom in domains:
        for sub in range(1, 6):
            filler.append(
                {
                    "name": f"{dom}-protocol-{sub:02d}",
                    "description": f"Specialized {dom} subsystem maintenance checklist module {sub:02d} for deck {idx}.",
                    "tags": [dom, f"{dom}{sub}", f"deck{idx}"],
                    "negative_triggers": ["m104", "a2a", "skillscan", "mcp"],
                }
            )
            idx += 1

    return specialists + filler


class ProgressiveSkillRouter:
    """Three-Tier Progressive Disclosure router with collision detection & token accounting."""

    def __init__(
        self,
        catalog: List[Dict[str, Any]],
        meta_tokens: int = 48,
        body_tokens: int = 2400,
        resource_tokens: int = 1800,
    ) -> None:
        self.catalog = catalog
        self.meta_tokens = meta_tokens
        self.body_tokens = body_tokens
        self.resource_tokens = resource_tokens

    def _score_skill(self, q_tokens: Set[str], skill: Dict[str, Any]) -> float:
        raw_tags = skill.get("tags", [])
        raw_negs = skill.get("negative_triggers", [])
        pos_tokens = (
            _tokenize(f"{skill.get('name', '')} {skill.get('description', '')}")
            | {tag.lower() for tag in raw_tags}
            | _tokenize(" ".join(raw_tags))
        )
        neg_tokens = {neg.lower() for neg in raw_negs} | _tokenize(" ".join(raw_negs))

        hits = len(q_tokens & pos_tokens)
        penalties = len(q_tokens & neg_tokens)
        denom = max(len(q_tokens), 1)
        return round(max(0.0, (hits - 0.5 * penalties) / denom), 6)

    def route_query(
        self,
        query: str,
        top_k: int = 2,
        min_score: float = 0.2,
        collision_margin: float = 0.15,
    ) -> Dict[str, Any]:
        """
        Score every skill in `self.catalog` using ONLY Tier 1 metadata (`name`, `description`, `tags`, `negative_triggers`).
        """
        q_tokens = _tokenize(query)
        ranked = [
            {"name": skill["name"], "score": self._score_skill(q_tokens, skill)}
            for skill in self.catalog
        ]
        ranked.sort(key=lambda item: (item["score"], item["name"]), reverse=True)

        eligible = [item for item in ranked if item["score"] >= min_score]
        selected = eligible[:top_k]

        collision_detected = False
        if selected and len(eligible) > len(selected):
            runner_up = eligible[len(selected)]
            if (selected[-1]["score"] - runner_up["score"]) <= collision_margin:
                collision_detected = True

        if not collision_detected and len(selected) >= 2:
            if abs(selected[0]["score"] - selected[1]["score"]) <= collision_margin:
                collision_detected = True

        return {
            "selected": selected,
            "collision_detected": collision_detected,
            "top_scores": ranked[: max(top_k + 3, 5)],
        }

    def calculate_three_tier_savings(
        self,
        activated_count: int,
        script_out_of_context: bool = True,
        stdout_tokens: int = 120,
    ) -> Dict[str, Any]:
        """
        Quantify Eager Monolithic vs. Three-Tier Progressive Disclosure token cost.
        """
        n_skills = len(self.catalog)
        eager_tokens = n_skills * (self.meta_tokens + self.body_tokens + self.resource_tokens)
        tier1_tokens = n_skills * self.meta_tokens
        tier2_tokens = activated_count * self.body_tokens
        tier3_tokens = activated_count * (stdout_tokens if script_out_of_context else self.resource_tokens)
        progressive_tokens = tier1_tokens + tier2_tokens + tier3_tokens
        tokens_saved = eager_tokens - progressive_tokens
        savings_percent = round((tokens_saved / max(eager_tokens, 1)) * 100.0, 2)
        compression_multiplier = round(eager_tokens / max(progressive_tokens, 1), 2)

        return {
            "eager_tokens": eager_tokens,
            "tier1_tokens": tier1_tokens,
            "tier2_tokens": tier2_tokens,
            "tier3_tokens": tier3_tokens,
            "progressive_tokens": progressive_tokens,
            "tokens_saved": tokens_saved,
            "savings_percent": savings_percent,
            "compression_multiplier": compression_multiplier,
        }

    def evaluate_benchmark(self, eval_cases: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Evaluate macro Precision, macro Recall, and Collision Rate across `eval_cases`.
        """
        if not eval_cases:
            return {"precision": 0.0, "recall": 0.0, "collision_rate": 0.0}

        precisions: List[float] = []
        recalls: List[float] = []
        collisions = 0

        for case in eval_cases:
            expected: Set[str] = set(case["expected"])
            res = self.route_query(case["query"], top_k=case.get("top_k", 1))
            predicted = {item["name"] for item in res["selected"]}

            p_i = (len(predicted & expected) / len(predicted)) if predicted else 0.0
            r_i = (len(predicted & expected) / len(expected)) if expected else 0.0
            precisions.append(p_i)
            recalls.append(r_i)
            if res["collision_detected"]:
                collisions += 1

        total = len(eval_cases)
        return {
            "precision": round(sum(precisions) / total, 4),
            "recall": round(sum(recalls) / total, 4),
            "collision_rate": round(collisions / total, 4),
        }


# ==============================================================================
# VERIFICATION HARNESS (DO NOT MODIFY)
# ==============================================================================
if __name__ == "__main__":
    catalog = build_starship_skill_catalog()
    assert len(catalog) == 60, "Catalog must contain 60 skills"
    router = ProgressiveSkillRouter(catalog)

    # 1. Exact Three-Tier Token Economics Check (k = 2, out-of-context scripts)
    econ = router.calculate_three_tier_savings(activated_count=2, script_out_of_context=True, stdout_tokens=120)
    assert econ["eager_tokens"] == 254880, f"Unexpected eager tokens: {econ}"
    assert econ["progressive_tokens"] == 7920, f"Unexpected 3-tier tokens: {econ}"
    assert econ["savings_percent"] == 96.89, f"Unexpected savings %: {econ}"
    assert econ["compression_multiplier"] == 32.18, f"Unexpected compression: {econ}"

    # 2. Skill Collision Detection Check (sombrero-astrometry vs ambiguous-cluster-helper)
    col_res = router.route_query("Compute M104 globular cluster parallax and radial velocity", top_k=1)
    assert col_res["selected"][0]["name"] == "sombrero-astrometry", "Expected sombrero-astrometry as top match"
    assert col_res["collision_detected"] is True, "Must flag collision with ambiguous-cluster-helper"

    # 3. Clean Routing Precision & Recall Benchmark
    benchmark = [
        {"query": "Canonicalize agent-card.json with RFC 8785 JCS and verify JWS signature", "expected": {"a2a-card-signer"}, "top_k": 1},
        {"query": "Audit third-party SKILL.md for .env exfiltration and prompt injection", "expected": {"skillscan-supply-audit"}, "top_k": 1},
        {"query": "Configure stateless 2026-07-28 MCP Streamable HTTP IAM tool servers", "expected": {"mcp-streamable-bridge"}, "top_k": 1},
        {"query": "Run propulsion subsystem maintenance checklist module 03 on deck 3", "expected": {"propulsion-protocol-03"}, "top_k": 1},
    ]
    metrics = router.evaluate_benchmark(benchmark)
    assert metrics["precision"] >= 0.95 and metrics["recall"] >= 0.95, f"Routing benchmark too low: {metrics}"

    print(
        f"[PASS] Data: 3-Tier Progressive Router Confirmed "
        f"(254,880 -> 7,920 tok | {econ['savings_percent']}% saved | {econ['compression_multiplier']}x | P={metrics['precision']})."
    )
