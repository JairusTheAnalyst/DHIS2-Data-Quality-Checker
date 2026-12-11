import pandas as pd
import pytest
from dqc.checks import run_all, validate_schema
from dqc.synthetic import make_demo


@pytest.fixture(scope="module")
def issues():
    return run_all(make_demo(), rules=[("malaria_positive", "malaria_tested")])


def found(issues, check, org, period=None):
    q = issues[(issues.check == check) & (issues.org_unit == org)]
    return len(q[q.period == period]) if period else len(q)


def test_each_injected_error_is_detected(issues):
    assert found(issues, "outlier", "Facility_1", "2023-05") == 1
    assert found(issues, "negative_value", "Facility_2", "2023-03") == 1
    assert found(issues, "missing_value", "Facility_3", "2023-07") == 1
    assert found(issues, "rule_violation", "Facility_4", "2023-09") == 1
    assert found(issues, "missing_period", "Facility_5", "2023-10") == 1
    assert found(issues, "duplicate_record", "Facility_1") == 2


def test_clean_data_has_few_issues():
    df = make_demo()
    clean = df[(df.value >= 0) & (df.value < 1000)].drop_duplicates(["org_unit", "period", "data_element"]).dropna()
    res = run_all(clean, rules=[("malaria_positive", "malaria_tested")])
    assert not (res.check.isin(["negative_value", "duplicate_record", "missing_value", "rule_violation"])).any()


def test_schema_validation():
    with pytest.raises(ValueError):
        validate_schema(pd.DataFrame({"org_unit": [1]}))


def test_non_numeric_value_flagged():
    df = pd.DataFrame({"org_unit": ["A"], "period": ["2024-01"], "data_element": ["x"], "value": ["abc"]})
    assert (run_all(df).check == "non_numeric").sum() == 1
