Documentation after the 2026-12-12..14 work.
- README.md: one coherent overview of what exists now (ai_algorithms modules, CLIs, MCP server, REST API,
  Streamlit app, adapters verified live vs not), each with one command. Remove claims that are not true.
  Keep it concise; link to module READMEs and PYTHON_VERSIONS.md instead of repeating them.
- A verification matrix `doc/VERIFIED.md` + `.html`: every adapter/module, verified live / with fakes
  only / not verified, date, venv - built from the night-run result files and the tests (no guessing;
  mark unknown as unknown).
- Update TODO.md: tick what the night runs finished, keep only open items, keep the order agreed.
