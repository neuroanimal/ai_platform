# 26_gemini_and_paid_llm_status

Status: done. Start 01:19, end about 01:30 (2026-12-14). Packages installed: none.

## Gemini finding
The adapter and the key are fine. The 404 came from the model id, not from the endpoint or the `AQ.` key type.
- `GET v1beta/models` (free) returns 70 models and does not list `gemini-2.5-flash-lite` for generation.
  The `countTokens` 404 says: "This model models/gemini-2.5-flash-lite is no longer available to new users.
  Please update ... to models/gemini-3.5-flash-lite".
- The key works with header `x-goog-api-key` (native) and with `Authorization: Bearer` on the
  OpenAI-compatible endpoint. `Authorization: Bearer` on the native endpoint gives 401.
- `countTokens` on `gemini-3.5-flash-lite`: 200 (free).
- 1 billed call (of 3 allowed): `v1beta/openai/chat/completions`, model `gemini-3.5-flash-lite`, "Say OK",
  max_tokens 3: HTTP 200. `content` was empty, `finish_reason: length`, completion_tokens 0: the model
  spends the 3 tokens on thinking. Use a larger `max_tokens` (about 64) for a real answer.
- Listed models that support generateContent include gemini-flash-latest, gemini-flash-lite-latest,
  gemini-2.5-pro, gemini-2.5-flash, gemini-3.5-flash, gemini-3.5-flash-lite, gemini-3.1-flash-lite.
No change to `google_adapter.py` was needed; callers must pass a listed `model`.

## Added
`api_keys_cli --live` (opt-in): one completion per provider, "Say OK", max_tokens 3, verdict from
`classify_live`: ok / no credits / auth / model not found / rate limit / error / connection error.
Billing (402, or 400/403/429 with credit, balance, quota, subscription wording) is told apart from auth
(401, other 403). Model override: `AIP_LIVE_MODEL_<VARIABLE>`. The key is never printed.
Tests: 3 new in `test/basic-structural/static/basic_unit_test/common/test_api_keys_cli.py` (6 pass,
fakes only, no network). Pylint 10.00/10 on `api_keys_cli.py`.
`--live` was NOT run against the other providers tonight (task says do not call the four billing ones again).

## Status table (2026-12-14)
| provider | status |
|---|---|
| Cohere command-r7b-12-2024 | works (from task) |
| Gemini gemini-3.5-flash-lite | works, 200; the old id gemini-2.5-flash-lite is retired for this key |
| OpenAI | 429 no credits (billing) |
| Anthropic | 400 credit balance (billing) |
| DeepSeek | 402 insufficient balance (billing) |
| Mistral | 402 needs subscription (billing) |

## Follow-ups
- The default Anthropic live model `claude-3-5-haiku-latest` and xAI/Together/DashScope defaults are
  unverified guesses; override with `AIP_LIVE_MODEL_*` if one returns "model not found".
- Check other places that hard-code `gemini-2.5-flash-lite` (none found in code; only this task file).
