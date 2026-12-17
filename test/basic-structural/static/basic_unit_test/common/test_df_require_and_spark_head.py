"""Dask `_require_df` returns the frame; PySpark head/describe return pandas, not None."""

import pytest

pytest.importorskip("dask.dataframe")
pytest.importorskip("pyspark")

from ai_platform.common.engine.df.dask_adapter import DaskDataFrame  # noqa: E402
from ai_platform.common.engine.df.pyspark_adapter import PySparkDataFrame  # noqa: E402


class _FakeSparkDF:
    """Stand-in for a Spark frame: records the calls, returns a marker from toPandas."""

    n = None

    def limit(self, n):
        self.n = n
        return self

    def describe(self):
        return self

    def toPandas(self):  # noqa: N802 - Spark's name
        return ("pandas", self.n)


def test_dask_require_df_returns_frame():
    adapter = DaskDataFrame()
    with pytest.raises(RuntimeError):
        adapter._require_df()  # pylint: disable=protected-access
    adapter.df = object()
    assert adapter._require_df() is adapter.df  # pylint: disable=protected-access


def test_pyspark_head_and_describe_return_pandas():
    adapter = PySparkDataFrame.__new__(PySparkDataFrame)  # no SparkSession (no JVM) needed
    adapter.df = _FakeSparkDF()
    assert adapter.head(3) == ("pandas", 3)
    adapter.df = _FakeSparkDF()
    assert adapter.describe() == ("pandas", None)
