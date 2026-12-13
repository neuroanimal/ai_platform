"""Same relational operations on every DataFrame engine, results compared.

Operations: load CSV, normalize column names, filter, group-by aggregate,
join, convert to pandas. pandas is the reference; polars, dask, duckdb, ibis
and pyspark must give the same rows. An engine whose library is missing is
skipped (PySpark also needs Java).
"""
# pylint: disable=redefined-outer-name,no-member,invalid-name,missing-function-docstring,import-outside-toplevel
import importlib
import shutil

import pandas as pd
import pytest

PKG = "ai_platform.common.engine.df"
ENGINES = {
    "pandas": ("pandas_adapter", "PandasDataFrame", "pandas"),
    "polars": ("polars_adapter", "PolarsDataFrame", "polars"),
    "dask": ("dask_adapter", "DaskDataFrame", "dask.dataframe"),
    "duckdb": ("duckdb_adapter", "DuckDBDataFrame", "duckdb"),
    "ibis": ("ibis_adapter", "IbisDataFrame", "ibis"),
    "pyspark": ("pyspark_adapter", "PySparkDataFrame", "pyspark"),
}

# header cells carry spaces on purpose: normalize() must strip them
ORDERS = (
    "order_id, cust, amount\n"
    "1,a,10\n2,b,25\n3,a,40\n4,c,5\n5,b,60\n6,d,15\n"
)
CUSTOMERS = "cust,country\na,PL\nb,SE\nc,DE\n"


@pytest.fixture(scope="module")
def csv_files(tmp_path_factory):
    d = tmp_path_factory.mktemp("df_engines")
    (d / "orders.csv").write_text(ORDERS)
    (d / "customers.csv").write_text(CUSTOMERS)
    return str(d / "orders.csv"), str(d / "customers.csv")


@pytest.fixture(scope="module")
def spark():
    pytest.importorskip("pyspark")
    if shutil.which("java") is None:
        pytest.skip("Java not available for PySpark")
    from pyspark.sql import SparkSession
    session = (SparkSession.builder.appName("aip-df-test").master("local[2]")
               .config("spark.ui.enabled", "false")
               .config("spark.sql.shuffle.partitions", "2").getOrCreate())
    yield session
    session.stop()


def make(engine, spark_session):
    """Create two adapters of one engine (sharing a connection where needed)."""
    module, cls, lib = ENGINES[engine]
    pytest.importorskip(lib)
    klass = getattr(importlib.import_module(f"{PKG}.{module}"), cls)
    if engine == "pyspark":
        return klass(spark_session), klass(spark_session)
    if engine in ("duckdb", "ibis"):
        first = klass()
        return first, klass(first.con)
    return klass(), klass()


def canon(frame, sort_by):
    """Sort and normalise a pandas result so engines can be compared."""
    out = frame.sort_values(sort_by).reset_index(drop=True)
    out.columns = [c.lower() for c in out.columns]
    return out.astype({c: "float64" for c in out.columns
                       if pd.api.types.is_numeric_dtype(out[c])})


def run(engine, spark_session, csv_files):
    orders, customers = make(engine, spark_session)
    orders.load(csv_files[0])
    customers.load(csv_files[1])
    orders.normalize()
    customers.normalize()
    big = orders.to_pandas(orders.filter("amount > 10"))
    agg = orders.to_pandas(orders.group_agg(["cust"], {"amount": "sum"}))
    joined = orders.to_pandas(orders.join(customers, ["cust"]))
    return {"filter": canon(big, "order_id"),
            "agg": canon(agg, "cust"),
            "join": canon(joined, "order_id")}


@pytest.fixture(scope="module")
def reference(csv_files):
    return run("pandas", None, csv_files)


def test_reference_values(reference):
    assert reference["filter"]["order_id"].tolist() == [2, 3, 5, 6]
    assert dict(zip(reference["agg"]["cust"], reference["agg"]["amount"])) == {
        "a": 50, "b": 85, "c": 5, "d": 15}
    assert reference["join"]["country"].tolist() == ["PL", "SE", "PL", "DE", "SE"]


@pytest.mark.parametrize("engine", [e for e in ENGINES if e != "pandas"])
def test_engine_matches_pandas(engine, spark, csv_files, reference):
    result = run(engine, spark, csv_files)
    for op, expected in reference.items():
        got = result[op][list(expected.columns)]
        pd.testing.assert_frame_equal(got, expected, check_dtype=False, obj=f"{engine}.{op}")


@pytest.mark.parametrize("engine", list(ENGINES))
def test_save_roundtrip(engine, spark, csv_files, tmp_path):
    if engine == "pyspark":
        pytest.skip("Spark writes a directory of part files, not one CSV")
    adapter, _ = make(engine, spark)
    adapter.load(csv_files[0])
    adapter.normalize()
    out = tmp_path / "out.csv"
    adapter.save(str(out))
    assert len(pd.read_csv(out)) == 6
