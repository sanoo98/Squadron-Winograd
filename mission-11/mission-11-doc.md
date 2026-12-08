# Mission 11 Squadron Documentation (`mission-11-doc.md`)

**Course:** Conversational AI (WS 2026/27), Week 11: Multi-Agent Systems & Framework Topologies  
**Squadron:** Winograd  
**Scenario:** Harbor convoy transfer through a two-lane channel (LANE-N and LANE-S), with a dock-berth conflict and a tidal window  
**Repository:** local only (Squadron Winograd has no GitHub repo; deliverables are in folder `mission-11/`)
**Live Showcase Track:** Track A, Google ADK 2.0 (`adk web`), agent `andromeda_crew`  
**Submission Date:** 2026-12-08

---

## 1. Squadron Roster & Station Sign-Off Table

| Station Role | Cadet Full Name | Deliverable File | Verification Status |
| :--- | :--- | :--- | :--- |
| **Systems Architect** | Hassaan Ahmad Khawaja | `swarm_state_graph_architect.py` | `PASS` (harness and tests) |
| **Communications & Protocol Officer** | Muhammad Usman Maratib | `handoff_contract_protocol.py` | `PASS` (harness and tests) |
| **Data & Payload Specialist** | Muhammad Usman Maratib | `blackboard_debate_consensus.py` | `PASS` (harness and tests) |
| **Security & Ethics Sentinel** | Muhammad Qasim Siddiqui | `deadlock_byzantine_sentinel.py` | `PASS` (harness and tests) |

> The officer names come from the Winograd handoff notes (Mission 1 mapping). The role order can change per mission, so confirm them against the official Mission 11 role order in `ps11.pdf`.

---

## 2. Architecture

```text
   +--------------------------------------------------------------+
   |  Dispatch request (harbor convoy, LANE-N / LANE-S)           |
   +------------------------------+-------------------------------+
                                  |
                                  v
   +--------------------------------------------------------------+
   | Part 4  WaitForGraphMonitor  (3-color DFS, pre-dispatch)     |
   |   GRAY back-edge -> SupervisorDeadlockArbiter pre-empts edge |
   +--------------+-----------------------------------+-----------+
                  | acyclic                           | cycle broken
                  v                                   |
   +------------------------------+                   |
   | Part 2  ContextScopingGate   |<------------------+
   |   whitelist projection        |
   |   SUBROUTINE pushes stack     |
   +--------------+---------------+
                  |
                  v
   +--------------------------------------------------------------+
   | Part 1  SwarmStateGraph  (fan-out lanes -> gather)           |
   |   APPEND_LIST | SUM_NUMERIC | MAX_CONFIDENCE | OVERWRITE      |
   +------------------------------+-------------------------------+
                                  |
                                  v
   +--------------------------------------------------------------+
   | Part 3  VersionedBlackboard (OCC) + log-odds quorum          |
   |   rho >= 0.50 -> echo-chamber warning                        |
   +--------------------------------------------------------------+
```

```mermaid
graph TD
    Req["Dispatch request"] --> Gate["Part 4: 3-color DFS monitor"]
    Gate -->|"cycle"| Arb["Arbiter pre-empts lowest-priority wait"]
    Arb --> Scope["Part 2: least-context handoff"]
    Gate -->|"acyclic"| Scope
    Scope --> Graph["Part 1: state graph, lane fan-out"]
    Graph --> Board["Part 3: OCC blackboard and quorum"]
    Board -->|"rho >= 0.5"| Warn["ECHO_CHAMBER warning"]
    Board -->|"quorum"| Plan["Verified convoy plan"]
```

**Summary:** Typed reducers make parallel lane results merge without loss, which a shared chat cannot guarantee. Least-context envelopes keep each specialist's prompt small. The Condorcet and log-odds quorum only helps when the voters are diverse, so the echo-chamber check runs alongside it. The DFS monitor and arbiter remove circular waits before a dispatch starts.

---

## 3. Station Experimental Reports

### Section A — Systems Architect (`swarm_state_graph_architect.py`)
- Run: 5 transitions, 920 tokens, `T_seq = 990.0 ms`, `T_crit = 520.0 ms`, speedup `S = 1.9038x`.
- Channels after the fan-out gather: `convoy_log` = 3 items, `fuel_units` = 725 (SUM), `best_lane` = `(0.94, "B")` (MAX_CONFIDENCE), `route = "harbor-7 via B"` (OVERWRITE).

| Channel | Mode | Concurrent writes | Result |
| :--- | :--- | :--- | :--- |
| `convoy_log` | APPEND_LIST | 3 lane messages | 3 items, none lost |
| `fuel_units` | SUM_NUMERIC | 300 + 275 + 150 | 725 |
| `best_lane` | MAX_CONFIDENCE | (0.81, A), (0.94, B), (0.67, C) | (0.94, B) |

### Section B — Protocol Officer (`handoff_contract_protocol.py`)
- Subroutine handoff to `RouteSpecialist`: whitelist `harbor_id`, `lane_manifest`. Projected payload reduction `eta = 0.9769` (97.69%). Return stack `["Dispatcher"]` while the specialist runs, then restored by `finish()`.
- Peer transfer to `SafetyCritic`: active agent moves, return stack stays empty.
- Hop guard: `W-LOOP-99` at hop 6 with limit 5 raises `HOP_LIMIT_EXCEEDED`.
- Output contract: a reply missing `eta_min` raises `CONTRACT_VIOLATION`.

