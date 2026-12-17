"""Pipeline engine: Prefect flow adapter (local, in process) and DataFrame quality checks."""
# pylint: disable=missing-function-docstring
import pytest

pd = pytest.importorskip("pandas")

# pylint: disable=wrong-import-position
from ai_platform.common.engine.pipeline import DataQualityChecker, Expectation, PrefectFlowAdapter


def _frame():
    return pd.DataFrame({
        "id": [1, 2, 2, 4],
        "age": [20, 150, 30, None],
        "mail": ["a@x.pl", "bad", "c@x.pl", "d@x.pl"],
    })


def test_not_null_unique_range_regex_found():
    checker = DataQualityChecker([
        Expectation("age", "not_null"), Expectation("id", "unique"),
        Expectation("age", "range", min=0, max=120),
        Expectation("mail", "regex", pattern=r"[^@\s]+@[^@\s]+\.[a-z]+")])
    report = checker.check(_frame())
    assert report["success"] is False
    failed = {(r["column"], r["rule"].split()[0]): r["failed"] for r in report["results"]}
    assert failed[("age", "not_null")] == 1
    assert failed[("id", "unique")] == 2          # both rows of the duplicate
    assert failed[("age", "range")] == 1          # 150; the null is not a range violation
    assert failed[("mail", "regex")] == 1


def test_clean_frame_passes_and_html_escapes():
    frame = pd.DataFrame({"x": [1, 2, 3]})
    report = DataQualityChecker([Expectation("x", "unique")]).check(frame)
    assert report["success"] is True
    bad = pd.DataFrame({"x": ["<b>"]})
    out = DataQualityChecker.to_html(
        DataQualityChecker([Expectation("x", "regex", pattern="a")]).check(bad))
    assert "<table" in out and "&lt;b&gt;" in out and "<b>" not in out


def test_missing_column_and_invalid_rules():
    report = DataQualityChecker([Expectation("nope", "not_null")]).check(_frame())
    assert report["results"][0]["error"] == "column missing" and not report["success"]
    with pytest.raises(ValueError):
        DataQualityChecker([Expectation("id", "bogus")])
    with pytest.raises(ValueError):
        DataQualityChecker([Expectation("id", "range")])


def test_prefect_flow_chain_runs_locally():
    pytest.importorskip("prefect")
    result = PrefectFlowAdapter("t").run(
        [("double", lambda x: x * 2), ("plus_one", lambda x: x + 1)], initial=5)
    assert result.success and result.final == 11
    assert result.results == {"double": 10, "plus_one": 11}


def test_prefect_flow_failure_is_reported_not_raised():
    pytest.importorskip("prefect")

    def boom(_):
        raise RuntimeError("x")

    result = PrefectFlowAdapter("t").run([("ok", lambda x: x), ("boom", boom),
                                          ("after", lambda x: x)], initial=1)
    assert not result.success
    assert result.states["boom"] == "Failed" and "after" not in result.results


def test_great_expectations_backend_matches_pandas_if_installed():
    pytest.importorskip("great_expectations")
    frame = pd.DataFrame({"a": [1, 2, 2, None], "b": ["x", "yy", "x", None]})
    checker = DataQualityChecker([
        Expectation("a", "not_null"), Expectation("a", "unique"),
        Expectation("a", "range", min=1, max=1), Expectation("b", "regex", pattern="x"),
        Expectation("zzz", "not_null")])
    own = checker.check(frame)
    gx_report = checker.check(frame, backend="great_expectations")
    assert [r["success"] for r in gx_report["results"]] == [r["success"] for r in own["results"]]
    assert [r["failed"] for r in gx_report["results"]] == [r["failed"] for r in own["results"]]


def test_unknown_backend_rejected():
    with pytest.raises(ValueError):
        DataQualityChecker([]).check(_frame(), backend="nope")
