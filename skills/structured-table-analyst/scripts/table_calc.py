"""
Deterministic Markdown table parser and aggregator for the structured-table-analyst skill.
Eliminates LLM arithmetic errors on scorecards, financial tables, and CSV/XLSX chunks.
"""

import re
from typing import Any, Optional


def _parse_numeric(raw: str) -> Optional[float]:
    """Extract a numeric value from a table cell (handles commas, %, $, etc.)."""
    cleaned = raw.strip().replace(",", "")
    if not cleaned or cleaned in {"-", "—", "N/A", "na", "null", "None"}:
        return None
    # Match leading/embedded signed integer or float
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if not match:
        return None
    return float(match.group(0))


def parse_markdown_table(markdown_text: str) -> tuple[list[str], list[dict[str, str]]]:
    """
    Parse the first Markdown pipe table found in `markdown_text`.
    Returns (headers, rows_as_dicts).
    """
    lines = [line.strip() for line in markdown_text.splitlines() if "|" in line]
    table_lines: list[str] = []
    for line in lines:
        if line.startswith("|") or line.count("|") >= 2:
            table_lines.append(line)

    if len(table_lines) < 2:
        return [], []

    def split_row(row_line: str) -> list[str]:
        stripped = row_line.strip().strip("|")
        return [cell.strip() for cell in stripped.split("|")]

    headers = split_row(table_lines[0])
    rows: list[dict[str, str]] = []

    for line in table_lines[1:]:
        # Skip Markdown separator rows like | :--- | ---: | --- |
        cells = split_row(line)
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) or c == "" for c in cells):
            continue
        if len(cells) < len(headers):
            cells.extend([""] * (len(headers) - len(cells)))
        row_dict = {headers[i]: cells[i] for i in range(len(headers))}
        rows.append(row_dict)

    return headers, rows


def _resolve_column(headers: list[str], target: str) -> Optional[str]:
    """Case-insensitive exact or substring column match."""
    target_lower = target.strip().lower()
    for h in headers:
        if h.lower() == target_lower:
            return h
    for h in headers:
        if target_lower in h.lower():
            return h
    return None


def analyze_table(
    markdown_table: str,
    operation: str,
    target_column: str,
    label_column: Optional[str] = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """
    Deterministically compute aggregations or rankings on a Markdown table.

    Supported operations: sum, avg, min, max, count, top_n, bottom_n, summary.
    """
    headers, rows = parse_markdown_table(markdown_table)
    if not headers or not rows:
        return {
            "ok": False,
            "error": "No valid Markdown pipe table with data rows was found in the input.",
        }

    col = _resolve_column(headers, target_column)
    if not col:
        return {
            "ok": False,
            "error": f"Column '{target_column}' not found. Available columns: {headers}",
        }

    lbl_col = _resolve_column(headers, label_column) if label_column else headers[0]
    op = operation.strip().lower()

    if op == "count":
        non_empty = sum(1 for r in rows if r.get(col, "").strip() != "")
        return {
            "ok": True,
            "operation": "count",
            "target_column": col,
            "row_count": len(rows),
            "result": non_empty,
        }

    numeric_entries: list[dict[str, Any]] = []
    for idx, row in enumerate(rows):
        val = _parse_numeric(row.get(col, ""))
        if val is not None:
            numeric_entries.append({
                "row_index": idx,
                "label": row.get(lbl_col, f"row_{idx}") if lbl_col else f"row_{idx}",
                "value": val,
                "raw": row.get(col, ""),
            })

    if not numeric_entries:
        return {
            "ok": False,
            "error": f"No numeric values found in column '{col}'.",
        }

    values = [e["value"] for e in numeric_entries]
    total = sum(values)
    avg_val = total / len(values)
    min_entry = min(numeric_entries, key=lambda e: e["value"])
    max_entry = max(numeric_entries, key=lambda e: e["value"])

    if op == "sum":
        result: Any = round(total, 4)
    elif op == "avg":
        result = round(avg_val, 4)
    elif op == "min":
        result = min_entry
    elif op == "max":
        result = max_entry
    elif op == "top_n":
        result = sorted(numeric_entries, key=lambda e: e["value"], reverse=True)[:max(1, top_n)]
    elif op == "bottom_n":
        result = sorted(numeric_entries, key=lambda e: e["value"])[:max(1, top_n)]
    elif op == "summary":
        result = {
            "count": len(values),
            "sum": round(total, 4),
            "avg": round(avg_val, 4),
            "min": min_entry,
            "max": max_entry,
        }
    else:
        return {
            "ok": False,
            "error": (
                f"Unsupported operation '{operation}'. "
                "Use one of: sum, avg, min, max, count, top_n, bottom_n, summary."
            ),
        }

    return {
        "ok": True,
        "operation": op,
        "target_column": col,
        "label_column": lbl_col,
        "row_count": len(rows),
        "numeric_row_count": len(numeric_entries),
        "result": result,
    }
