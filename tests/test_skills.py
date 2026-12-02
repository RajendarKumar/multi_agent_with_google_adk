"""
Unit and integration tests for the AI Skills subsystem (progressive disclosure + table calculator).
"""

from agents.orchestrator import build_root_orchestrator
from skills.loader import analyze_markdown_table, format_skill_catalog, list_available_skills, load_skill

SAMPLE_SCORECARD = """
| Batter | Runs | Balls | 4s | 6s | SR |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Yashasvi Jaiswal | 84 | 112 | 11 | 2 | 75.00 |
| Shubman Gill | 121 | 165 | 14 | 3 | 73.33 |
| Virat Kohli | 45 | 62 | 5 | 0 | 72.58 |
| Rishabh Pant | 68 | 54 | 6 | 4 | 125.92 |
"""


def test_skill_discovery_and_catalog():
    skills = list_available_skills()
    names = [s["name"] for s in skills]
    assert "structured-table-analyst" in names

    catalog = format_skill_catalog()
    assert "structured-table-analyst" in catalog
    assert "load_skill" in catalog


def test_load_skill_valid_and_invalid():
    valid = load_skill("structured-table-analyst")
    assert valid["ok"] is True
    assert "analyze_markdown_table" in valid["instructions"]

    invalid = load_skill("../etc/passwd")
    assert invalid["ok"] is False
    assert "Unknown skill" in invalid["error"]


def test_analyze_markdown_table_aggregations():
    res_sum = analyze_markdown_table(SAMPLE_SCORECARD, operation="sum", target_column="Runs")
    assert res_sum["ok"] is True
    assert res_sum["result"] == 318.0

    res_avg = analyze_markdown_table(SAMPLE_SCORECARD, operation="avg", target_column="Runs")
    assert res_avg["ok"] is True
    assert res_avg["result"] == 79.5

    res_max = analyze_markdown_table(
        SAMPLE_SCORECARD, operation="max", target_column="Runs", label_column="Batter"
    )
    assert res_max["ok"] is True
    assert res_max["result"]["label"] == "Shubman Gill"
    assert res_max["result"]["value"] == 121.0

    res_top = analyze_markdown_table(
        SAMPLE_SCORECARD, operation="top_n", target_column="SR", label_column="Batter", top_n=2
    )
    assert res_top["ok"] is True
    assert [r["label"] for r in res_top["result"]] == ["Rishabh Pant", "Yashasvi Jaiswal"]


def test_analyze_markdown_table_missing_column():
    res = analyze_markdown_table(SAMPLE_SCORECARD, operation="sum", target_column="Wickets")
    assert res["ok"] is False
    assert "not found" in res["error"].lower()


def test_orchestrator_registers_skill_tools_and_catalog():
    orchestrator = build_root_orchestrator(tenant_id="default", mcp_toolsets=[])
    assert "structured-table-analyst" in orchestrator.instruction
    tool_names = [getattr(t, "__name__", getattr(t, "name", "")) for t in orchestrator.tools]
    assert "load_skill" in tool_names
    assert "analyze_markdown_table" in tool_names
