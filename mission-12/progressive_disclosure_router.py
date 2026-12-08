"""
Squadron Winograd — Mission 12, Part 3 (Data & Payload Specialist)
Deliverable: progressive_disclosure_router.py

Two-stage tool discovery. Stage 1 keeps only a small index in context (tool name and domain).
Stage 2 hydrates full schemas for the top-k matches. Savings are measured against loading every
schema eagerly.
"""
from __future__ import annotations

import re
from typing import Dict, List, Set


def _terms(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class ProgressiveDisclosureRouter:
    def __init__(self, full_registry: Dict[str, dict], tokens_per_schema: int = 180):
        self.registry = full_registry
        self.tokens_per_schema = tokens_per_schema

    def search_tools(self, query: str, top_k: int = 3) -> List[dict]:
        wanted = _terms(query)
        if not wanted:
            return []

        # Stage 1: cheap index over name and domain.
        index_hits = {}
        for name, schema in self.registry.items():
            index_hits[name] = len(wanted & (_terms(name) | _terms(str(schema.get("domain", "")))))

        # Stage 2: rank the candidates by full description overlap, weighting index hits.
        ranked = []
        for name, schema in self.registry.items():
            full = _terms(name) | _terms(str(schema.get("domain", ""))) | _terms(str(schema.get("description", "")))
            score = 2 * index_hits[name] + len(wanted & full)
            if score:
                ranked.append((-score, name))
        ranked.sort()
        return [{name: self.registry[name]} for _, name in ranked[:top_k]]

    def calculate_token_savings(self, hydrated_tools: List[dict], index_overhead_tokens: int = 120) -> dict:
        total = len(self.registry)
        eager = total * self.tokens_per_schema
        progressive = index_overhead_tokens + len(hydrated_tools) * self.tokens_per_schema
        saved = max(0, eager - progressive)
        return {
            "total_registry_tools": total,
            "hydrated_tools": len(hydrated_tools),
            "eager_tokens": eager,
            "progressive_tokens": progressive,
            "tokens_saved": saved,
            "savings_percent": round(saved / max(eager, 1) * 100.0, 2),
            "compression_multiplier": round(eager / max(progressive, 1), 2),
        }


def build_observatory_registry() -> Dict[str, dict]:
    """50 tools across five observatory domains."""
    domains = ["photometry", "navigation", "power", "cryogenics", "uplink"]
    registry: Dict[str, dict] = {}
    for i in range(50):
        domain = domains[i % len(domains)]
        registry[f"{domain}_unit_{i:02d}"] = {
            "domain": domain,
            "description": f"Run {domain.replace('_', ' ')} check number {i} on the Kepler array.",
            "inputSchema": {"type": "object", "properties": {"target": {"type": "string"}}},
        }
    return registry


if __name__ == "__main__":
    registry = build_observatory_registry()
    router = ProgressiveDisclosureRouter(registry, tokens_per_schema=180)
    hits = router.search_tools("photometry check on the Kepler array", top_k=3)
    report = router.calculate_token_savings(hits)

    assert len(hits) == 3 and all("photometry" in next(iter(h)) for h in hits)
    assert report["eager_tokens"] == 9000 and report["progressive_tokens"] == 660
    assert report["savings_percent"] == 92.67 and report["compression_multiplier"] == 13.64
    print(f"[PASS] Data: progressive disclosure {report['eager_tokens']} -> "
          f"{report['progressive_tokens']} tokens ({report['savings_percent']}%, "
          f"{report['compression_multiplier']}x).")
