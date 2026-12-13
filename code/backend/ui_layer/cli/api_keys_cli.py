#!/usr/bin/env python3
"""
Check which API keys in ``.env`` work, without spending tokens.

Every check calls a FREE metadata endpoint of the provider (list models, who am
I, list indexes) - no completion is requested, so nothing is billed, and the
responses are a few KB (the machine may be on a metered connection). Keys are
never printed; only the variable name, the HTTP status and a short verdict.

Usage::

    python -m ai_platform.backend.ui_layer.cli.api_keys_cli          # all set keys
    python -m ai_platform.backend.ui_layer.cli.api_keys_cli OPENAI_API_KEY XAI_API_KEY
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Dict, List, Optional, Tuple

from ai_platform.common.util.env import has_key, load_env

#: variable -> (url, header builder, description). Headers get the key value.
CHECKS: Dict[str, Tuple[str, str]] = {
    "OPENAI_API_KEY": ("https://api.openai.com/v1/models", "bearer"),
    "ANTHROPIC_API_KEY": ("https://api.anthropic.com/v1/models?limit=1", "anthropic"),
    "GEMINI_API_KEY": ("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
                       "goog"),
    "DEEPSEEK_API_KEY": ("https://api.deepseek.com/models", "bearer"),
    "MISTRAL_API_KEY": ("https://api.mistral.ai/v1/models", "bearer"),
    "CO_API_KEY": ("https://api.cohere.com/v1/models?page_size=1", "bearer"),
    "XAI_API_KEY": ("https://api.x.ai/v1/models", "bearer"),
    "TOGETHER_API_KEY": ("https://api.together.xyz/v1/models", "bearer"),
    "DASHSCOPE_API_KEY": ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1/models",
                          "bearer"),
    "REPLICATE_API_TOKEN": ("https://api.replicate.com/v1/account", "bearer"),
    "HF_TOKEN": ("https://huggingface.co/api/whoami-v2", "bearer"),
    "PINECONE_API_KEY": ("https://api.pinecone.io/indexes", "pinecone"),
    "LANGSMITH_API_KEY": ("https://api.smith.langchain.com/api/v1/sessions?limit=1", "xapikey"),
}


def _headers(kind: str, key: str) -> Dict[str, str]:
    """Authentication headers of one provider."""
    if kind == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if kind == "goog":
        return {"x-goog-api-key": key}
    if kind == "pinecone":
        return {"Api-Key": key, "X-Pinecone-API-Version": "2025-01"}
    if kind == "xapikey":
        return {"x-api-key": key}
    if kind == "basic":
        return {"Authorization": "Basic " + base64.b64encode(key.encode()).decode()}
    return {"Authorization": f"Bearer {key}"}


def _request(url: str, headers: Dict[str, str], timeout: float) -> Tuple[int, str]:
    """HTTP status and a short error message (never the response body on success)."""
    request = urllib.request.Request(url, headers={**headers, "User-Agent": "ai-platform/0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read(65536)  # bounded: the status is what matters
            return response.status, ""
    except urllib.error.HTTPError as exc:
        body = exc.read(2000).decode("utf-8", "replace")
        try:
            detail = json.loads(body)
            detail = detail.get("error", detail)
            detail = detail.get("message", detail) if isinstance(detail, dict) else detail
        except ValueError:
            detail = body
        return exc.code, str(detail)[:160]
    except (urllib.error.URLError, OSError) as exc:
        return 0, str(exc)[:160]


def check(name: str, timeout: float = 15.0) -> Dict[str, object]:
    """Result of one key check: name, status, ok, note."""
    if name == "LANGFUSE":
        return _check_langfuse(timeout)
    key = os.environ.get(name, "").strip()
    if not key:
        return {"name": name, "status": None, "ok": False, "note": "not set"}
    url, kind = CHECKS[name]
    status, note = _request(url, _headers(kind, key), timeout)
    if name == "LANGSMITH_API_KEY" and status in (401, 403):
        # EU workspaces live on a separate host; a US-host 403 does not mean a bad key.
        eu_status, _ = _request(url.replace("api.smith", "eu.api.smith"),
                                      _headers(kind, key), timeout)
        if 200 <= eu_status < 300:
            return {"name": name, "status": eu_status, "ok": True,
                    "note": "EU region: set LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com"}
    return {"name": name, "status": status, "ok": 200 <= status < 300, "note": note}


def _check_langfuse(timeout: float) -> Dict[str, object]:
    """Langfuse: Basic auth public:secret against the projects endpoint."""
    host = os.environ.get("LANGFUSE_HOST") or os.environ.get("LANGFUSE_BASE_URL", "")
    public, secret = (os.environ.get(f"LANGFUSE_{k}_KEY", "") for k in ("PUBLIC", "SECRET"))
    pair = f"{public}:{secret}"
    status, note = _request(host.rstrip("/") + "/api/public/projects",
                            _headers("basic", pair), timeout)
    return {"name": "LANGFUSE", "status": status, "ok": 200 <= status < 300, "note": note}


def main(argv: Optional[List[str]] = None) -> int:
    """Check the requested (or all set) keys; exit 1 if any set key fails."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("names", nargs="*", help="variables to check (default: all set)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    load_env()
    names = args.names or [n for n in CHECKS if has_key(n)]
    if not args.names and has_key("LANGFUSE_SECRET_KEY"):
        names.append("LANGFUSE")
    results = [check(n) for n in names]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            mark = "OK  " if r["ok"] else "FAIL"
            print(f"{mark} {r['name']:<22} {r['status'] or '-':<4} {r['note']}")
    return 0 if all(r["ok"] for r in results if r["note"] != "not set") else 1


if __name__ == "__main__":
    sys.exit(main())
