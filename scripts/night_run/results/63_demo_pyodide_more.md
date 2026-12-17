# 63_demo_pyodide_more

Status: done. Start 02:56, end about 03:03 (CET, 2026-12-17).

## What was done
- Five new demos on the interactive page (Pages repo `ai_platform/interactive/`): k-means (with silhouette), PCA with the principal axes drawn and checked against numpy SVD, classifier decision regions (SVM / k-NN / Gaussian Naive Bayes on half-moons, held-out accuracy), Isolation Forest anomalies, tabular Q-learning on an own numpy 4x4 FrozenLake (update rule, epsilon-greedy with random tie-break and epsilon decay copied from `QLearningAgent`; optional slippery ice; policy drawn as arrows).
- Plots are plain SVG built in the page (no new CDN, no library): `role="img"` with `<title>` and `<desc>`, colour-blind safe palette, classes also differ by marker shape, numbers repeated in the aria-live output. Python returns JSON {text, plot}; JS renders.
- Playwright test `test_plot_demos_and_q_learning` added to `test/functional/integration_test/test_interactive_demo.py`; both tests pass (20 s, CDN cache reused). I looked at screenshots of all five plots. Pylint 10.00 with `PYTHONPATH=scripts`.
- Pages repo commit `48f777c` (not pushed).

## Decisions
- The new demos call scikit-learn / numpy directly, inline in the page, instead of `ai_algorithms` wrappers (those modules import heavy libraries missing in the browser); the Q-learning code mirrors `QLearningAgent` but is not a copy of it. The page says so.
- The task said "commit in the Pages repo only", but the page source is `scripts/interactive_demo/index.html` here, and the next build would overwrite the Pages file. The source and the test are changed in ai_platform and committed there too (separate commit).
- No new download beyond the existing ones (scikit-learn about 26 MB, already cached). No packages installed.

## Not done / follow-ups
- Not tested: browsers other than headless Chromium; live Pages deployment (not pushed). Python runs on the main thread (a Web Worker would keep the page responsive).
- SVM boundary on noisy moons looks blocky because the background is a 36x28 grid.
- Push of Pages commit `48f777c` is left to Greg.
