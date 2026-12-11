"""Synthetic facility-month data with injected errors (for the demo and tests)."""
import numpy as np
import pandas as pd


def make_demo(n_facilities: int = 5, months: int = 24, seed: int = 1):
    rng = np.random.default_rng(seed)
    periods = [str(p) for p in pd.period_range("2023-01", periods=months, freq="M")]
    rows = []
    for f in range(n_facilities):
        base = rng.integers(80, 200)
        for p in periods:
            tested = int(rng.normal(base, 10))
            rows.append((f"Facility_{f+1}", p, "malaria_tested", tested))
            rows.append((f"Facility_{f+1}", p, "malaria_positive", int(tested * rng.uniform(0.1, 0.3))))
    df = pd.DataFrame(rows, columns=["org_unit", "period", "data_element", "value"])
    injected = {}
    def idx(f, p, e):
        return df[(df.org_unit == f) & (df.period == p) & (df.data_element == e)].index[0]
    df.loc[idx("Facility_1", "2023-05", "malaria_tested"), "value"] = 5000          # outlier
    df.loc[idx("Facility_2", "2023-03", "malaria_positive"), "value"] = -4           # negative
    df.loc[idx("Facility_3", "2023-07", "malaria_tested"), "value"] = None            # missing
    i = idx("Facility_4", "2023-09", "malaria_positive"); df.loc[i, "value"] = 9999   # rule violation + outlier
    df = df.drop(idx("Facility_5", "2023-10", "malaria_tested"))                      # missing period
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)                             # duplicate
    return df
