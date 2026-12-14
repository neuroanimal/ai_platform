# 34_wire_access

- Status: done
- Start / end: 2026-12-14 02:48 / 03:03 (CET)
- Commit: 093dcdb (feat), result file in a second commit (chore)
- Packages installed: none (no pip, no Docker, no network, no downloads). Back-End venv untouched.

## Done
- `ai_algorithms/operations.py`: new functions `greedy_select`, `knapsack`, `lcs`, `viterbi`,
  `perceptron`, `rnn`, `clip`, `simclr`, `pii`, `documents` and `load_json` (JSON text or `@file`);
  `format_plain` knows the new commands. One code path for CLI, MCP and REST.
- CLI (`ai_algorithms_cli`): subcommands greedy, knapsack, lcs, viterbi, perceptron, rnn, clip, simclr,
  pii (`--anonymize`, `--operator`, `--entities`), documents. Data as JSON text or `@file.json`.
- MCP server: 10 new tools (same names, `greedy_select` for greedy).
- REST: POST /greedy /knapsack /lcs /viterbi /perceptron /rnn /simclr /pii (JSON), /clip (multipart
  images, temp files removed), /documents (multipart upload). `/kg-query` etc. unchanged.
- REST API key: HTTP middleware; with `AIP_REST_API_KEY` set every request (also /docs, /openapi.json)
  needs `X-API-Key` (constant-time compare, 401 otherwise); read on each request; unset = as before.
  Default bind stays 127.0.0.1. Tests for both modes.
- Streamlit: pages "PII" and "Documents" only (as asked).
- `LiteLLMAdapter` (add-only): `base_url` alias of `api_base` (empty ignored), `list_models()`
  (config `models` or env `AIP_LITELLM_MODELS`), `stream_chat()` (chat service and benchmark runner
  need it; the adapter had none). Added to chat_service `PROVIDERS` (id `litellm:<model>`, e.g.
  `litellm:ollama/qwen2.5:0.5b`) and to `PROVIDERS` and `JUDGE_PROVIDERS` of `llm_benchmark_cli`.
- `.env.example`: every placeholder commented out (`# NAME=`); added commented `AIP_REST_API_KEY`,
  `AIP_LITELLM_MODELS`. `instructor --no-deps` (jiter pin) exception recorded in `PYTHON_VERSIONS.md`.
- README and TODO.md updated.

## Tests
- New: `backend/test_ai_algorithms_wiring.py` (operations, CLI, MCP, REST, API key both modes),
  `common/test_litellm_chat_provider.py`, 2 Streamlit AppTest cases; two exact-set tests (REST paths, MCP tools) extended.
- Real (no fakes): knapsack, LCS, Viterbi, perceptron, greedy selection, RNN and SimCLR (torch, tiny),
  PII (Presidio), documents (HTML via MarkItDown). Fakes: CLIP model, LiteLLM `completion`.
- Run: 300 passed in `basic_unit_test/backend` + litellm/gateway tests + architecture rule; 1 failure
  `test_automl.py::test_h2o_classification` inside the `-n 8` run (JVM in a parallel worker, known
  rule); run alone it passes (40 s).
- Pylint 10.00/10 on the changed files (file-level disables for `invalid-name` of `X` and
  `too-many-positional-arguments` in operations and MCP, as elsewhere in the project).

## Not verified / skipped
- Real CLIP model not run (would download ~600 MB; metered network). Real PDF not converted.
- MCP not registered in a real kiro-cli session; LiteLLM not run against a real Ollama in chat UI or benchmark.
- API key is a bare shared secret (no TLS, no rate limit).
- Chat agent tools (`algorithm_tools`) were not extended with the new operations (not asked).

## Follow-ups
- Live test of /clip with a cached CLIP model; chat UI run with `AIP_LITELLM_MODELS=ollama/qwen2.5:0.5b`.
