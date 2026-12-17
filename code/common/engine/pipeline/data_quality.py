"""
Data-quality expectations on a pandas DataFrame.

Four kinds: ``not_null``, ``unique``, ``range`` (min and/or max, inclusive) and
``regex`` (the whole value must match). Null values are ignored by ``unique``,
``range`` and ``regex`` - use ``not_null`` to forbid them. ``check`` returns a dict
with an overall flag and one entry per expectation (failed count, up to 5 sample
bad values); ``to_html`` renders it as a table. The default backend is pure pandas:
no extra dependency.

``check(frame, backend="great_expectations")`` runs the same rules through Great
Expectations (1.x) when that library is ALREADY installed; it is never required and
is not installed by this package. Known difference: ``range`` on non-numeric text
is a violation for the pandas backend, while Great Expectations decides itself
(it may raise); that case is reported as an error entry, not as a pass.
"""
# pylint: disable=too-few-public-methods
import html
import importlib.util
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

KINDS = ("not_null", "unique", "range", "regex")


@dataclass
class Expectation:
    """One rule on one column."""

    column: str
    kind: str
    min: Optional[float] = None
    max: Optional[float] = None
    pattern: Optional[str] = None

    def label(self) -> str:
        """Short human description of the rule."""
        if self.kind == "range":
            return f"range [{self.min}, {self.max}]"
        if self.kind == "regex":
            return f"regex {self.pattern}"
        return self.kind


