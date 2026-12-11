"""Usage: python cli.py data.csv [--rule malaria_positive<=malaria_tested] [--out report_dir]"""
import argparse
import os
import pandas as pd
from dqc.checks import run_all
from dqc.report import summarize

p = argparse.ArgumentParser()
p.add_argument("csv")
p.add_argument("--rule", action="append", default=[], help="e.g. malaria_positive<=malaria_tested")
p.add_argument("--out", default="report")
a = p.parse_args()
rules = [tuple(r.split("<=")) for r in a.rule]
df = pd.read_csv(a.csv)
issues = run_all(df, rules)
os.makedirs(a.out, exist_ok=True)
issues.to_csv(f"{a.out}/issues.csv", index=False)
text = summarize(df, issues)
open(f"{a.out}/summary.md", "w").write(text)
print(text)
