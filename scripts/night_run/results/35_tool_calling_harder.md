# 35_tool_calling_harder

- Status: done
- Start 03:03, end about 03:25 (2026-12-14)
- Done: `code/common/framework/tool_probe_hard.py` (five tools: calculator, lookup, two decoys
  weather and translate, fetch_report that raises; four cases two_tools, wrong_tool, tool_error,
  no_tool; judged on the call log and the answer), `scripts/benchmarks/tool_calling_hard.py`
  (LangChain, LangGraph, OpenAI Agents SDK, PydanticAI, Google ADK x 5 Ollama models = 100 runs,
  180 s per case alarm), unit test `test/basic-structural/test_tool_probe_hard.py` (3 passed).
- Report: `doc/report/benchmarks/2026-12-14/tool_calling_hard.html`, `.md`, `.jsonl`.
- Result: best small model qwen3:4b-instruct (20/20 right tool, 16/20 answers); qwen2.5:3b close and
  faster; llama3.1:8b and llama3.2:3b worst (needless tool calls, decoy picked). tool_error: four
  frameworks let the exception escape by default, only OpenAI Agents SDK hands it to the model.
- Decisions: tool_error left at framework defaults on purpose (that is the finding); ADK included.
- Skipped: repeated runs per cell; framework error handlers switched on (in TODO.md).
- Pylint: 10.00 apart from `no-name-in-module` on `ai_platform.common` imports, which pylint reports
  for every file in the repo when run from outside the installed package (not checked further).
- Packages installed: none. Nothing pulled. Docker not used. Network not used. `/mnt/c` 156 GB free.
- Back-End venv untouched.
- Commit: ed2f965
