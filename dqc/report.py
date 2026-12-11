from __future__ import annotations
import pandas as pd


def summarize(df: pd.DataFrame, issues: pd.DataFrame) -> str:
    lines = ["# Data quality report", "", f"- Records checked: {len(df)}",
             f"- Facilities: {df['org_unit'].nunique()}", f"- Data elements: {df['data_element'].nunique()}",
             f"- Issues found: {len(issues)}", ""]
    if len(issues):
        lines += ["| Check | Count |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in issues["check"].value_counts().items()]
        worst = issues["org_unit"].value_counts().head(5)
        lines += ["", "Facilities with most issues: " + ", ".join(f"{k} ({v})" for k, v in worst.items())]
    return "\n".join(lines) + "\n"
