TODO "Open points": REST API hardening (local by design, but make the key check proper):
constant-time comparison of `X-API-Key`, keys from `AIP_REST_API_KEY` (comma-separated allowed), 401 vs 403
semantics, rate limit per client (in-memory token bucket, configurable), request size limit consistent with
the upload limits from task 61, CORS off by default. Tests for each; update doc/SECURITY.md.