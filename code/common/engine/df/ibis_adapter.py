"""
Adapter for Ibis with the DuckDB backend.
Filter conditions are SQL boolean expressions (e.g. "amount > 10"), ibis
deferred expressions (``_.amount > 10``) or callables on the table.
"""

from typing import Any, Optional

import ibis

from .base import BaseDataFrame


class IbisDataFrame(BaseDataFrame):
    """Adapter for ibis tables on a DuckDB connection."""

    def __init__(self, connection: Optional[Any] = None):
        self.con = connection if connection is not None else ibis.duckdb.connect()
        self.df: Optional[Any] = None

    def load(self, source: str, **kwargs):
        """Load a CSV file as an ibis table."""
        self.df = self.con.read_csv(source, **kwargs)

    def normalize(self) -> None:
        """Strip whitespace and quotes from column names."""
        df = self._require_df()
        self.df = df.rename({c.strip().strip('"').strip("'"): c for c in df.columns})

    def save(self, destination: str, **kwargs):
        """Write CSV."""
        self._require_df().to_csv(destination, **kwargs)

    def head(self, n: int = 5):
        """Return first n rows as a table expression."""
        return self._require_df().limit(n)

    def describe(self):
        """Return summary statistics of the numeric columns as pandas."""
        return self._require_df().to_pandas().describe()

    def select(self, columns):
        """Select columns."""
        return self._require_df().select(*columns)

    def filter(self, condition):
        """Filter by SQL string, deferred expression or callable."""
        df = self._require_df()
        if isinstance(condition, str):
            # a renamed/derived table has no name: expose it as a temporary view
            self.con.create_view("aip_filter_src", df, overwrite=True)
            return self.con.sql(f"SELECT * FROM aip_filter_src WHERE {condition}")
        return df.filter(condition)

    def group_agg(self, by, aggs):
        """Group by `by` and aggregate {column: function name}."""
        df = self._require_df()
        measures = {c: getattr(df[c], f)() for c, f in aggs.items()}
        return df.group_by(by).aggregate(**measures)

    def join(self, other, on, how="inner"):
        """Join with the data of another IbisDataFrame (same connection needed)."""
        return self._require_df().join(other.df, on, how=how)

    def to_pandas(self, frame=None):
        """Return `frame` (or the loaded data) as a pandas DataFrame."""
        return (self._require_df() if frame is None else frame).to_pandas()
