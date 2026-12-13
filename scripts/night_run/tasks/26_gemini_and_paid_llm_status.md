Paid LLM APIs - status on 2026-12-14 from `python -m ai_platform.backend.ui_layer.cli.api_keys_cli`
(free key checks) and one completion each ("Say OK", max_tokens 3):
- Cohere `command-r7b-12-2024`: works. OpenAI: 429 "no credits". Anthropic: 400 "credit balance".
  DeepSeek: 402 insufficient balance. Mistral: 402 needs subscription. These four are BILLING, not
  adapter defects - do NOT call them again tonight.
- Gemini: the key lists models (200) but `chat/completions` (OpenAI-compatible) AND native
  `models/gemini-2.5-flash-lite:generateContent` both return 404. The key starts with `AQ.`
  (not the usual `AIza`). Investigate with FREE calls only (model listing, `countTokens`, reading
  docs): which endpoint/auth this key type needs, which model ids are actually listed for it.
  At most 3 billed calls, prompt "Say OK", maxOutputTokens 3. Fix `google_adapter.py` if the
  adapter is wrong; otherwise record what the key needs.
- Add a `--live` option to `api_keys_cli` that makes exactly one such minimal completion per
  provider (opt-in, never default) and reports billing errors as "no credits" distinctly from
  auth errors. Unit-test the error mapping with fakes. Write the status table into the result file.
