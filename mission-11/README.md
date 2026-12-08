# Mission 11 — Harbor Convoy Swarm: Topologies, Handoff Contracts & Deadlock Defense

**Squadron Winograd** · Conversational AI (WS 2026/27) · Week 11: Multi-Agent Systems & Framework Topologies

## Modules

| Part | Station | File | What it does |
| :-- | :-- | :-- | :-- |
| 1 | Systems Architect | `swarm_state_graph_architect.py` | State graph with channel reducers, parallel fan-out/gather, step budget, Amdahl speedup |
| 2 | Protocol Officer | `handoff_contract_protocol.py` | Least-context handoff envelopes, PEER_TRANSFER vs SUBROUTINE_TOOL, output contracts, hop guard |
| 3 | Data Specialist | `blackboard_debate_consensus.py` | Versioned blackboard (OCC + ACL), Condorcet jury, log-odds quorum, echo-chamber flag |
| 4 | Security Sentinel | `deadlock_byzantine_sentinel.py` | Iterative 3-color DFS deadlock detector, pre-emption arbiter, MAD Byzantine firewall |
| 5 | Live showcase | `andromeda_crew/agent.py` | Google ADK 2.0 agent for `adk web` (Track A), with a deterministic `@node` dock gate |

## Run

```bash
pip install -r requirements.txt
python -I swarm_state_graph_architect.py
python -I handoff_contract_protocol.py
python -I blackboard_debate_consensus.py
python -I deadlock_byzantine_sentinel.py
python -m pytest tests -q
```

Each harness ends with a `[PASS]` line. The test suite checks the same behaviour in 14 tests.

## Live showcase (Track A)

1. Copy `.env.example` to `.env` and set `GOOGLE_API_KEY` (git-ignored).
2. From this folder run `python -m google.adk.cli web --port 8000 .`
3. Open `http://localhost:8000`, select `andromeda_crew`, and send a convoy planning request.
4. The screenshot in `trace_screenshot.jpg` shows the Events trace for one run.

The agents use the lite model `gemini-flash-lite-latest`.
