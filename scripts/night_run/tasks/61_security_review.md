Security review of everything exposed to input: REST API, MCP server, Streamlit app, CLI, browser
chat tools, document loaders (MarkItDown, URLs), pickle loading (Polyglot, joblib models), subprocess calls
(OCR, LaTeX, ffmpeg-style adapters), SPARQL/Wikimedia helpers.
Check: path traversal and file-size limits on uploads, SSRF on URL inputs (block private/loopback ranges
unless explicitly allowed), shell injection (list-form subprocess only), unsafe deserialization, secrets in
logs or error messages, request timeouts. Fix with tests for each finding. Write `doc/SECURITY.md`
(findings, fixes, what remains local-only by design).