# 15_todo_concepts

- Status: done (all six concepts)
- Start 2026-12-13 11:29, end 11:39 (CET)
- Commit: 529d48d (code, tests, TODO.md)

## Done
- (z7) `supervised/perceptron.py`: `RosenblattPerceptron` (own, one-vs-rest, `converged_`, `n_updates_`) and `sklearn_perceptron`.
- (z4) `deep_learning/rnn.py`: `RNNClassifier` (rnn / gru / lstm, ragged sequences via packing).
- (o, r) new `ai_algorithms/algorithms/`: `greedy_forward_selection`, `knapsack_greedy`, `knapsack_dp`, `lcs`, `viterbi`.
- (z6) `deep_learning/clip.py`: `CLIPEncoder.classify` (zero-shot) and `.search` (text to image). Model `openai/clip-vit-base-patch32` downloaded to the HF cache (only `pytorch_model.bin`, 605 MB; the repo has no safetensors).
- (z) `deep_learning/simclr.py`: `SimCLR` + `nt_xent_loss`. Measured on digits (1200 train, 597 test, 15 epochs, no labels in pre-training): linear probe 0.93 against 0.82 for an untrained (random) encoder.
- Exported in `ai_algorithms/__init__.py`; TODO.md items ticked with open points.

## Tests
- `test/basic-structural/static/basic_unit_test/backend/test_concepts.py` (17 tests, pass; includes brute-force check of the knapsack DP, the Wikipedia Viterbi example, XOR non-convergence).
- `test_ai_algorithms_models.py::test_clip_...` (integration, skips without the model; passed with it).
- Optional-imports and architecture rule tests pass. Pylint 10.00/10 on all new source files.

## Decisions / limits
- Decision: SimCLR test requires accuracy > 0.85 and > untrained encoder, not just above chance.
- CLIP verified only on synthetic colour images (red/green/blue), not on real photos.
- Not wired into the CLI / MCP server / Streamlit.
- Packages installed: none. Docker not used. Back-End venv untouched.
- Not committed: other tasks' files (`automl/`, `test_automl.py`, `summary.md`).
