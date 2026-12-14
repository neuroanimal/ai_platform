"""Live test of the Langfuse adapter against a local Langfuse v3 stack.

Sends one evaluation (trace with a root span, one span per example and one score
per metric), then reads the trace and the scores back through the public REST API
and checks that they arrived. Keys come from ``LANGFUSE_PUBLIC_KEY``,
``LANGFUSE_SECRET_KEY`` and ``LANGFUSE_HOST`` (read from ``.env`` when present).
Skipped when the host is unreachable, the keys are missing or ``langfuse`` is
not installed.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

HOST = os.environ.get("LANGFUSE_HOST") or "http://127.0.0.1:3000"
QUESTIONS = ["What is the capital of France?", "How much is 17 times 23?"]
ANSWERS = ["Paris", "391"]
REFERENCES = ["Paris", "390"]


def _read_dotenv() -> dict:
    """Key=value pairs of the repository ``.env`` (comments stripped)."""
    path = Path(__file__).resolve().parents[3] / ".env"
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, _, value = line.partition("=")
                values[key.strip()] = value.split(" #")[0].strip()
    return values


def _credentials():
    """(host, public key, secret key) from the environment or ``.env``."""
    dotenv = _read_dotenv()
    def pick(name):
        return os.environ.get(name) or dotenv.get(name, "")

    return (pick("LANGFUSE_HOST") or HOST, pick("LANGFUSE_PUBLIC_KEY"),
            pick("LANGFUSE_SECRET_KEY"))


def _api(host, public, secret, path):
    """GET ``path`` of the Langfuse public API as parsed JSON; None on 404."""
    token = base64.b64encode(f"{public}:{secret}".encode()).decode()
    request = urllib.request.Request(f"{host}/api/public{path}",
                                     headers={"Authorization": f"Basic {token}"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        if exc.code == 410:
            pytest.skip("Langfuse Cloud removed the v1 read API (traces, scores, "
                        "observations) on 2026-11-16; the test must move to "
                        "/api/public/v2/observations and /v3/scores")
        raise


@pytest.fixture(name="stack")
def _stack():
    host, public, secret = _credentials()
    try:
        with urllib.request.urlopen(f"{host}/api/public/health", timeout=3):
            pass
    except OSError:
        pytest.skip(f"Langfuse not reachable at {host}")
    if not (public and secret):
        pytest.skip("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY not set")
    pytest.importorskip("langfuse")
    return host, public, secret


def _poll(function, timeout=90):
    """Call ``function`` until it returns something truthy (ingestion is asynchronous)."""
    deadline = time.time() + timeout
    value = function()
    while not value and time.time() < deadline:
        time.sleep(3)
        value = function()
    return value


def test_trace_spans_and_scores_arrive(stack):
    from ai_platform.common.evaluation.langfuse_adapter import LangfuseAdapter
    host, public, secret = stack
    adapter = LangfuseAdapter()
    adapter.initialize({"public_key": public, "secret_key": secret, "host": host,
                        "metrics": ["exact_match"]})
    name = f"aip-live-{int(time.time())}"
    result = adapter.evaluate(ANSWERS, REFERENCES, questions=QUESTIONS, trace_name=name)
    adapter.shutdown()
    trace_id = result["trace_id"]
    assert trace_id

    trace = _poll(lambda: _api(host, public, secret, f"/traces/{trace_id}"))
    assert trace, "trace did not arrive"
    assert trace["name"] == name
    def spans():
        found = (_api(host, public, secret, f"/traces/{trace_id}") or {}).get("observations", [])
        return found if len(found) >= 3 else None

    observations = _poll(spans)
    assert observations, "spans did not arrive"
    names = {o["name"] for o in observations}
    assert {"example-0", "example-1", name} <= names

    scores = _poll(lambda: _api(host, public, secret,
                                f"/v2/scores?traceId={trace_id}")["data"])
    assert scores, "scores did not arrive"
    by_name = {s["name"]: s["value"] for s in scores}
    for metric, value in result["metrics"].items():
        assert by_name[metric] == pytest.approx(float(value))
