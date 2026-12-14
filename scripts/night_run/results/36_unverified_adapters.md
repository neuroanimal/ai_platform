# 36_unverified_adapters

Status: partial (6 of 10 adapters verified live; 4 not verifiable, reasons below)
Start 2026-12-14 03:14, end about 03:35. Commit: 3fe8f91

## Verified live (Ollama qwen2.5:3b, one task through the adapter each; no adapter code change needed)
| adapter | package | venv |
|---|---|---|
| Haystack (framework) | haystack-ai 3.2.0 (already installed) | .venv.ai313 |
| Griptape | griptape 1.14.0 | .venv.ai313 |
| Outlines | outlines 1.3.3 (via ollama client) | .venv.ai313 |
| AutoGen | autogen-agentchat / autogen-ext 0.7.5 | .venv.ai-free |
| Semantic Kernel | semantic-kernel 1.48.0 (function object and (plugin, name) both work) | .venv.ai-free |
| Langroid | langroid 0.71.1 | .venv.ai-free |

Finding: Outlines returns a JSON string, not a parsed object; the docstring said "parsed", now corrected (code unchanged).
Docstrings updated with "Verified against <pkg> <version> on 2026-12-14". Tests added to
test_framework_adapters_live.py (3, pass in .venv.ai313) and test_free_venv_live.py (4, pass in .venv.ai-free).
doc/VERIFIED.md/.html regenerated from scripts/build_verified.py.

## Not verified
- AutoGPT: deliberate NotImplementedError adapter; PyPI "autogpt" is an unrelated 0.0.1 placeholder.
- Canopy: canopy-sdk does not resolve in .venv.ai313 and its sdist fails to build in .venv.ai-free (needs pkg_resources).
- Verba: goldenverba has no installable version in either venv.
- Embedchain: 0.1.128 resolves only in .venv.ai-free (58 packages, about 42 MB) but would downgrade langchain 1.6 to 0.3, langchain-openai, openai 2.x to 1.x, huggingface-hub, pydantic there; not installed. In .venv.ai313 only the obsolete 0.0.18 resolves.
Reasons recorded in the docstrings and VERIFIED rows.

## Packages installed
- .venv.ai313: griptape 1.14.0, outlines 1.3.3, genson, json-schema-to-pydantic, marshmallow-enum, schema (under 1 MB download).
  Back-End venv check (find -newer marker): nothing changed.
- .venv.ai-free (no pip.conf, no constraints): autogen-agentchat, autogen-ext, semantic-kernel, langroid and dependencies (about 120 MB download). Side effects there: protobuf 7.37.0 downgraded to 5.29 (autogen-core pin), rich 14.3.4 to 13.9.4 (now `textual 8.2.8 requires rich>=14.2.0` in pip check), googleapis-common-protos and tenacity changed. Not re-run: the CrewAI / AutoGluon tests of that venv after the downgrade.
- C: free space 156 GB before and after; no Docker used.

## Follow-ups
- Full test_free_venv_live.py re-run in .venv.ai-free after the downgrades: 14 passed (CrewAI, AutoGluon, langchain-openai still work). Only pip check complaint: textual vs rich.
- Embedchain would need its own venv (needs a decision on disk, about 42 MB download plus install).
- scripts/night_run/results/summary.md had uncommitted changes before this task; left untouched.
