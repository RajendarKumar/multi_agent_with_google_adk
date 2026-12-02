---
name: structured-table-analyst
description: Analyze Markdown tables, CSV/XLSX excerpts, and sports or financial scorecards accurately using deterministic aggregation instead of LLM mental math.
---

# Structured Table Analyst Skill

Use this skill whenever the user asks for totals, averages, rankings, top/bottom performers, or comparisons across tabular data (e.g., cricket scorecards, financial tables, XLSX/CSV chunks).

## Procedure

1. **Gather Table Evidence:**
   - If the table is not already in the user's message, call `unified_search_pipeline` to retrieve the relevant Markdown table chunks from the Knowledge Base.
   - Inspect the retrieved evidence and locate the exact Markdown pipe table (`| col1 | col2 | ...`).

2. **Delegate Arithmetic to Deterministic Tool:**
   - **NEVER** perform sums, averages, min/max, or sorting mentally in the LLM.
   - Call `analyze_markdown_table` with:
     - `markdown_table`: the exact Markdown table text
     - `operation`: one of `sum`, `avg`, `min`, `max`, `count`, `top_n`, `bottom_n`, `summary`
     - `target_column`: the numeric column name to aggregate (e.g. `"Runs"`, `"Revenue"`, `"Score"`)
     - `label_column` *(optional)*: the entity/row identifier column (e.g. `"Batter"`, `"Player"`, `"Department"`) for `top_n` / `bottom_n`
     - `top_n` *(optional, default 5)*: number of ranked rows to return

3. **Compose Grounded Response:**
   - Report the exact numbers returned by `analyze_markdown_table`.
   - Preserve inline source citations `[1]`, `[2]` from the retrieved evidence.
   - If a column is missing or non-numeric, report the exact tool feedback transparently without guessing.