class DataQualityChecker:
    """Evaluate a list of expectations on a DataFrame."""

    def __init__(self, expectations: Optional[List[Expectation]] = None) -> None:
        """Store the expectations (validated)."""
        self.expectations: List[Expectation] = []
        for expectation in expectations or []:
            self.add(expectation)

    def add(self, expectation: Expectation) -> "DataQualityChecker":
        """Add a rule; reject unknown kinds and incomplete parameters."""
        if expectation.kind not in KINDS:
            raise ValueError(f"unknown expectation kind {expectation.kind!r}, use {KINDS}")
        if expectation.kind == "range" and expectation.min is None and expectation.max is None:
            raise ValueError("range needs min and/or max")
        if expectation.kind == "regex":
            if not expectation.pattern:
                raise ValueError("regex needs a pattern")
            re.compile(expectation.pattern)
        self.expectations.append(expectation)
        return self

    @staticmethod
    def _bad_mask(frame, exp: Expectation):
        """Boolean Series, True where the row violates the expectation."""
        import pandas as pd  # pylint: disable=import-outside-toplevel
        series = frame[exp.column]
        notnull = series.notna()
        if exp.kind == "not_null":
            return ~notnull
        if exp.kind == "unique":
            return notnull & series.duplicated(keep=False)
        if exp.kind == "range":
            numeric = pd.to_numeric(series, errors="coerce")
            bad = notnull & numeric.isna()  # non numeric text is a violation
            if exp.min is not None:
                bad |= numeric < exp.min
            if exp.max is not None:
                bad |= numeric > exp.max
            return bad
        compiled = re.compile(exp.pattern)
        # nulls may stay float NaN after astype(str) (pandas 3): they are masked by notnull below
        matches = series.astype(str).map(
            lambda value: isinstance(value, str) and compiled.fullmatch(value) is not None)
        return notnull & ~matches

    @staticmethod
    def great_expectations_available() -> bool:
        """True when the optional ``great_expectations`` package can be imported."""
        return importlib.util.find_spec("great_expectations") is not None

    def _check_great_expectations(self, frame) -> Dict[str, Any]:
        """Run the expectations through Great Expectations 1.x (ephemeral context)."""
        if not self.great_expectations_available():
            raise ImportError("backend 'great_expectations' needs the great_expectations "
                              "package, which is not installed (the pandas backend needs nothing)")
        import great_expectations as gx  # pylint: disable=import-outside-toplevel
        import great_expectations.expectations as gxe  # pylint: disable=import-outside-toplevel
        context = gx.get_context(mode="ephemeral")
        asset = context.data_sources.add_pandas("aip_dq").add_dataframe_asset("frame")
        batch = asset.add_batch_definition_whole_dataframe("whole").get_batch(
            batch_parameters={"dataframe": frame})
        results = []
        for exp in self.expectations:
            if exp.column not in frame.columns:
                results.append({"column": exp.column, "rule": exp.label(), "success": False,
                                "failed": None, "samples": [], "error": "column missing"})
                continue
            if exp.kind == "not_null":
                rule = gxe.ExpectColumnValuesToNotBeNull(column=exp.column)
            elif exp.kind == "unique":
                rule = gxe.ExpectColumnValuesToBeUnique(column=exp.column)
            elif exp.kind == "range":
                rule = gxe.ExpectColumnValuesToBeBetween(
                    column=exp.column, min_value=exp.min, max_value=exp.max)
            else:  # the whole value must match, as in the pandas backend (GX uses search)
                rule = gxe.ExpectColumnValuesToMatchRegex(
                    column=exp.column, regex=f"^(?:{exp.pattern})$")
            try:
                outcome = batch.validate(rule)
            except Exception as exc:  # pylint: disable=broad-exception-caught
                results.append({"column": exp.column, "rule": exp.label(), "success": False,
                                "failed": None, "samples": [],
                                "error": f"great_expectations: {type(exc).__name__}: {exc}"})
                continue
            detail = outcome.result or {}
            samples = [str(v) for v in (detail.get("partial_unexpected_list") or [])[:5]]
            results.append({"column": exp.column, "rule": exp.label(),
                            "success": bool(outcome.success),
                            "failed": int(detail.get("unexpected_count") or 0),
                            "samples": samples, "error": None})
        return {"success": all(r["success"] for r in results), "rows": int(len(frame)),
                "results": results}

    def check(self, frame, backend: str = "pandas") -> Dict[str, Any]:
        """Run all expectations; return ``{"success", "rows", "results": [...]}``.

        ``backend`` is ``"pandas"`` (default) or ``"great_expectations"`` (only when
        that package is installed, otherwise ``ImportError``).
        """
        if backend == "great_expectations":
            return self._check_great_expectations(frame)
        if backend != "pandas":
            raise ValueError(f"unknown backend {backend!r}, use 'pandas' or 'great_expectations'")
        results = []
        for exp in self.expectations:
            if exp.column not in frame.columns:
                results.append({"column": exp.column, "rule": exp.label(), "success": False,
                                "failed": None, "samples": [],
                                "error": "column missing"})
                continue
            bad = self._bad_mask(frame, exp)
            results.append({"column": exp.column, "rule": exp.label(),
                            "success": not bool(bad.any()), "failed": int(bad.sum()),
                            "samples": [str(v) for v in frame.loc[bad, exp.column].head(5)],
                            "error": None})
        return {"success": all(r["success"] for r in results), "rows": int(len(frame)),
                "results": results}

    @staticmethod
    def to_html(report: Dict[str, Any]) -> str:
        """Render a ``check`` report as an HTML table (values are escaped)."""
        rows = []
        for item in report["results"]:
            status = "PASS" if item["success"] else "FAIL"
            detail = item["error"] or ", ".join(item["samples"])
            rows.append(
                f"<tr><td>{html.escape(item['column'])}</td><td>{html.escape(item['rule'])}</td>"
                f"<td>{status}</td><td>{'' if item['failed'] is None else item['failed']}</td>"
                f"<td>{html.escape(detail)}</td></tr>")
        verdict = "PASS" if report["success"] else "FAIL"
        return (f"<h3>Data quality: {verdict} ({report['rows']} rows)</h3>\n"
                "<table border=\"1\"><thead><tr><th>column</th><th>rule</th><th>status</th>"
                "<th>failed</th><th>sample bad values</th></tr></thead>\n<tbody>\n"
                + "\n".join(rows) + "\n</tbody></table>")
