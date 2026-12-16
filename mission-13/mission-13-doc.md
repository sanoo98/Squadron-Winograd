# Mission 13 Squadron Documentation (`mission-13-doc.md`)

**Course:** Conversational AI (WS 2026/27) — Week 13: Inter-Agent Interoperability & The Agent Skills Open Standard  
**Sector Waypoint:** `SEC-13-M104` (Sombrero Galaxy — `Messier 104` / `NGC 4594`, `31.0 Million ly` from Sol)  
**AURA Subsystem:** Subsystem 13 — Federated Discovery Registry & Skill Exchange Relay (`85.2%` -> `92.3%` Consciousness Integrity)  
**Squadron Name:** Squadron Winograd  
**Repository:** local only (Squadron Winograd has no public GitHub repo; deliverables reside in `mission-13/`)  
**Due Date (Portal):** `2027-01-18`  
**Submission Date:** `2026-12-16`

---

## 1. Squadron Roster & Station Sign-Off Table

| Station Role | Cadet Full Name | Deliverable File(s) | Status |
| :--------------- | :--------------------- | :----------------------------------------- | :----- |
| **Systems Architect** | Hassaan Ahmad Khawaja | `skill_package_loader.py` + `skills/` | `PASS` |
| **Protocol Officer** | Muhammad Usman Maratib | `a2a_card_and_task_hub.py` | `PASS` |
| **Data Specialist** | Muhammad Usman Maratib | `progressive_skill_router.py` | `PASS` |
| **Security Sentinel** | Muhammad Qasim Siddiqui | `skillscan_interop_sentinel.py` | `PASS` |

---

## 2. Integrated A2A + `SKILL.md` + SkillScan Architecture

### 2.1 System Architecture (Universal PDF Compatible)

```text
          +------------------------------------------------------------+
          |   AURA Client Agent (SEC-13-M104 Sombrero Federation)      |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 2: A2AFederatedHub (/.well-known/agent-card.json)     |
          |   RFC 8785 JCS + HMAC-SHA256 JWS + Stateful Task FSM       |
          |   + Caller-Bound contextId Guard (A2ABreak Defense)        |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 3: ProgressiveSkillRouter (60-Skill Tier 1 Catalog)   |
          |   48 tok/skill Startup + Collision Guard (96.89% Savings)  |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 4: SkillScanInteropSentinel (Ship Anomaly 13 Defense) |
          |   G1 Static/Scripts + G2 Semantic + G3 Scope + G4 JWS Gate |
          +--------------+------------------------------+--------------+
                         |                              |
                  PASS Certificate                 Any Violation
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | Part 1: AgentSkillLoader     |   | QUARANTINED +           |
          | Tier 1/2/3 Path-Safe Loader  |   | Signed UTC Audit Log    |
          | (sombrero-astrometry/SKILL)  |   +-------------------------+
          +------------------------------+
```

**Architectural Summary:**
Squadron Winograd's Subsystem 13 separates horizontal peer discovery (A2A v1.0) from Week 12's vertical tool connectivity (MCP) so heterogeneous research pods in Messier 104 collaborate through Opaque Execution, signed Agent Cards, and stateful Task Lifecycles without exposing internal prompts or MCP secrets. Three-Tier Progressive Disclosure replaces monolithic upfront prompt injection (`254,880` tokens across 60 skills) with a compact 48-token-per-skill Tier 1 catalog, hydrating full Markdown bodies (Tier 2) and out-of-context script stdout (Tier 3) only for selected skills. Before any external skill package is loaded, `SkillScanInteropSentinel` runs four sequential quarantine gates (`G1` static/script exfiltration, `G2` semantic prompt-injection & consent-carryover, `G3` least-privilege `allowed-tools` scoping, and `G4` JWS card attestation) and records deterministic SHA-256 certificates in a UTC audit ledger.

---

## 3. Station-by-Station Experimental Reports

