# DHIS2-Data-Quality-Checker

A Python tool that scans routine health-facility data in a DHIS2-style long-format CSV and flags records that need review.

> Built with AI assistance (Claude). Author: Jairus Otana Mulongo. The demo file is synthetic data with deliberately injected errors. It is not real facility data.

## Input format

A CSV with columns `org_unit`, `period` (YYYY-MM), `data_element`, `value`. This matches a long-format export from DHIS2 analytics or the data value sets API after reshaping. The tool does not connect to a DHIS2 server.

## Checks

| Check | What it flags |
|---|---|
| `missing_value`, `non_numeric` | blank values, text in a numeric field |
| `negative_value` | counts below zero |
| `duplicate_record` | same facility, month and data element reported more than once |
| `outlier` | modified z-score (median and MAD) above 3.5 within a facility's own series, for series of at least 6 months |
| `missing_period` | months absent between a series' first and last report |
| `rule_violation` | consistency rules such as positives greater than tested (`--rule malaria_positive<=malaria_tested`) |

## Run

```bash
pip install -r requirements.txt
python cli.py data/demo_facility_data.csv --rule "malaria_positive<=malaria_tested"
pytest
```

Output goes to `report/issues.csv` (one row per issue) and `report/summary.md`. On the demo file, the tool finds all six injected error types (9 issues across 240 records).

## Limitations

- Flags are prompts for review, not proof of error. A real outbreak can look like an outlier.
- The outlier test ignores seasonality, so seasonal peaks may be flagged.
- Thresholds are fixed defaults. Tune `check_outliers(threshold=...)` for your indicators.
- Tested on synthetic data only. Run it on a small real extract and review the flags before relying on it.
