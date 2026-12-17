"""Tests of the REST hardening: keys, 401/403, rate limit, body size, CORS (offline)."""
# pylint: disable=invalid-name,missing-function-docstring,redefined-outer-name,protected-access
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as server


@pytest.fixture
def client(monkeypatch):
    for name in (server.API_KEY_ENV, server.RATE_LIMIT_ENV, server.RATE_BURST_ENV):
        monkeypatch.delenv(name, raising=False)
    server._BUCKETS.clear()
    return TestClient(server.app)


def test_key_comparison_is_constant_time_function(monkeypatch):
    calls = []
    real = server.hmac.compare_digest
    monkeypatch.setattr(server.hmac, "compare_digest",
                        lambda a, b: calls.append(1) or real(a, b))
    assert server.key_is_valid("a", ["a", "b", "c"])
    assert len(calls) == 3                      # no early exit on the first match
    assert not server.key_is_valid("z", ["a", "b"])
    assert not server.key_is_valid("", [])


def test_comma_separated_keys(client, monkeypatch):
    monkeypatch.setenv(server.API_KEY_ENV, " one , two,,")
    assert server.configured_keys() == ["one", "two"]
    for key in ("one", "two"):
        assert client.get("/methods", headers={"X-API-Key": key}).status_code == 200
    assert client.get("/methods", headers={"X-API-Key": "three"}).status_code == 403


def test_401_missing_403_wrong(client, monkeypatch):
    monkeypatch.setenv(server.API_KEY_ENV, "k")
    missing = client.get("/methods")
    assert missing.status_code == 401 and missing.headers["www-authenticate"] == "ApiKey"
    assert client.get("/methods", headers={"X-API-Key": ""}).status_code == 401
    assert client.get("/methods", headers={"X-API-Key": "x"}).status_code == 403


def test_only_blank_key_variable_means_no_auth(client, monkeypatch):
    monkeypatch.setenv(server.API_KEY_ENV, " , ")
    assert client.get("/methods").status_code == 200


def test_token_bucket():
    bucket = server.TokenBucket(rate=1.0, burst=2.0, now=0.0)
    assert bucket.take(0.0) == 0.0 and bucket.take(0.0) == 0.0
    assert bucket.take(0.0) == pytest.approx(1.0)
    assert bucket.take(1.0) == 0.0              # refilled one token


def test_rate_limit_429_and_per_client(client, monkeypatch):
    monkeypatch.setenv(server.RATE_LIMIT_ENV, "60")
    monkeypatch.setenv(server.RATE_BURST_ENV, "2")
    assert client.post("/lcs", json={"a": "a", "b": "a"}).status_code == 200
    assert client.post("/lcs", json={"a": "a", "b": "a"}).status_code == 200
    limited = client.post("/lcs", json={"a": "a", "b": "a"})
    assert limited.status_code == 429 and int(limited.headers["retry-after"]) >= 1
    assert server.rate_limit_wait("another-client") == 0.0      # separate bucket


def test_rate_limit_throttles_wrong_keys(client, monkeypatch):
    monkeypatch.setenv(server.API_KEY_ENV, "k")
    monkeypatch.setenv(server.RATE_LIMIT_ENV, "60")
    monkeypatch.setenv(server.RATE_BURST_ENV, "1")
    assert client.get("/methods", headers={"X-API-Key": "x"}).status_code == 403
    assert client.get("/methods", headers={"X-API-Key": "y"}).status_code == 429


def test_rate_limit_off_with_zero(client, monkeypatch):
    monkeypatch.setenv(server.RATE_LIMIT_ENV, "0")
    assert all(client.get("/methods").status_code == 200 for _ in range(5))


def test_body_limit_matches_upload_limit(client, monkeypatch):
    monkeypatch.setenv("AIP_MAX_UPLOAD_MB", "1")
    too_big = b"x" * (2 * 1024 * 1024 + 10)
    r = client.post("/ocr", files={"file": ("a.png", too_big)})
    assert r.status_code == 413 and r.json()["detail"] == "request body too large"
    # a body within the limit is not refused by the size guard (the operation itself may fail)
    small = client.post("/lcs", json={"a": "ab", "b": "ab"})
    assert small.status_code == 200


def test_chunked_body_refused_with_411(client):
    def gen():
        yield b'{"a": "x", "b": "x"}'
    assert client.post("/lcs", content=gen(),
                       headers={"Content-Type": "application/json"}).status_code == 411


def test_cors_off_by_default(client):
    r = client.get("/methods", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_cors_explicit_origins_only():
    target = FastAPI()

    @target.get("/x")
    def _x():
        return {}
    assert configure_off(target) is False
    assert server.configure_cors(target, "http://localhost:3000, ") is True
    c = TestClient(target)
    ok = c.get("/x", headers={"Origin": "http://localhost:3000"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:3000"
    other = c.get("/x", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def configure_off(target):
    return server.configure_cors(target, "")


def test_cors_wildcard_refused():
    with pytest.raises(ValueError):
        server.configure_cors(FastAPI(), "*")
