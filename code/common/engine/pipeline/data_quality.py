"""
Data-quality expectations on a pandas DataFrame.

Four kinds: ``not_null``, ``unique``, ``range`` (min and/or max, inclusive) and
``regex`` (the whole value must match). Null values are ignored by ``unique``,
``range`` and ``regex`` - use ``not_null`` to forbid them. ``check`` returns a dict
with an overall flag and one entry per expectation (failed count, up to 5 sample
bad values); ``to_html`` renders it as a table. Pure pandas: no extra dependency.
"""
# pylint: disable=too-few-public-methods
import html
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
        matches = series.astype(str).map(lambda value: compiled.fullmatch(value) is not None)
        return notnull & ~matches

    def check(self, frame) -> Dict[str, Any]:
        """Run all expectations; return ``{"success", "rows", "results": [...]}``."""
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
