"""
Mission 14 — Part 1: Systems Architect (Squadron Winograd — Hassaan Ahmad Khawaja)
Open Agent Spec Portability Validator & Cross-Framework Adapter Skeleton
Waypoint: SEC-14-M87 (Virgo Supercluster / M87* Horizon)
"""

from pathlib import Path
from typing import Any, Dict, List

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


SUPPORTED_TARGETS = ("LangGraph", "Google ADK 2.0", "CrewAI")
VALID_RISK_TIERS = {"LOW_READONLY", "MEDIUM_MUTATION", "HIGH_IRREVERSIBLE"}


def load_spec(spec_path: Path) -> Dict[str, Any]:
    """
    Load the declarative Open Agent Spec YAML file into a Python dictionary.
    """
    path = Path(spec_path)
    if not path.exists():
        raise FileNotFoundError(f"Open Agent Spec file not found: {path}")

    raw_text = path.read_text(encoding="utf-8")
    if yaml is None:
        raise RuntimeError("PyYAML is required to parse open_agent_spec.yaml (install pyyaml>=6.0).")

    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError("Open Agent Spec root document must be a YAML mapping.")
    return data


def validate_spec(spec: Dict[str, Any]) -> List[str]:
    """
    Validate structural portability invariants on the Open Agent Spec IR.

    Requirements checked:
    1. At least 2 agents defined under `spec["agents"]`.
    2. At least 3 tools defined under `spec["tools"]`, each with a valid `risk_tier`.
    3. Every tool referenced by an agent exists in `spec["tools"]`, and every `llm_config` exists.
    4. `spec["flow"]["entry_point"]` exists in `agents` and `data_flow_edges` is non-empty.
    """
    errors: List[str] = []

    agents = spec.get("agents")
    tools = spec.get("tools")
    llm_configs = spec.get("llm_configs") or {}
    flow = spec.get("flow") or {}

    if not isinstance(tools, list) or len(tools) < 3:
        errors.append("Spec must define at least 3 tools under 'tools'.")
        tool_ids = set()
    else:
        tool_ids = set()
        for idx, tool in enumerate(tools):
            tid = tool.get("id")
            tier = tool.get("risk_tier")
            if not isinstance(tid, str) or not tid.strip():
                errors.append(f"Tool at index {idx} is missing a valid 'id'.")
            elif tid in tool_ids:
                errors.append(f"Duplicate tool id detected: {tid!r}.")
            else:
                tool_ids.add(tid)
            if tier not in VALID_RISK_TIERS:
                errors.append(f"Tool {tid!r} has invalid risk_tier {tier!r}.")

    if not isinstance(agents, list) or len(agents) < 2:
        errors.append("Spec must define at least 2 agents under 'agents'.")
        agent_ids = set()
    else:
        agent_ids = set()
        for idx, agent in enumerate(agents):
            aid = agent.get("id")
            if not isinstance(aid, str) or not aid.strip() or aid.startswith("TODO_"):
                errors.append(f"Agent at index {idx} has missing or placeholder 'id': {aid!r}.")
            elif aid in agent_ids:
                errors.append(f"Duplicate agent id detected: {aid!r}.")
            else:
                agent_ids.add(aid)

            cfg_name = agent.get("llm_config")
            if llm_configs and cfg_name not in llm_configs:
                errors.append(f"Agent {aid!r} references unknown llm_config {cfg_name!r}.")

            for ref_tool in agent.get("tools", []):
                if ref_tool not in tool_ids:
                    errors.append(f"Agent {aid!r} references undefined tool {ref_tool!r}.")

    entry_point = flow.get("entry_point")
    if not isinstance(entry_point, str) or entry_point not in agent_ids:
        errors.append(f"Flow entry_point {entry_point!r} does not match any defined agent id.")

    edges = flow.get("data_flow_edges")
    if not isinstance(edges, list) or len(edges) == 0:
        errors.append("Flow 'data_flow_edges' must be a non-empty list of routing edges.")
    else:
        for idx, edge in enumerate(edges):
            if not isinstance(edge, dict) or not edge.get("from") or not edge.get("to"):
                errors.append(f"Edge at index {idx} must include both 'from' and 'to' keys.")

    return errors


