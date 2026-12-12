Point 4: make the ai_algorithms modules usable without writing Python.
- Add ONE CLI `code/backend/ui_layer/cli/ai_algorithms_cli.py` with subcommands:
  `ocr <image> [--engine] [--handwriting]`, `translate --source --target <text|-f file>
  [--backend]`, `zero-shot --labels a,b,c <text>`, `keywords <text|-f file>`,
  `analyze <text> [--language]` (spaCy + Morfeusz), `kg-query <ttl> <sparql>`.
  Output plain text by default, `--json` for machine output. Follow the style of the
  existing CLIs in that folder (argparse, `python -m ...`).
- Expose the same operations as tools of the browser chat agent: read
  `code/common/agent/tool.py`, `builtin_tools.py` and how `chat_server.py` registers
  tools; add the tools without breaking existing ones.
- Unit tests for the CLI argument handling (fast, no models) and one integration test
  per command that skips when the model is not cached.
