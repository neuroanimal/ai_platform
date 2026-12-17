# 67_import_perf

Status: done (partial scope, see below). Start 04:01, end about 04:15.

## Measurement (`import ai_platform.backend.service_layer.ai_algorithms`, .venv.ai313)
| | before | after |
|---|---|---|
| wall time | 2.23 s | 1.35 s |
| max RSS | 270 MB | 204 MB |
| modules in sys.modules | 2486 | not recorded |

Already absent before: torch, tensorflow, transformers, spacy, pgmpy, sentence_transformers, umap, deap, rdflib.
Subpackages: importing any subpackage runs the parent `__init__`, so each costs the same as the whole
package (1.8 to 2.0 s before); a per-subpackage figure is therefore not meaningful.

## Changed
`time_series/time_series_forecasting.py`: `prophet` (which pulled pandas, matplotlib, plotly) and
`statsmodels` were imported eagerly. They are now detected with `installed()` and imported with
`require()` when `prophet()`, `arima()` or `sarima()` runs. `Prophet`, `ARIMA`, `SARIMAX`,
`PROPHET_AVAILABLE`, `STATSMODELS_AVAILABLE` remain module attributes, so existing monkeypatching
tests pass (29 passed, 1 xfailed). Real `arima()` run checked. pandas is now a TYPE_CHECKING import.

## Test
`test/functional/integration_test/test_ai_algorithms_import_lazy.py`: fresh interpreter, asserts none of
torch, tensorflow, transformers, spacy, pgmpy, prophet, statsmodels is loaded. Passes.

## Not done
scikit-learn (about 1 s of the remaining 1.35 s), scipy and pandas are still imported eagerly:
`supervised/*`, `unsupervised` import sklearn at module level and `perceptron.py`/`rvm.py` subclass
sklearn base classes, so making them lazy changes module attributes (`SKLEARN_AVAILABLE`, class names)
used by tests. Follow-up: lazy `__getattr__` in `ai_algorithms/__init__.py` (PEP 562), with the
tests adjusted. Pylint of the edited file is not 10: pre-existing items (naming `X`, import order).

Packages installed: none. Back-End venv untouched.
Commit: 7c564d8
