Pre-existing defects found by task 01 in `ai_algorithms/explainable_ai/explainable_ai.py`:
LIME `lime_explanation` crash, `build_scm` with the deprecated pgmpy `BayesianNetwork`
(use `DiscreteBayesianNetwork` / the current pgmpy API), the PC FutureWarning at run time; and
Pylint 8.17/10 (bare except, names). Reproduce each with a failing test first, then fix;
Pylint 10.00/10 (file-level disables only for sklearn naming conventions). Keep every comment.
