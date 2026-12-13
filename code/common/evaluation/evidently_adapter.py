"""Evidently adapter (https://docs.evidentlyai.com), evidently >= 0.7 API.

Data drift between two tables: a reference DataFrame and a current one.
This is a data check, not a text-quality metric, so it does not subclass the
text-metric adapters; ``evaluate(predictions, references)`` is the
EvaluationAdapter contract and means ``predictions`` = current data and
``references`` = reference data (each a DataFrame, or anything
``pandas.DataFrame`` accepts, e.g. a list of dicts).

Configuration:

    html_path        where to save the Evidently HTML report (optional;
                     ``evaluate(html_path=...)`` overrides per call)
    drift_share      share of drifted columns above which the whole data set
                     counts as drifted (default 0.5, Evidently's default)
    columns          restrict the check to these columns (default: all
                     columns present in both frames)

Result: ``{"tool": "Evidently", "n": number of columns checked,
"metrics": {"drifted_columns": count, "drift_share": share},
"per_example": {"<column>": {"drifted": bool, "score": float, "method": str}},
"dataset_drift": bool, "html_path": path or None, "n_reference", "n_current"}``.
A column counts as drifted when Evidently's own per-column drift test fails
(the method - K-S, Z-test, Wasserstein, ... - is chosen by Evidently from the
column type and size; ``score`` is that method's statistic).
"""

import re
from typing import Any, Dict, List

from ai_platform.common.evaluation.base import EvaluationAdapter
from ai_platform.common.evaluation.native_evaluation_adapter import EvaluationError

_COLUMN_TEST = re.compile(r"^Value Drift for column (.+)$")


class EvidentlyAdapter(EvaluationAdapter):
    """Data drift report between two DataFrames."""

    TOOL = "Evidently"

    def __init__(self):
        self.initialized = False
        self._config: Dict[str, Any] = {}
        self._pd = None

    def initialize(self, config: Dict[str, Any]) -> None:
        """Check that evidently and pandas import; keep the options."""
        try:
            import evidently  # noqa: F401  pylint: disable=import-outside-toplevel,unused-import
            import pandas  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise EvaluationError(
                "EvidentlyAdapter requires: pip install evidently pandas") from exc
        self._pd = pandas
        self._config = dict(config or {})
        self.initialized = True

    def evaluate(self, predictions: Any, references: Any, **kwargs) -> Dict[str, Any]:
        """Run the drift report: ``predictions`` is current data, ``references`` reference data."""
        if not self.initialized:
            raise EvaluationError("EvidentlyAdapter is not initialized")
        from evidently import Dataset, Report  # pylint: disable=import-outside-toplevel
        from evidently.presets import DataDriftPreset  # pylint: disable=import-outside-toplevel

        current = self._frame(predictions, "current")
        reference = self._frame(references, "reference")
        columns = self._columns(current, reference)
        share = float(self._config.get("drift_share", 0.5))
        report = Report([DataDriftPreset(columns=columns, drift_share=share)],
                        include_tests=True)
        snapshot = report.run(Dataset.from_pandas(current[columns]),
                              Dataset.from_pandas(reference[columns]))
        per_column = self._per_column(snapshot.dict())
        drifted = sum(1 for v in per_column.values() if v["drifted"])
        html_path = kwargs.get("html_path", self._config.get("html_path"))
        if html_path:
            snapshot.save_html(str(html_path))
        fraction = drifted / len(per_column) if per_column else 0.0
        return {"tool": self.TOOL, "n": len(per_column),
                "metrics": {"drifted_columns": float(drifted), "drift_share": fraction},
                "per_example": per_column, "dataset_drift": fraction >= share,
                "html_path": str(html_path) if html_path else None,
                "n_reference": len(reference), "n_current": len(current)}

    def shutdown(self) -> None:
        """Release references."""
        self._pd = None
        self.initialized = False

    def _frame(self, data: Any, role: str):
        """Return ``data`` as a non-empty DataFrame."""
        try:
            frame = data if isinstance(data, self._pd.DataFrame) else self._pd.DataFrame(data)
        except (ValueError, TypeError) as exc:
            raise EvaluationError(f"{role} data cannot be made a DataFrame: {exc}") from exc
        if frame.empty:
            raise EvaluationError(f"{role} data is empty")
        return frame

    def _columns(self, current, reference) -> List[str]:
        """Columns to check: requested or common to both frames, in reference order."""
        common = [c for c in reference.columns if c in set(current.columns)]
        wanted = self._config.get("columns")
        if wanted:
            missing = [c for c in wanted if c not in common]
            if missing:
                raise EvaluationError(f"columns {missing} are not in both data sets")
            return list(wanted)
        if not common:
            raise EvaluationError("current and reference data share no columns")
        return common

    @staticmethod
    def _per_column(result: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Per-column verdict from Evidently's tests and score from its metrics."""
        scores = {}
        for metric in result.get("metrics", []):
            config = metric.get("config", {})
            if str(config.get("type", "")).endswith(":ValueDrift"):
                scores[config["column"]] = (float(metric["value"]), config.get("method"))
        out: Dict[str, Dict[str, Any]] = {}
        for test in result.get("tests", []):
            match = _COLUMN_TEST.match(test.get("name", ""))
            if match:
                column = match.group(1)
                score, method = scores.get(column, (float("nan"), None))
                out[column] = {"drifted": test.get("status") == "FAIL",
                               "score": score, "method": method}
        return out