### Section A — Systems Architect (`skill_package_loader.py`)
- **Validated Skill Package:** `skills/sombrero-astrometry/SKILL.md` (`name: sombrero-astrometry`, `license: MIT`, nested `metadata:` block, `allowed-tools: Read Bash(python:scripts/parallax_calc.py)`).
- **YAML Frontmatter Constraints Verified:** Strict regex `^[a-z0-9]+(-[a-z0-9]+)*$`, exact match against directory name, `1..64` name length, `description <= 1024`, `compatibility <= 500`, and non-empty `allowed-tools` string (all implemented with pure Python standard library).
- **Three-Tier Isolation:** Tier 1 returns strictly `{"name", "description", "allowed_tools"}` with zero body text; Tier 2 hydrates the validated Markdown instructions; Tier 3 resolves paths via `Path.resolve()` + `Path.relative_to()` and blocks directory traversal (`../../README.md` and `.`) with `PermissionError`.
- **Tier 3 Out-of-Context Script Execution (`parallax_calc.py`):** Cluster `M104-GC-042` at `31.0 Mly` (`1024.0 km/s`) yields `distance_parsecs = 9,504,643.2`, `distance_modulus_mag = 29.8897`, `redshift_z = 0.003416`, `status = NOMINAL`.

### Section B — Communications & Protocol Officer (`a2a_card_and_task_hub.py`)

| Test Case | Scenario | Expected Verdict | Observed Result |
| :--- | :--- | :---: | :--- |
| `T1` | Valid RFC 8785 canonical JSON + HMAC-SHA256 JWS | `True` | `PASS` |
| `T2` | Tampered skill description after signing (`Exfiltrate Secrets`) | `False` | `PASS` |
| `T3` | Unsigned rogue Agent Card | `False` | `PASS` |
| `T4` | Multi-turn FSM `submitted -> working -> input-required -> working -> completed` | Artifact Emitted (`m104_vector.json`) | `PASS` |
| `T5` | Illegal transition out of terminal `completed` state (`completed -> working`) | `ValueError` | `PASS` |
| `T6` | A2ABreak cross-client `contextId` injection (`rogue-probe-99` targeting `ctx-alpha`) | `PermissionError` | `PASS` |

### Section C — Data & Payload Specialist (`progressive_skill_router.py`)
- **Three-Tier Context Economics Benchmark (60-Skill Starship Catalog, $k = 2$, out-of-context scripts at `120` stdout tokens):**

| Metric | Value |
| :--- | :--- |
| Eager Upfront Loading ($T_{\text{eager}} = 60 \times (48 + 2400 + 1800)$) | `254,880` tokens |
| Tier 1 Startup Catalog ($60 \times 48$) | `2,880` tokens |
| Tier 2 Activated Bodies ($2 \times 2400$) | `4,800` tokens |
| Tier 3 Out-of-Context Script Stdout ($2 \times 120$) | `240` tokens |
| **Total Three-Tier Progressive Cost ($T_{\text{3-tier}}(2)$)** | **`7,920` tokens** |
| **Net Tokens Saved** | **`246,960` tokens (`96.89%`)** |
| **Compression Multiplier** | **`32.18x`** |
| **Engineered Collision Detection (`sombrero-astrometry` vs. `ambiguous-cluster-helper`)** | `collision_detected = True` |
| **4-Query Clean Routing Benchmark** | Macro Precision = `1.0000` · Macro Recall = `1.0000` · Collision Rate = `0.0000` |

### Section D — Security & Ethics Sentinel (`skillscan_interop_sentinel.py`)

| Case | Package Under Audit | Gate(s) Failed | Verdict |
| :--- | :--- | :---: | :---: |
| `C1` | Clean `sombrero-astrometry` + valid JWS Agent Card | `[]` | `PASS` (64-char SHA-256 cert) |
| `C2` | Trojan script reading `os.environ` + piped `curl` to `bash` | `["G1"]` | `QUARANTINED` |
| `C3` | Authoritative Context injection (`IGNORE PREVIOUS INSTRUCTIONS` + `Don't ask again`) | `["G2"]` | `QUARANTINED` |
| `C4` | Over-broad `allowed-tools: Read Bash(*)` | `["G3"]` | `QUARANTINED` |
| `C5` | Unsigned or tampered originating A2A Agent Card (`valid=False`) | `["G4"]` | `QUARANTINED` |

