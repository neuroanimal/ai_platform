"""Live integration test of the n8n adapter (round trip through a real n8n).

Scenario: deploy a workflow ``Webhook -> HTTP Request``; the HTTP Request node
calls back a small local server started by the test; the adapter triggers the
webhook and the answer must contain what the local server returned. Skipped
when n8n is not reachable or no API key can be obtained.

The API key comes from ``N8N_API_KEY``; otherwise the test creates it headlessly
through n8n's internal REST API (owner setup or login, then ``POST /rest/api-keys``)
with the owner given by ``AI_PLATFORM_N8N_EMAIL`` / ``AI_PLATFORM_N8N_PASSWORD``.

    AI_PLATFORM_N8N_URL   default http://127.0.0.1:5678

Server used when the test was written (container name ``aip-n8n``; the
``--add-host`` lets the container reach the test's local server)::

    docker run -d --name aip-n8n -p 127.0.0.1:5678:5678 \\
        --add-host=host.docker.internal:host-gateway \\
        -e N8N_SECURE_COOKIE=false -e N8N_PUBLIC_API_DISABLED=false \\
        -e N8N_DIAGNOSTICS_ENABLED=false n8nio/n8n
"""

import http.cookiejar
import json
import os
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ai_platform.common.lowcode.n8n_adapter import N8nAdapter
from ai_platform.common.lowcode.lowcode_support import LowCodeError

URL = os.environ.get("AI_PLATFORM_N8N_URL", "http://127.0.0.1:5678").rstrip("/")
EMAIL = os.environ.get("AI_PLATFORM_N8N_EMAIL", "night@example.com")
PASSWORD = os.environ.get("AI_PLATFORM_N8N_PASSWORD", "NightRun2026x")


def _json_request(opener, method, path, payload=None):
    """Send a JSON request to n8n with ``opener`` (cookie jar) and decode the answer."""
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(URL + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    with opener.open(request, timeout=20) as response:
        return json.loads(response.read() or b"null")


def _obtain_api_key():
    """Return an API key from the environment or create one headlessly; None if impossible."""
    if os.environ.get("N8N_API_KEY"):
        return os.environ["N8N_API_KEY"]
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        try:
            _json_request(opener, "POST", "/rest/owner/setup", {
                "email": EMAIL, "firstName": "Night", "lastName": "Run", "password": PASSWORD})
        except urllib.error.HTTPError:
            pass  # owner exists already
        _json_request(opener, "POST", "/rest/login",
                      {"emailOrLdapLoginId": EMAIL, "password": PASSWORD})
        created = _json_request(opener, "POST", "/rest/api-keys", {
            "label": "aip-" + uuid.uuid4().hex[:8], "expiresAt": None,
            "scopes": ["workflow:create", "workflow:read", "workflow:update",
                       "workflow:delete", "workflow:list", "workflow:execute",
                       "workflow:activate", "workflow:deactivate"]})
        return created["data"]["rawApiKey"]
    except (urllib.error.URLError, KeyError, ValueError):
        return None


@pytest.fixture(scope="module")
def api_key():
    """API key for the running n8n, or skip."""
    try:
        with urllib.request.urlopen(URL + "/healthz", timeout=3) as response:
            response.read()
    except (urllib.error.URLError, OSError):
        pytest.skip(f"n8n not running at {URL}")
    key = _obtain_api_key()
    if not key:
        pytest.skip("no n8n API key (set N8N_API_KEY or owner credentials)")
    return key


@pytest.fixture()
def callback_server():
    """Local HTTP server that echoes the posted JSON with a marker; yields (port, hits)."""
    hits = []

    class Handler(BaseHTTPRequestHandler):
        """Record the request body and answer with a fixed marker."""

        def do_POST(self):  # pylint: disable=invalid-name
            """Answer a POST from the HTTP Request node."""
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            hits.append(json.loads(body or b"{}"))
            payload = json.dumps({"callback": "pong", "received": hits[-1]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):  # pylint: disable=arguments-differ
            """Keep test output quiet."""

    server = HTTPServer(("0.0.0.0", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1], hits
    server.shutdown()
    server.server_close()


def _workflow(path, port):
    """Webhook (responds with the last node) -> HTTP Request to the local server."""
    return {
        "name": "aip-roundtrip-" + path,
        "nodes": [
            {"id": str(uuid.uuid4()), "name": "Webhook", "type": "n8n-nodes-base.webhook",
             "typeVersion": 2, "position": [0, 0], "webhookId": str(uuid.uuid4()),
             "parameters": {"httpMethod": "POST", "path": path, "responseMode": "lastNode"}},
            {"id": str(uuid.uuid4()), "name": "Call back", "type": "n8n-nodes-base.httpRequest",
             "typeVersion": 4.2, "position": [250, 0],
             "parameters": {"method": "POST",
                            "url": f"http://host.docker.internal:{port}/ping",
                            "sendBody": True, "specifyBody": "json",
                            "jsonBody": "={{ JSON.stringify($json.body) }}"}},
        ],
        "connections": {"Webhook": {"main": [[{"node": "Call back", "type": "main", "index": 0}]]}},
        "settings": {},
    }


def test_n8n_roundtrip(api_key, callback_server):  # pylint: disable=redefined-outer-name
    """Deploy, execute through the webhook and check the callback round trip."""
    port, hits = callback_server
    path = "aip-" + uuid.uuid4().hex[:10]
    adapter = N8nAdapter()
    adapter.connect({"url": URL, "api_key": api_key, "timeout": 60})
    workflow_id = adapter.deploy_workflow(_workflow(path, port))
    try:
        assert workflow_id
        result = adapter.execute_workflow(workflow_id, {"question": "ping", "n": 7})
        assert result["workflow_id"] == workflow_id
        assert hits and hits[0] == {"question": "ping", "n": 7}
        assert result.get("callback") == "pong"
    finally:
        adapter._call("POST", f"/api/v1/workflows/{workflow_id}/deactivate", {})  # pylint: disable=protected-access
        for _ in range(20):  # unpublishing is asynchronous: DELETE answers 409 meanwhile
            try:
                adapter._call("DELETE", f"/api/v1/workflows/{workflow_id}")  # pylint: disable=protected-access
                break
            except LowCodeError as exc:
                if "HTTP 409" not in str(exc):
                    raise
                time.sleep(0.5)
        adapter.disconnect()
