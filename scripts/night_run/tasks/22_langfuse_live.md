Langfuse live (Docker images are already pulled: langfuse/langfuse:3, langfuse/langfuse-worker:3,
clickhouse/clickhouse-server:24.8 or 25.8, postgres:16-alpine, redis:7-alpine; MinIO may need pulling).
- Start the Langfuse v3 stack from its official docker-compose (download it to /tmp/lf22, rename
  containers to `aip-lf-*`, set `LANGFUSE_INIT_*` env vars to create an org, project and an API key pair
  headlessly). Use the already-pulled image tags; do not pull `latest` again.
- Run `code/common/evaluation/langfuse_adapter.py` against it: send a trace with spans and a score,
  read it back through the Langfuse API, assert it arrived. Fix the adapter where needed; live test in
  `test/functional/integration_test/` that skips when Langfuse is not reachable.
- Write the generated local keys and `LANGFUSE_HOST=http://127.0.0.1:3000` into `.env` (gitignored;
  create it from `.env.example` if missing; never commit `.env`). Stop and remove the containers at the end.
