# Tutorial 1: tabular classification, end to end

Split the data, cross-validate, tune with a grid and with Optuna, compare with AutoML and explain
the model with SHAP. The data is scikit-learn's breast-cancer set (569 patients, 30 numbers each),
so nothing is downloaded. Needs `.venv.ai313`; no server, no network.

Run it: `python scripts/run_tutorial.py doc/tutorials/01_tabular_classification.md` executes every
block top to bottom and writes the real output under it. Random seeds are fixed; times and
last-digit scores can differ a little between machines.

## 1. Data and split

`train_validation_test_split` takes fractions of the WHOLE set; `stratify=True` keeps the class
proportions in every part.

```python
from sklearn.datasets import load_breast_cancer
from ai_platform.backend.service_layer.ai_algorithms.supervised import train_validation_test_split

data = load_breast_cancer()
X, y = data.data, data.target
split = train_validation_test_split(X, y, test_size=0.2, stratify=True, random_state=0)
print("train", split.X_train.shape, "test", split.X_test.shape, "positive share", round(y.mean(), 2))
```

```text
train (455, 30) test (114, 30) positive share 0.63
```

## 2. A baseline and cross-validation

A scaled SVM is a strong baseline here. Cross-validation uses only the training part; the test
part stays untouched until the end.

```python
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from ai_platform.backend.service_layer.ai_algorithms.supervised import cross_validate_model

svm = make_pipeline(StandardScaler(), SVC())
cv = cross_validate_model(svm, split.X_train, split.y_train, n_splits=5, random_state=0)
print("5-fold CV:", {k: round(v, 3) for k, v in cv.mean.items()})
print("per fold :", cv.scores["score"].round(3))
```

```text
5-fold CV: {'score': 0.974}
per fold : [0.967 0.978 0.967 0.967 0.989]
```

## 3. Grid search and Optuna

Both score by cross-validation on the training part and refit the best model on all of it.
Parameters of a pipeline step are written `<step>__<name>`.

```python
from ai_platform.backend.service_layer.ai_algorithms.supervised import grid_search
from ai_platform.backend.service_layer.ai_algorithms.supervised.model_selection import optuna_search

grid = grid_search(svm, {"svc__C": [0.1, 1, 10, 100], "svc__gamma": [0.001, 0.01, 0.1]},
                   split.X_train, split.y_train, random_state=0)
print("grid  :", grid.best_params, round(grid.best_score, 3))

opt = optuna_search(svm, {"svc__C": ("log", 0.01, 1000), "svc__gamma": ("log", 1e-4, 1)},
                    split.X_train, split.y_train, n_trials=25, random_state=0)
print("optuna:", {k: round(v, 4) for k, v in opt.best_params.items()}, round(opt.best_score, 3))
```

```text
grid  : {'svc__C': 100, 'svc__gamma': 0.001} 0.982
optuna: {'svc__C': 89.0969, 'svc__gamma': 0.0007} 0.98
```

The grid tries 12 combinations; Optuna looks at 25 points of a continuous range. On a problem this
easy both land at about the same score, which is the honest outcome: tuning pays when the
baseline is weak.

## 4. AutoML for comparison

`AutoML` hides the backend (FLAML, MLJAR, H2O, AutoGluon, scikit-learn fallback). The fallback
needs nothing installed and returns a leaderboard.

```python
from ai_platform.backend.service_layer.ai_algorithms.automl import AutoML, available_backends

print("backends here:", available_backends())
with AutoML(backend="sklearn", random_state=0) as automl:
    res = automl.fit(split.X_train, split.y_train, time_budget_s=30)
    print("best:", res.best_model)
    for e in res.leaderboard:
        print(f"  {e.model:20s} {e.score:.3f}")
    automl_pred = automl.predict(split.X_test)   # predict inside the block: leaving it shuts the backend down
```

```text
backends here: ['flaml', 'mljar', 'h2o', 'sklearn']
best: logistic_regression
  logistic_regression  0.974
  gradient_boosting    0.963
  random_forest        0.958
  knn                  0.956
  decision_tree        0.930
```

## 5. The test set, once

Only now the held-out part is used, for the models compared above.

```python
import numpy as np
from sklearn.metrics import accuracy_score

print("tuned SVM (grid)  :", round(accuracy_score(split.y_test, grid.best_estimator.predict(split.X_test)), 3))
print("tuned SVM (optuna):", round(accuracy_score(split.y_test, opt.best_estimator.predict(split.X_test)), 3))
print("AutoML best       :", round(accuracy_score(split.y_test, automl_pred), 3))
print("always majority   :", round(float(np.mean(split.y_test == np.bincount(split.y_train).argmax())), 3))
```

```text
tuned SVM (grid)  : 0.974
tuned SVM (optuna): 0.974
AutoML best       : 0.982
always majority   : 0.632
```

## 6. SHAP: which features drive the answer

SHAP needs a tree or linear model for a fast exact answer, so a random forest is explained here.
`feature_importance` is the mean absolute SHAP value per feature.

```python
from sklearn.ensemble import RandomForestClassifier
from ai_platform.backend.service_layer.ai_algorithms import ExplainableAI

forest = RandomForestClassifier(n_estimators=100, random_state=0).fit(split.X_train, split.y_train)
expl = ExplainableAI().shap_explanation(forest, split.X_train, split.X_test[:60],
                                        feature_names=list(data.feature_names))
imp = np.asarray(expl.feature_importance).ravel()
for i in imp.argsort()[::-1][:5]:
    print(f"{data.feature_names[i]:25s} {imp[i]:.3f}")
```

```text
worst concave points      0.068
worst perimeter           0.066
worst radius              0.054
worst area                0.053
mean concave points       0.050
```

Features at the top are those whose values move the prediction most; if one of them is an
identifier or a leak in your own data, this is where it shows.
