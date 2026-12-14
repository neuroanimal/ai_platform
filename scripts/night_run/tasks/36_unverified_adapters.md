TODO: agent adapters verified only with stand-ins - AutoGen, Haystack (framework), Semantic
Kernel, Griptape, Langroid, Outlines, AutoGPT; RAG: Canopy, Embedchain, Verba.
For each: `pip install --dry-run --report` first and note the download size; install into
`.venv.ai313` if it resolves and adds under 300 MB, else into `.venv.ai-free` if it resolves there,
else record and skip. Disk: stop installing when `df -h /mnt/c` shows under 100 GB free.
Live test against Ollama (`qwen2.5:3b`) through the adapter; fix adapter mismatches; update each
docstring with "verified against <pkg> <version> on <date>" or the reason it is not.