"""Security regressions of doc/SECURITY.md: SSRF, SPARQL SERVICE/FROM, uploads, redaction, pickles."""
# pylint: disable=import-outside-toplevel,protected-access,missing-class-docstring
# pylint: disable=missing-function-docstring,no-name-in-module,import-error,unused-argument
# pylint: disable=too-few-public-methods
import io
import socket

import pytest

from ai_platform.common.util import safe_input
from ai_platform.common.util.safe_input import (UnsafeInputError, check_file_size,
                                                check_public_url, read_upload, redact,
                                                verify_sha256)


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/x", "http://localhost:8800/", "http://10.1.2.3/", "http://192.168.0.1/",
    "http://169.254.169.254/latest/meta-data/", "http://[::1]/", "http://[::ffff:127.0.0.1]/",
    "http://0.0.0.0/", "http://172.16.0.5/"])
def test_private_urls_refused(url):
    with pytest.raises(UnsafeInputError):
        check_public_url(url)


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.com/x", "gopher://a/",
                                 "data:text/plain,hi", "http://user:pw@example.com/"])
def test_bad_scheme_or_credentials_refused(url):
    with pytest.raises(UnsafeInputError):
        check_public_url(url)


def test_hostname_resolving_to_private_refused(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(2, 1, 6, "", ("10.0.0.7", 80))])
    with pytest.raises(UnsafeInputError):
        check_public_url("http://evil.example/")


def test_public_and_explicit_allow(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 80))])
    assert check_public_url("http://example.com/") == "http://example.com/"
    assert check_public_url("http://127.0.0.1/", allow_private=True)
    monkeypatch.setenv(safe_input.ALLOW_PRIVATE_ENV, "1")
    assert check_public_url("http://127.0.0.1/")


def test_redirect_to_private_is_refused(monkeypatch):
    """A public page redirecting to the metadata address must not be followed."""
    import requests  # pylint: disable=import-outside-toplevel

    class Resp:  # minimal response
        is_redirect = True
        status_code = 302
        headers = {"Location": "http://169.254.169.254/"}

        def close(self):
            pass

    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda host, *a, **k: [(2, 1, 6, "", ("93.184.216.34" if "example" in host
                                                               else host, 80))])
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp())
    with pytest.raises(UnsafeInputError):
        safe_input.fetch_bytes("http://example.com/")


def test_download_size_limit(monkeypatch):
    import requests  # pylint: disable=import-outside-toplevel

    class Resp:
        is_redirect = False
        status_code = 200
        headers = {}

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size):
            yield b"x" * 2000

        def close(self):
            pass

    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp())
    with pytest.raises(UnsafeInputError):
        safe_input.fetch_bytes("http://127.0.0.1/", max_bytes=1000, allow_private=True)


def test_fetch_text_and_documents_block_private():
    from ai_platform.backend.service_layer.ai_algorithms.text.documents import to_markdown
    from ai_platform.backend.service_layer.ai_algorithms.text.web import fetch_text
    with pytest.raises(ValueError):
        fetch_text("http://127.0.0.1:1/")
    with pytest.raises(ValueError):
        to_markdown("http://169.254.169.254/")
    with pytest.raises(ValueError):
        to_markdown("file:///etc/passwd")


def test_upload_and_file_limits(tmp_path, monkeypatch):
    with pytest.raises(UnsafeInputError):
        read_upload(io.BytesIO(b"x" * 100), max_bytes=10)
    assert read_upload(io.BytesIO(b"abc"), max_bytes=10) == b"abc"
    big = tmp_path / "big.bin"
    big.write_bytes(b"x" * 2048)
    with pytest.raises(UnsafeInputError):
        check_file_size(big, max_bytes=1024)
    monkeypatch.setenv(safe_input.MAX_UPLOAD_ENV, "0.001")
    assert safe_input.max_upload_bytes() == 1048


