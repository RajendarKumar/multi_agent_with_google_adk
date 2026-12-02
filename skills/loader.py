"""
Progressive-disclosure AI Skill Registry and ADK Function Tools.

At startup / agent build time, only skill names and short descriptions are
injected into the orchestrator prompt. Full SKILL.md playbooks are loaded
on demand via `load_skill(skill_name)` when a user query matches a skill.
"""

import importlib.util
from pathlib import Path
from typing import Any, Optional

import yaml

SKILLS_DIR = Path(__file__).parent


def _parse_skill_frontmatter(skill_md: Path) -> tuple[dict[str, Any], str]:
    """Split YAML frontmatter and markdown body from a SKILL.md file."""
    text = skill_md.read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].strip()
            return meta, body
    return {}, text.strip()


def list_available_skills(skills_dir: Path = SKILLS_DIR) -> list[dict[str, str]]:
    """Discover all valid skills in `skills/*/SKILL.md` with lightweight metadata."""
    discovered: list[dict[str, str]] = []
    if not skills_dir.exists():
        return discovered

    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_file = entry / "SKILL.md"
        if not skill_file.exists():
            continue
        meta, _ = _parse_skill_frontmatter(skill_file)
        name = str(meta.get("name") or entry.name).strip()
        desc = str(meta.get("description") or "").strip()
        if name:
            discovered.append({
                "name": name,
                "description": desc,
                "path": str(skill_file),
            })
    return discovered


def format_skill_catalog(skills_dir: Path = SKILLS_DIR) -> str:
    """Render a compact skill catalog block for the root orchestrator prompt."""
    skills = list_available_skills(skills_dir)
    if not skills:
        return ""
    lines = [
        "\n\nAvailable AI Skills (call `load_skill(skill_name)` when a user request matches):",
    ]
    for s in skills:
        lines.append(f"- `{s['name']}`: {s['description']}")
    return "\n".join(lines)


def load_skill(skill_name: str) -> dict[str, Any]:
    """
    Load the full procedural instructions (SKILL.md) for a named AI skill.

    Args:
        skill_name: Exact skill identifier (e.g. 'structured-table-analyst').
    """
    cleaned = skill_name.strip()
    skills = {s["name"]: s for s in list_available_skills()}
    if cleaned not in skills:
        return {
            "ok": False,
            "error": f"Unknown skill '{skill_name}'. Available skills: {list(skills.keys())}",
        }

    skill_file = Path(skills[cleaned]["path"])
    meta, body = _parse_skill_frontmatter(skill_file)
    return {
        "ok": True,
        "name": cleaned,
        "description": meta.get("description", ""),
        "instructions": body,
    }


def _get_table_calc_module():
    script_path = SKILLS_DIR / "structured-table-analyst" / "scripts" / "table_calc.py"
    spec = importlib.util.spec_from_file_location("structured_table_calc", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load table_calc module from {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def analyze_markdown_table(
    markdown_table: str,
    operation: str,
    target_column: str,
    label_column: Optional[str] = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """
    Deterministically compute aggregations or rankings on a Markdown pipe table.

    Args:
        markdown_table: Markdown text containing a pipe-delimited table.
        operation: One of 'sum', 'avg', 'min', 'max', 'count', 'top_n', 'bottom_n', 'summary'.
        target_column: Numeric column header to aggregate (e.g. 'Runs', 'Revenue').
        label_column: Optional row label column (e.g. 'Batter', 'Player'). Defaults to first column.
        top_n: Number of rows to return for 'top_n' or 'bottom_n' (default 5).
    """
    calc = _get_table_calc_module()
    return calc.analyze_table(
        markdown_table=markdown_table,
        operation=operation,
        target_column=target_column,
        label_column=label_column,
        top_n=top_n,
    )
