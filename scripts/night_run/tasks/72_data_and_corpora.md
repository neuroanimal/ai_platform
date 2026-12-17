TODO "Open points", no downloads beyond what is cached:
- pin `duckdb<2` in pyproject when ibis is used (extras), document why;
- SJP odmiany: parse the raw lines into (base form, forms) and expose a lookup; tests on a 50-line sample;
- `fetch_text` (trafilatura) - one live test against a stable public page (skip without network);
- the data-quality checker: optional great-expectations backend only if it is ALREADY installed, else note.