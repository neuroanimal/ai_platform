"""
Adapter for Polars DataFrame (eager API).
Filter conditions are SQL boolean expressions (e.g. "amount > 10") or
native polars expressions.
"""

from typing import Any, Optional

import polars as pl

from .base import BaseDataFrame


class PolarsDataFrame(BaseDataFrame):
    """Adapter for polars.DataFrame."""

    def __init__(self):
        self.df: Optional[Any] = None

    def load(self, source: str, **kwargs):
        """Load a CSV file."""
        self.df = pl.read_csv(source, **kwargs)

    def normalize(self) -> None:
        """Strip whitespace and quotes from column names."""
        df = self._require_df()
        self.df = df.rename({c: c.strip().strip('"').strip("'") for c in df.columns})

    def save(self, destination: str, **kwargs):
        """Write CSV."""
        self._require_df().write_csv(destination, **kwargs)

    def head(self, n: int = 5):
        """Return first n rows."""
        return self._require_df().head(n)

    def describe(self):
        """Return summary statistics."""
        return self._require_df().describe()

    def select(self, columns):
        """Select columns."""
        return self._require_df().select(columns)

    def filter(self, condition):
        """Filter by SQL expression string or polars expression."""
        df = self._require_df()
        if isinstance(condition, str):
            return pl.SQLContext(t=df).execute(
                f"SELECT * FROM t WHERE {condition}").collect()
        return df.filter(condition)

    def group_agg(self, by, aggs):
        """Group by `by` and aggregate {column: function name}."""
        funcs = {"sum": "sum", "mean": "mean", "count": "count", "min": "min", "max": "max"}
        exprs = [getattr(pl.col(c), funcs[f])().alias(c) for c, f in aggs.items()]
        return self._require_df().group_by(by).agg(exprs)

    def join(self, other, on, how="inner"):
        """Join with the data of another PolarsDataFrame."""
        return self._require_df().join(other.df, on=on, how=how)

    def to_pandas(self, frame=None):
        """Return `frame` (or the loaded data) as a pandas DataFrame."""
        return (self._require_df() if frame is None else frame).to_pandas()
