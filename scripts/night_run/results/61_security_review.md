# 61_security_review

Status: done
Start: 2026-12-17 02:17, end: 02:38

## Done
Reviewed all input-facing code (REST, MCP, Streamlit, CLI, chat, loaders, pickle, subprocess,
SPARQL/Wikimedia). 11 findings, each fixed with a test; details in doc/SECURITY.md.
New helper code/common/util/safe_input.py; tests test/basic-structural/test_security_input.py (32).
Main ones: SSRF in fetch_text/to_markdown (also file:// and data:), SPARQL SERVICE/FROM (reachable by
the chat agent's LLM-written queries), unbounded uploads, secrets echoed in error text,
torch.load without weights_only.

## Decisions
- A private/loopback URL is refused unless AIP_ALLOW_PRIVATE_URLS=1 (env) or allow_private=True.
- joblib cannot be made safe: optional expected_sha256 on load_model, documented.
- Existing test test_fetch_text_rejects_non_http_and_wraps_errors changed on purpose: loopback is now
  a ValueError; the RuntimeError case runs with the allow env set.

## Skipped
- pip-audit (needs network, metered). DNS-rebinding time-of-check gap and eval in tool_probe
  calculator (** DoS) left as open items in doc/SECURITY.md.
- Streamlit upload limit left to Streamlit config.

## Tests
test/basic-structural: 803 passed, 5 failed - the 5 fail without my changes too (shutil.which
mock lacks the path= argument in test_speech_adapters / test_tool_adapters; verified with git stash).
test_interfaces_live + test_wikimedia_live: 6 passed.

Packages installed: none. Commit: 0f700de
Follow-ups: fix the 5 pre-existing which-mock failures; run pip-audit when on an unmetered network.