def test_rest_upload_too_large_is_413(monkeypatch):
    testclient = pytest.importorskip("fastapi.testclient")
    from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as api
    monkeypatch.setenv(safe_input.MAX_UPLOAD_ENV, "0.0001")
    client = testclient.TestClient(api.app)
    response = client.post("/documents", files={"document": ("a.pdf", b"x" * 5000)})
    assert response.status_code == 413


def test_rest_error_detail_is_redacted(monkeypatch):
    testclient = pytest.importorskip("fastapi.testclient")
    from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as api

    def boom(*_):
        raise RuntimeError("bad key sk-abcdefghijklmnopqrstuvwxyz123456")
    monkeypatch.setattr(api.operations, "lcs", boom)
    response = testclient.TestClient(api.app).post("/lcs", json={"a": "x", "b": "y"})
    assert response.status_code == 422 and "sk-abcdef" not in response.text


@pytest.mark.parametrize("query", [
    "SELECT * WHERE { SERVICE <http://169.254.169.254/> { ?s ?p ?o } }",
    "select * from <file:///etc/passwd> where { ?s ?p ?o }",
    "SELECT * FROM NAMED <http://x/> WHERE { ?s ?p ?o }",
    "LOAD <http://x/>"])
def test_sparql_external_access_refused(query):
    pytest.importorskip("rdflib")
    from ai_platform.backend.service_layer.ai_algorithms import KnowledgeGraph
    with pytest.raises(ValueError):
        KnowledgeGraph().query(query)


def test_sparql_normal_query_and_keyword_in_literal():
    pytest.importorskip("rdflib")
    from ai_platform.backend.service_layer.ai_algorithms import KnowledgeGraph
    kg = KnowledgeGraph()
    kg.add_triples([("a", "p", "b")])
    assert kg.query("SELECT ?s WHERE { ?s ?p ?o . FILTER(?s != \"from service\") }")


def test_redact():
    text = ("Incorrect API key provided: sk-abcdefghijklmnopqrstuvwx. "
            "url https://u:secretpw@host/x?api_key=ABCD1234&b=1 "
            "Authorization: Bearer abc.def-123456789 "
            "password=hunter22")
    out = redact(text)
    for leaked in ("sk-abcdef", "secretpw", "ABCD1234", "abc.def-123456789", "hunter22"):
        assert leaked not in out
    assert redact("plain message") == "plain message"


def test_verify_sha256(tmp_path):
    f = tmp_path / "m.bin"
    f.write_bytes(b"model")
    import hashlib
    verify_sha256(f, hashlib.sha256(b"model").hexdigest())
    verify_sha256(f, None)
    with pytest.raises(UnsafeInputError):
        verify_sha256(f, "0" * 64)


def test_torch_load_uses_weights_only():
    import inspect
    from ai_platform.common.ml import pytorch_adapter
    assert "weights_only=True" in inspect.getsource(pytorch_adapter)


def test_julia_string_escaping():
    """``_jstr`` is taken from the source, so the test runs without Julia installed."""
    import ast
    import pathlib
    src = pathlib.Path(__file__).resolve().parents[2] / "code/common/engine/df/julia_adapter.py"
    tree = ast.parse(src.read_text())
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_jstr")
    scope = {}
    exec(compile(ast.Module([func], []), "julia", "exec"), scope)  # pylint: disable=exec-used
    assert scope["_jstr"]('a"); run(`id`); ("') == '"a\\"); run(`id`); (\\""'
    assert scope["_jstr"]("$(x)") == '"\\$(x)"'


def test_chat_bad_content_length_is_not_a_crash():
    from ai_platform.backend.ui_layer.web import chat_server
    sent = []

    class H(chat_server.ChatHandler):  # no socket: only _read_json is exercised
        def __init__(self):  # pylint: disable=super-init-not-called
            self.headers = {"Content-Type": "application/json", "Content-Length": "abc"}

        def _json(self, status, data):
            sent.append(status)
    assert H()._read_json() is None and sent == [413]
