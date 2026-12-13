"""
Adapter for DuckDB (in-process SQL engine).
The loaded CSV becomes a relation; filter conditions are SQL boolean
expressions (e.g. "amount > 10").
"""

from typing import Any, Optional

import duckdb

from .base import BaseDataFrame


def _quote(name: str) -> str:
    """Quote an identifier for DuckDB SQL."""
    escaped = name.replace('"', '""')
    return f'"{escaped}"'


class DuckDBDataFrame(BaseDataFrame):
    """Adapter for duckdb relations."""

    def __init__(self, connection: Optional[Any] = None):
        self.con = connection if connection is not None else duckdb.connect(":memory:")
        self.df: Optional[Any] = None

    def load(self, source: str, **kwargs):
        """Load a CSV file as a relation."""
        self.df = self.con.read_csv(source, **kwargs)

    def normalize(self) -> None:
        """Strip whitespace and quotes from column names."""
        df = self._require_df()
        cols = ", ".join(
            f'{_quote(c)} AS {_quote(c.strip().strip(chr(34)).strip(chr(39)))}'
            for c in df.columns)
        self.df = df.project(cols)

    def save(self, destination: str, **kwargs):
        """Write CSV."""
        self._require_df().write_csv(destination, **kwargs)

    def head(self, n: int = 5):
        """Return first n rows as a relation."""
        return self._require_df().limit(n)

    def describe(self):
        """Return summary statistics as a relation."""
        return self._require_df().describe()

    def select(self, columns):
        """Select columns."""
        return self._require_df().project(", ".join(_quote(c) for c in columns))

    def filter(self, condition):
        """Filter by a SQL boolean expression."""
        return self._require_df().filter(condition)

    def group_agg(self, by, aggs):
        """Group by `by` and aggregate {column: function name}."""
        keys = ", ".join(_quote(c) for c in by)
        measures = ", ".join(f"{f}({_quote(c)}) AS {_quote(c)}" for c, f in aggs.items())
        return self._require_df().aggregate(f"{keys}, {measures}", keys)

    def join(self, other, on, how="inner"):
        """Join with the data of another DuckDBDataFrame (same connection needed)."""
        cond = ", ".join(_quote(c) for c in on)
        return self._require_df().join(other.df, cond, how=how)

    def to_pandas(self, frame=None):
        """Return `frame` (or the loaded data) as a pandas DataFrame."""
        return (self._require_df() if frame is None else frame).df()