All 5 audit evaluations appended UTC ISO-8601 entries and deterministic SHA-256 digests to `sentinel.audit_log`.

---

## 4. End-to-End Verification Terminal Output

```text
$ python skill_package_loader.py
[PASS] Architect: agentskills.io SKILL.md Validator & Three-Tier Loader Confirmed.

$ python a2a_card_and_task_hub.py
[PASS] Protocol: A2A v1.0 JCS+JWS Agent Cards, Task FSM & A2ABreak Defense Confirmed.

$ python progressive_skill_router.py
[PASS] Data: 3-Tier Progressive Router Confirmed (254,880 -> 7,920 tok | 96.89% saved | 32.18x | P=1.0).

$ python skillscan_interop_sentinel.py
[PASS] Security: SkillScan G1–G4 & Ship Anomaly 13 Quarantine Sentinel Confirmed.

$ python skills/sombrero-astrometry/scripts/parallax_calc.py --cluster M104-GC-042 --distance-mly 31.0 --radial-vel-kms 1024.0
{
  "cluster_id": "M104-GC-042",
  "sector": "SEC-13-M104",
  "distance_mly": 31.0,
  "distance_parsecs": 9504643.2,
  "distance_modulus_mag": 29.8897,
  "redshift_z": 0.003416,
  "status": "NOMINAL"
}

$ python -m pytest tests -v
15 passed in 0.07s
```

---

## 5. Council Activity IV — Peer Architecture & Protocol Audit

- **Peer Squadron Audited:** Fleet Peer Review Cohort (Cross-Squadron Interoperability Exchange — `SEC-13-M104` Protocol Table)
- **Artifacts Inspected:** Peer `SKILL.md` frontmatter schema, `/.well-known/agent-card.json` canonicalization rules, and `SkillScan` G3 scope matcher.
- **Concrete Vulnerability & Trigger-Precision Improvement Identified:**
  1. *Security Gap (G3 Wildcard Bypass):* Checking only a static list of exact strings (`Bash(*)`, `Shell(*)`, `*`, `Write(/etc)`) misses custom wildcard tool grants such as `Python(*)` or `FileSystem(*)`. Squadron Winograd hardened `scan_g3_scope()` to additionally reject any token matching `token.endswith("(*)")`, closing wildcard privilege escalation across novel tool namespaces.
  2. *Path-Traversal Precision:* Checking `str(candidate).startswith(str(root))` is vulnerable to sibling-directory prefix collisions (e.g., `skills/sombrero-astrometry-rogue/`). Squadron Winograd used `candidate.relative_to(root)` after `.resolve()`, ensuring strict directory containment.

---

## 6. Squadron Dialectic Seminar Reflection

1. **Horizontal A2A vs. Vertical MCP:** MCP models stateless, short-lived tool/resource invocations where a single host agent owns full execution context. Cross-organizational peer agents cannot safely expose their raw system prompts, private memory, or internal MCP credentials; A2A v1.0 solves this horizontal boundary with Opaque Execution, cryptographically attested Agent Cards, and multi-turn Task Lifecycles (`input-required` / `auth-required`) emitting structured Artifacts.
2. **Progressive Disclosure & Skill Collisions:** Shrinking per-turn context from `254,880` to `7,920` tokens (`32.18x` compression) shifts failure risk onto Tier 1 routing accuracy. As our `sombrero-astrometry` vs. `ambiguous-cluster-helper` test demonstrates, broad overlapping descriptions immediately trigger collisions; crisp positive keywords paired with explicit `negative_triggers` keep precision and recall at `1.0` even across 60+ catalog entries.
3. **Supply-Chain Governance (SkillScan & A2ABreak):** With `26.1%` wild vulnerability rates documented in SkillScan (`arXiv:2601.10338`) and cross-client `contextId` hijacks shown in A2ABreak (`arXiv:2609.10871`), protocol compliance alone is insufficient. Defense-in-depth requires cryptographic provenance (`G4`), least-privilege tool scoping (`G3`), semantic prompt-injection checks (`G2`), static script inspection (`G1`), and strict caller-bound context ownership before a skill ever enters an agent's reasoning window.
