# 22_langfuse_live - result

Status: **done**. Start 22:13, end about 22:25 (2026-12-13).

## What was done
- The official `docker-compose.yml` of Langfuse (downloaded to `/tmp/lf22`) is now v4 (images from
  `docker.langfuse.com`, ClickHouse 26.3, no v3 tags), so it was adapted to the pulled v3 images:
  `langfuse/langfuse:3`, `langfuse/langfuse-worker:3`, `clickhouse/clickhouse-server:25.8`,
  `postgres:16-alpine`, `redis:7-alpine`. Containers are named `aip-lf-*` and only the web port is
  published (127.0.0.1:3000). Copy of the compose file: `scripts/night_run/results/22_langfuse_compose.yml`
  (keys as `${PK}` / `${SK}`). Start: `PK=... SK=... docker compose -p aip-lf up -d`.
- Org, project, user and the API key pair were created headlessly with `LANGFUSE_INIT_*`.
- MinIO: `minio/minio` no longer exists on Docker Hub and `quay.io/minio/minio` answers 401; the
  image the official compose uses, `cgr.dev/chainguard/minio`, was pulled and works.
- **Defect found and fixed in `code/common/evaluation/langfuse_adapter.py`**: with langfuse SDK 5.3.0
  the trace and spans arrive on a v3 server, but the scores are lost without any exception: the SDK
  thread posts a batch to `POST /api/public/scores`, v3 answers 400 ("Invalid request data, expected
  object") and the SDK only logs it. Fix: new option `score_transport` ("ingestion" | "sdk").
  The adapter now posts scores with one synchronous request to `/api/public/ingestion`
  (accepted by v3 and v4) and raises `EvaluationError` when Langfuse rejects them. Default is
  "ingestion" when the adapter builds its own client, "sdk" when a client is passed in (the existing
  fake-client unit tests keep their meaning).
- New live test `test/functional/integration_test/test_langfuse_live.py`: sends an evaluation, then reads
  the trace, the 3 spans (root plus one per example) and the scores back through the public REST API.
  Skips when Langfuse is unreachable, keys are missing, or `langfuse` is not installed. Keys come from the
  environment or from `.env`.
- `.env` (gitignored, not committed) holds `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`,
  `LANGFUSE_HOST=http://127.0.0.1:3000`. Note: the keys are valid only for a stack started with the same
  `LANGFUSE_INIT_*` values; after the containers were removed (`down -v`) the test skips.
- Containers and volumes removed at the end (`docker ps -a | grep aip-lf` is empty).

## Tests
- `test_langfuse_live.py` 1 passed (with env vars and with `.env` only);
  `test_evaluation_observability.py` 6 passed.
- Pylint: only import-error noise of the `ai_platform` package name outside the package (same for the
  untouched modules); no other findings.

## Skipped / notes
- No package installed. Back-End venv untouched.
- I first created `.env` as a copy of `.env.example`; DeepEval then crashed at exit because the empty
  `AZURE_OPENAI_ENDPOINT=` is read from `.env` in the working directory and is not a valid URL. `.env` now
  contains only the Langfuse lines. Worth fixing in `.env.example` (see follow-ups).

## Follow-ups
- `.env.example`: empty `AZURE_OPENAI_ENDPOINT=` breaks DeepEval when copied verbatim to `.env`.
- Langfuse v4 server: not tested (only v3 images were available); ingestion endpoint is documented as
  still supported.
- SDK-side: report upstream that v3 servers silently drop scores from SDK 5.x.

Commit: see `git log` (feat(evaluation) commit and chore(night-run) commit).
