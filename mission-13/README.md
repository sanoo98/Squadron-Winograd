# Mission 13 — Sombrero Federated Discovery & Skill Exchange (A2A v1.0 & `SKILL.md`)

**Squadron Winograd** · Conversational AI (WS 2026/27) · Week 13: Inter-Agent Interoperability & Agent Skills Open Standard (`SEC-13-M104`)

## Modules

| Part | Station | Officer | File | Responsibility |
| :-- | :-- | :-- | :-- | :-- |
| 1 | Systems Architect | Hassaan Ahmad Khawaja | `skill_package_loader.py` + `skills/sombrero-astrometry/` | Strict `agentskills.io` YAML frontmatter parser/validator and path-safe Tier 1/2/3 progressive skill loader |
| 2 | Communications & Protocol Officer | Muhammad Usman Maratib | `a2a_card_and_task_hub.py` | RFC 8785 deterministic canonicalization, HMAC-SHA256 JWS Agent Card verification, A2A v1.0 Task FSM, and caller-bound `contextId` isolation (A2ABreak defense) |
| 3 | Data & Payload Specialist | Muhammad Usman Maratib | `progressive_skill_router.py` | 60-skill Tier 1 Progressive Disclosure router, Skill Collision detector, and exact three-tier token savings benchmark |
| 4 | Security & Ethics Sentinel | Muhammad Qasim Siddiqui | `skillscan_interop_sentinel.py` | Four-gate SkillScan + A2A quarantine sentinel (`G1` static/scripts, `G2` semantic injection/consent carryover, `G3` least-privilege tool scopes, `G4` JWS attestation) with SHA-256 certificates and UTC audit logs |

## Verification

Run from inside `mission-13/` (Python 3.11+ standard library only for production modules; `pytest` for unit tests):

```bash
python skill_package_loader.py
python a2a_card_and_task_hub.py
python progressive_skill_router.py
python skillscan_interop_sentinel.py
python skills/sombrero-astrometry/scripts/parallax_calc.py --cluster M104-GC-042 --distance-mly 31.0 --radial-vel-kms 1024.0
python -m pytest tests -q
```

## Design Highlights

- **Zero third-party runtime dependencies:** Frontmatter parsing handles top-level scalars and two-space nested `metadata:` blocks using pure stdlib Python.
- **Traversal-hardened Tier 3 loading:** Uses `Path.resolve()` + `Path.relative_to()` rather than prefix string matching, preventing sibling-directory escape attacks.
- **Deterministic cryptographic artifacts:** Both A2A Agent Card JWS envelopes and SkillScan audit certificates serialize canonical JSON (`sort_keys=True`, compact separators) and compare digests in constant time.