def _emit_langgraph(spec: Dict[str, Any]) -> str:
    meta = spec.get("metadata", {})
    tools = {t["id"]: t for t in spec.get("tools", [])}
    agents = spec.get("agents", [])
    flow = spec.get("flow", {})
    llm_configs = spec.get("llm_configs", {})

    lines = [
        f"# Auto-compiled LangGraph skeleton from Open Agent Spec ({meta.get('name', 'unnamed')})",
        "from langgraph.graph import StateGraph, END",
        "from hitl_prime_directive import HitlPrimeDirectiveGate",
        "from circuit_breaker import ConversationalSreCircuitBreaker",
        "",
        "TOOL_REGISTRY = {",
    ]
    for tid, tool in tools.items():
        lines.append(
            f"    {tid!r}: {{'protocol': {tool.get('protocol')!r}, 'risk_tier': {tool.get('risk_tier')!r}}},"
        )
    lines.append("}")
    lines.append("")

    for agent in agents:
        aid = agent["id"]
        model = llm_configs.get(agent.get("llm_config", ""), {}).get("model", "unknown")
        lines.extend(
            [
                f"def node_{aid}(state: dict) -> dict:",
                f"    \"\"\"Role: {agent.get('role', '')} | Model: {model}\"\"\"",
                f"    allowed_tools = {agent.get('tools', [])!r}",
                "    return {**state, 'last_node': " + repr(aid) + ", 'tools': allowed_tools}",
                "",
            ]
        )

    lines.extend(
        [
            "def build_compiled_graph(hitl_gate: HitlPrimeDirectiveGate, breaker: ConversationalSreCircuitBreaker):",
            "    graph = StateGraph(dict)",
        ]
    )
    for agent in agents:
        aid = agent["id"]
        lines.append(f"    graph.add_node({aid!r}, node_{aid})")
    lines.append(f"    graph.set_entry_point({flow.get('entry_point')!r})")

    for edge in flow.get("data_flow_edges", []):
        cond = edge.get("condition", "always")
        lines.append(
            f"    # Edge: {edge['from']} -> {edge['to']} [condition: {cond}]"
        )
        if edge["to"] in {a["id"] for a in agents}:
            lines.append(f"    graph.add_edge({edge['from']!r}, {edge['to']!r})")
        else:
            lines.append(f"    graph.add_edge({edge['from']!r}, END)  # delegates to {edge['to']}")

    lines.append("    return graph.compile()")
    return "\n".join(lines)


def _emit_adk(spec: Dict[str, Any]) -> str:
    meta = spec.get("metadata", {})
    agents = spec.get("agents", [])
    llm_configs = spec.get("llm_configs", {})
    flow = spec.get("flow", {})

    lines = [
        f"# Auto-compiled Google ADK 2.0 skeleton from Open Agent Spec ({meta.get('name', 'unnamed')})",
        "from google.adk.agents import LlmAgent, SequentialAgent",
        "",
    ]
    for agent in agents:
        aid = agent["id"]
        model = llm_configs.get(agent.get("llm_config", ""), {}).get("model", "gemini-3.8-flash")
        lines.extend(
            [
                f"{aid} = LlmAgent(",
                f"    name={aid!r},",
                f"    model={model!r},",
                f"    instruction={agent.get('system_prompt', '')!r},",
                f"    tools={agent.get('tools', [])!r},",
                ")",
                "",
            ]
        )

    agent_vars = ", ".join(a["id"] for a in agents)
    lines.extend(
        [
            f"root_agent = SequentialAgent(",
            f"    name={meta.get('name', 'winograd_capstone')!r},",
            f"    sub_agents=[{agent_vars}],  # entry: {flow.get('entry_point')}",
            ")",
        ]
    )
    return "\n".join(lines)


def _emit_crewai(spec: Dict[str, Any]) -> str:
    meta = spec.get("metadata", {})
    agents = spec.get("agents", [])
    llm_configs = spec.get("llm_configs", {})

    lines = [
        f"# Auto-compiled CrewAI skeleton from Open Agent Spec ({meta.get('name', 'unnamed')})",
        "from crewai import Agent, Crew, Process",
        "",
    ]
    for agent in agents:
        aid = agent["id"]
        model = llm_configs.get(agent.get("llm_config", ""), {}).get("model", "gpt-6.2-astra")
        lines.extend(
            [
                f"{aid} = Agent(",
                f"    role={agent.get('role', aid)!r},",
                f"    goal={agent.get('system_prompt', '')!r},",
                f"    llm={model!r},",
                f"    tools={agent.get('tools', [])!r},",
                ")",
                "",
            ]
        )

    agent_vars = ", ".join(a["id"] for a in agents)
    lines.extend(
        [
            "crew = Crew(",
            f"    agents=[{agent_vars}],",
            "    process=Process.hierarchical,",
            ")",
        ]
    )
    return "\n".join(lines)


def compile_to_framework(spec: Dict[str, Any], target: str = "LangGraph") -> str:
    """
    Compile the framework-agnostic IR into a target framework skeleton.
    """
    if target not in SUPPORTED_TARGETS:
        raise ValueError(f"Unsupported target framework {target!r}. Expected one of {SUPPORTED_TARGETS}.")

    errors = validate_spec(spec)
    if errors:
        raise ValueError(f"Cannot compile invalid Open Agent Spec: {'; '.join(errors)}")

    if target == "LangGraph":
        return _emit_langgraph(spec)
    if target == "Google ADK 2.0":
        return _emit_adk(spec)
    return _emit_crewai(spec)


# ==============================================================================
# VERIFICATION HARNESS (DO NOT MODIFY)
# ==============================================================================
if __name__ == "__main__":
    spec_file = Path(__file__).parent / "open_agent_spec.yaml"
    spec_data = load_spec(spec_file)
    errors = validate_spec(spec_data)
    assert not errors, f"Open Agent Spec validation failed: {errors}"

    compiled = compile_to_framework(spec_data, target="LangGraph")
    assert isinstance(compiled, str) and len(compiled.strip()) > 40, "Compiled output too short"

    print("=== Compiled Open Agent Spec Skeleton (LangGraph) ===")
    print(compiled)
    print("\n[PASS] Part 1 — Open Agent Spec Portability Adapter verified.")
