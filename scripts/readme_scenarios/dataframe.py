import pandas as pd
from ai_platform.common.engine.df.pandas_adapter import PandasDataFrame  # also polars, dask, duckdb, ...

df = PandasDataFrame()
df.df = pd.DataFrame({"city": ["A", "A", "B"], "sales": [1, 2, 5]})
print(df.group_agg(["city"], {"sales": "sum"}))
