"""Data quality checks for a long-format routine health data export.
Expected columns: org_unit, period (YYYY-MM), data_element, value."""
from __future__ import annotations
import numpy as np
import pandas as pd

REQUIRED = ["org_unit", "period", "data_element", "value"]


def validate_schema(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def _issue(rows: pd.DataFrame, check: str, detail) -> pd.DataFrame:
    out = rows[["org_unit", "period", "data_element", "value"]].copy()
    out["check"] = check
    out["detail"] = detail
    return out


def check_missing_and_nonnumeric(df: pd.DataFrame) -> pd.DataFrame:
    num = pd.to_numeric(df["value"], errors="coerce")
    blank = df["value"].isna() | (df["value"].astype(str).str.strip() == "")
    bad = df[~blank & num.isna()]
    return pd.concat([_issue(df[blank], "missing_value", "value is blank"),
                      _issue(bad, "non_numeric", "value is not a number")])


def check_negative(df: pd.DataFrame) -> pd.DataFrame:
    num = pd.to_numeric(df["value"], errors="coerce")
    return _issue(df[num < 0], "negative_value", "counts cannot be negative")


def check_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    dup = df[df.duplicated(["org_unit", "period", "data_element"], keep=False)]
    return _issue(dup, "duplicate_record", "same org_unit, period and data_element appears more than once")


def check_outliers(df: pd.DataFrame, threshold: float = 3.5) -> pd.DataFrame:
    """Modified z-score (median/MAD) within each org_unit and data_element series (needs >= 6 points)."""
    d = df.assign(_v=pd.to_numeric(df["value"], errors="coerce")).dropna(subset=["_v"])
    flagged = []
    for _, g in d.groupby(["org_unit", "data_element"]):
        if len(g) < 6:
            continue
        med = g["_v"].median()
        mad = (g["_v"] - med).abs().median()
        if mad == 0:
            continue
        z = 0.6745 * (g["_v"] - med) / mad
        hit = g[z.abs() > threshold]
        flagged.append(_issue(hit, "outlier", [f"modified z = {v:.1f}" for v in z[hit.index]]))
    return pd.concat(flagged) if flagged else pd.DataFrame(columns=REQUIRED + ["check", "detail"])


def check_missing_periods(df: pd.DataFrame) -> pd.DataFrame:
    """For each org_unit and data_element, flag months absent between the first and last reported month."""
    rows = []
    for (ou, de), g in df.groupby(["org_unit", "data_element"]):
        periods = pd.PeriodIndex(g["period"].unique(), freq="M").sort_values()
        full = pd.period_range(periods.min(), periods.max(), freq="M")
        for p in full.difference(periods):
            rows.append({"org_unit": ou, "period": str(p), "data_element": de, "value": None,
                         "check": "missing_period", "detail": "no record for this month"})
    return pd.DataFrame(rows, columns=REQUIRED + ["check", "detail"])


def check_rule(df: pd.DataFrame, smaller: str, larger: str) -> pd.DataFrame:
    """Consistency rule: value of `smaller` must not exceed value of `larger` (e.g. positives <= tested)."""
    d = df.assign(_v=pd.to_numeric(df["value"], errors="coerce"))
    wide = d[d["data_element"].isin([smaller, larger])].pivot_table(
        index=["org_unit", "period"], columns="data_element", values="_v", aggfunc="first").reset_index()
    if smaller not in wide or larger not in wide:
        return pd.DataFrame(columns=REQUIRED + ["check", "detail"])
    bad = wide[wide[smaller] > wide[larger]]
    return pd.DataFrame({"org_unit": bad["org_unit"], "period": bad["period"], "data_element": smaller,
                         "value": bad[smaller], "check": "rule_violation",
                         "detail": [f"{smaller} ({s:g}) > {larger} ({l:g})" for s, l in zip(bad[smaller], bad[larger])]})


def run_all(df: pd.DataFrame, rules: list[tuple[str, str]] | None = None) -> pd.DataFrame:
    validate_schema(df)
    df = df.reset_index(drop=True)
    parts = [check_missing_and_nonnumeric(df), check_negative(df), check_duplicates(df),
             check_outliers(df), check_missing_periods(df)]
    for small, large in rules or []:
        parts.append(check_rule(df, small, large))
    parts = [p for p in parts if len(p)]
    if not parts:
        return pd.DataFrame(columns=REQUIRED + ["check", "detail"])
    return pd.concat(parts, ignore_index=True).sort_values(["check", "org_unit", "period"]).reset_index(drop=True)