### Section C — Data Specialist (`blackboard_debate_consensus.py`)
- OCC: a stale write (expected v0, store v1) raises `CONCURRENCY_CONFLICT`. An unauthorized role raises a `PermissionError` from the namespace ACL.
- Condorcet: `P(3, 0.70) = 0.784`, `P(7, 0.70) = 0.873964`.
- Quorum with one calibrated voter against two correlated clones (`rho = 0.82`): unweighted `-1` (wrong), log-odds weighted `+1` (margin `2.0794`), echo-chamber `True`, 1 sycophantic flip.

### Section D — Security Sentinel (`deadlock_byzantine_sentinel.py`)
- Diamond DAG (`R -> {A, B} -> M`): no cycle reported.
- Circular wait `Navigator -> Checker -> Packer -> Navigator`: cycle found, lowest-priority edge `Packer -> Navigator` pre-empted, cycle after pre-emption is empty.
- Sonar readings with one spoofer at `800.0`: spoofer quarantined by MAD z-score, four clean readings kept. Budget breaker trips at 11,000 tokens against a 10,000 budget.

### Section E — Part 5 Live Showcase (Track A, `adk web`)
- Agent: `HarborCoordinator` with `RouteSpecialist` and `RiskCritic` as AgentTools, plus the `@node` dock gate and bounded review loop. Model: `gemini-flash-lite-latest`.
- Query: a convoy transfer through LANE-N and LANE-S with lane choice, ETA and draft load.
- Observed events: `RouteSpecialist` drafted the plan (event 2-3), `RiskCritic` reviewed it (event 4-5), and the coordinator returned `STATUS: REJECTED / HOLD` (event 6). The critic flagged swell limits on LANE-S, a tidal clash with the ETA, and a berth clash, and asked for a 2-hour ETA shift and a berth change.

![Live Multi-Agent Studio Execution Trace](./trace_screenshot.jpg)

---

## 4. End-to-End Verification Output

```text
$ python -I swarm_state_graph_architect.py
[Run] steps=5 tokens=920 T_seq=990.0ms T_crit=520.0ms speedup=1.9038x
[Channels] log_items=3 fuel=725 best_lane=(0.94, 'B') route='harbor-7 via B'
[PASS] Part 1 Architect: state graph, reducers and Amdahl speedup verified.

$ python -I handoff_contract_protocol.py
[Subroutine] active=RouteSpecialist stack=['Dispatcher'] eta=0.9769
[Hop guard] HOP_LIMIT_EXCEEDED: W-LOOP-99 reached hop 6 (limit 5)
[Contract] CONTRACT_VIOLATION: RouteSpecialist omitted ['eta_min']
[PASS] Part 2 Protocol: least-context envelopes, return stack and hop guard verified.

$ python -I blackboard_debate_consensus.py
[OCC] CONCURRENCY_CONFLICT: 'cargo/manifest' expected v0 but store is v1
[ACL] ACL: role 'guest' may not write 'cargo/manifest'
[Condorcet] P(3, 0.70)=0.784 P(7, 0.70)=0.873964
[Quorum] majority=-1 weighted=1 score=2.0794 echo=True flips=1
[PASS] Part 3 Data: versioned blackboard, Condorcet and log-odds quorum verified.

$ python -I deadlock_byzantine_sentinel.py
[DAG] diamond merge accepted without a false alarm
[Deadlock] cycle=['Checker', 'Packer', 'Navigator', 'Checker'] preempted=Packer->Navigator after=[]
[Firewall] clean=['Sonar_1', 'Sonar_2', 'Sonar_3', 'Sonar_4'] quarantined=['Spoofer']
[PASS] Part 4 Security: 3-color DFS, deadlock arbiter and Byzantine firewall verified.

$ python -m pytest tests -q
14 passed in 0.03s
```

---

## 5. Seminar Reflection

1. **Why typed reducers beat a shared chat.** In a group chat every agent reads every message, so the context grows with each turn and a single wrong claim spreads. Reducers and least-context envelopes keep each agent's inputs small and explicit. Our tests show that the projected handoff kept 97.69% less payload, and that concurrent lane writes merged without loss.
2. **Why more similar agents do not fix a wrong answer.** Agents from one model share blind spots (high rho). In our quorum case two correlated clones outvoted one calibrated specialist, and one clone flipped only to match the crowd. Weighting by log-odds and watching the correlation are what recovered the correct verdict. Diversity of models and tools matters more than the number of voters.
3. **Deadlocks in delegation chains.** A cycle of waits (A waits on B, B on C, C on A) stops a dispatch silently. A 3-color DFS finds the cycle in linear time, and pre-empting the lowest-priority wait breaks it deterministically. The check runs before dispatch, not after the team is blocked.

---

## How to convert this document

1. Export `mission-11-doc.md` to `mission-11-doc.pdf` (pandoc with the typst engine, or VS Code Markdown PDF).
2. Upload the PDF to the Moodle drop-box.
3. Submit the local folder as the course requires (no GitHub link: Winograd is local-only).
