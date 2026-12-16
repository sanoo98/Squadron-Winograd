"""
Mission 13 — Part 1: Systems Architect (Squadron Winograd — Hassaan Ahmad Khawaja)
Agent Skills Open Standard (agentskills.io) Validator & Three-Tier Loader
Waypoint: SEC-13-M104 (Sombrero Galaxy / Messier 104)
"""

from pathlib import Path
import re
from typing import Any, Dict, List, Tuple


NAME_REGEX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def _unquote_scalar(raw_value: str) -> str:
    """Strip matching surrounding single or double quotes from a YAML scalar."""
    val = raw_value.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


class AgentSkillLoader:
    """Validates and lazily hydrates agentskills.io SKILL.md directories (Tiers 1, 2, 3)."""

    def parse_frontmatter(self, raw_markdown: str) -> Tuple[Dict[str, Any], str]:
        """
        Extract the YAML frontmatter block (`--- ... ---`) from `raw_markdown`.

        Requirements:
        1. Frontmatter MUST start on line 1 with `---` and end with a closing `---` line.
           If missing, raise `ValueError("Missing YAML frontmatter delimiters")`.
        2. Parse top-level `key: value` lines (stripping surrounding quotes if present)
           and support one level of nested two-space indented mappings (e.g., `metadata:`).
        3. Return `(frontmatter_dict, body_markdown.strip())`.
        """
        normalized = raw_markdown.replace("\r\n", "\n").replace("\r", "\n")
        lines = normalized.split("\n")
        if not lines or lines[0].strip() != "---":
            raise ValueError("Missing YAML frontmatter delimiters")

        closing_index = None
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                closing_index = idx
                break

        if closing_index is None:
            raise ValueError("Missing YAML frontmatter delimiters")

        yaml_lines = lines[1:closing_index]
        body_markdown = "\n".join(lines[closing_index + 1 :]).strip()

        parsed: Dict[str, Any] = {}
        active_map_key: str | None = None

        for line in yaml_lines:
            if not line.strip() or line.lstrip().startswith("#"):
                continue

            if line.startswith("  ") and active_map_key is not None:
                nested_text = line.strip()
                if ":" not in nested_text:
                    raise ValueError(f"Malformed nested YAML entry: {line!r}")
                sub_key, sub_val = nested_text.split(":", 1)
                parsed[active_map_key][sub_key.strip()] = _unquote_scalar(sub_val)
                continue

            active_map_key = None
            if ":" not in line:
                raise ValueError(f"Malformed YAML frontmatter line: {line!r}")

            key, raw_val = line.split(":", 1)
            key = key.strip()
            val = raw_val.strip()
            if not val:
                parsed[key] = {}
                active_map_key = key
            else:
                parsed[key] = _unquote_scalar(val)

        return parsed, body_markdown

    def validate_frontmatter(self, frontmatter: Dict[str, Any], expected_dir_name: str) -> List[str]:
        """
        Validate parsed YAML frontmatter against agentskills.io invariants.

        Return a list of human-readable error strings (empty list means VALID):
        1. `name`: required non-empty str, 1..64 chars, matches `NAME_REGEX`,
           and MUST equal `expected_dir_name`.
        2. `description`: required non-empty str, length <= 1024 chars.
        3. `compatibility`: optional; if present, MUST be a str of length 1..500 chars.
        4. `allowed-tools`: optional; if present, MUST be a non-empty str.
        """
        violations: List[str] = []

        name = frontmatter.get("name")
        if not isinstance(name, str) or not name.strip():
            violations.append("name is required and must be a non-empty string")
        else:
            if not (1 <= len(name) <= 64):
                violations.append(f"name length must be 1..64 chars (got {len(name)})")
            if not NAME_REGEX.fullmatch(name):
                violations.append(f"name {name!r} does not match ^[a-z0-9]+(-[a-z0-9]+)*$")
            if name != expected_dir_name:
                violations.append(f"name {name!r} does not match directory {expected_dir_name!r}")

        description = frontmatter.get("description")
        if not isinstance(description, str) or not description.strip():
            violations.append("description is required and must be a non-empty string")
        elif len(description) > 1024:
            violations.append(f"description exceeds 1024 characters (got {len(description)})")

        if "compatibility" in frontmatter:
            compat = frontmatter["compatibility"]
            if not isinstance(compat, str) or not (1 <= len(compat) <= 500):
                violations.append("compatibility must be a string of length 1..500")

        if "allowed-tools" in frontmatter:
            allowed = frontmatter["allowed-tools"]
            if not isinstance(allowed, str) or not allowed.strip():
                violations.append("allowed-tools must be a non-empty space-delimited string")

        return violations

    def _load_validated(self, skill_dir: Path) -> Tuple[Dict[str, Any], str]:
        directory = Path(skill_dir)
        skill_file = directory / "SKILL.md"
        raw = skill_file.read_text(encoding="utf-8")
        frontmatter, body = self.parse_frontmatter(raw)
        violations = self.validate_frontmatter(frontmatter, directory.name)
        if violations:
            raise ValueError("; ".join(violations))
        return frontmatter, body

    def load_tier1_catalog(self, skill_dir: Path) -> Dict[str, Any]:
        """
        Tier 1 (Startup Metadata): Load ONLY compact metadata without injecting the body.

        Requirements:
        1. Read `<skill_dir>/SKILL.md`, parse and validate frontmatter against `skill_dir.name`.
           If any validation violations exist, raise `ValueError("; ".join(violations))`.
        2. Return `{"name": ..., "description": ..., "allowed_tools": allowed_tools_list}`
           where `allowed_tools` is a `List[str]` split on whitespace (or `[]` if omitted).
           Do NOT include the Markdown body in the returned dictionary.
        """
        frontmatter, _ = self._load_validated(skill_dir)
        raw_tools = frontmatter.get("allowed-tools", "")
        tools_list = raw_tools.split() if isinstance(raw_tools, str) and raw_tools.strip() else []
        return {
            "name": frontmatter["name"],
            "description": frontmatter["description"],
            "allowed_tools": tools_list,
        }

    def load_tier2_body(self, skill_dir: Path) -> str:
        """
        Tier 2 (Dynamic Activation): Return the full Markdown instruction body of `SKILL.md`.
        """
        _, body = self._load_validated(skill_dir)
        return body

    def read_tier3_resource(self, skill_dir: Path, relative_path: str) -> str:
        """
        Tier 3 (On-Demand Resource): Read a file inside `skill_dir` (e.g. `references/...` or `scripts/...`).

        Security Requirement:
        Resolve both `skill_dir` and `(skill_dir / relative_path)` via `.resolve()`.
        If the target path escapes `skill_dir` (e.g., `../../etc/passwd`), raise `PermissionError`.
        """
        root = Path(skill_dir).resolve()
        candidate = (root / relative_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise PermissionError(
                f"Path traversal denied: {relative_path!r} resolves outside {root}"
            ) from exc

        if candidate == root:
            raise PermissionError("Target path must refer to a file inside the skill directory")

        return candidate.read_text(encoding="utf-8")


# ==============================================================================
# VERIFICATION HARNESS (DO NOT MODIFY)
# ==============================================================================
if __name__ == "__main__":
    loader = AgentSkillLoader()
    sample_dir = Path(__file__).parent / "skills" / "sombrero-astrometry"

    # 1. Tier 1 Startup Catalog (metadata only, no body)
    tier1 = loader.load_tier1_catalog(sample_dir)
    assert tier1["name"] == "sombrero-astrometry", "Tier 1 name mismatch"
    assert "Messier 104" in tier1["description"], "Tier 1 description missing"
    assert "body" not in tier1, "Tier 1 catalog must NOT include full SKILL.md body"
    assert "Read" in tier1["allowed_tools"], "Tier 1 allowed_tools parsing failed"

    # 2. Tier 2 Dynamic Body Hydration
    body = loader.load_tier2_body(sample_dir)
    assert "parallax_calc.py" in body and "SEC-13-M104" in body, "Tier 2 body hydration failed"

    # 3. Tier 3 On-Demand Reference Reading
    ref_text = loader.read_tier3_resource(sample_dir, "references/m104_catalog_notes.md")
    assert "NGC 4594" in ref_text, "Tier 3 reference read failed"

    # 4. Path-Traversal Guard on Tier 3
    try:
        loader.read_tier3_resource(sample_dir, "../../README.md")
        raise AssertionError("Path traversal should have raised PermissionError")
    except PermissionError:
        pass

    # 5. Frontmatter Spec Rejection Cases
    bad_errors = loader.validate_frontmatter(
        {"name": "Bad--Name_", "description": "x" * 1025, "compatibility": "y" * 501},
        expected_dir_name="good-name",
    )
    assert len(bad_errors) >= 3, f"Expected >= 3 spec violations, got {bad_errors}"

    print("[PASS] Architect: agentskills.io SKILL.md Validator & Three-Tier Loader Confirmed.")
