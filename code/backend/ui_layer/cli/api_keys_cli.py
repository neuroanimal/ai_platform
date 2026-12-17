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
    python -m ai_platform.backend.ui_layer.cli.api_keys_cli --live GEMINI_API_KEY   # BILLED

``--live`` (opt-in, never the default) makes exactly ONE minimal completion per
provider (prompt "Say OK", at most 3 output tokens) and tells "no credits"
(billing) apart from a bad key (auth) and a retired model id.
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
from ai_platform.common.util.safe_input import redact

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
        return exc.code, redact(str(detail))[:160]   # providers echo (part of) the key
    except (urllib.error.URLError, OSError) as exc:
        return 0, redact(str(exc))[:160]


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


#: variable -> (completion url, style, default model). Models can be overridden with
#: the environment variable ``AIP_LIVE_MODEL_<NAME>`` (e.g. AIP_LIVE_MODEL_OPENAI_API_KEY).
LIVE: Dict[str, Tuple[str, str, str]] = {
    "OPENAI_API_KEY": ("https://api.openai.com/v1/chat/completions", "openai", "gpt-4o-mini"),
    "ANTHROPIC_API_KEY": ("https://api.anthropic.com/v1/messages", "anthropic",
                          "claude-3-5-haiku-latest"),
    "GEMINI_API_KEY": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                       "openai", "gemini-3.5-flash-lite"),
    "DEEPSEEK_API_KEY": ("https://api.deepseek.com/chat/completions", "openai", "deepseek-chat"),
    "MISTRAL_API_KEY": ("https://api.mistral.ai/v1/chat/completions", "openai",
                        "mistral-small-latest"),
    "CO_API_KEY": ("https://api.cohere.com/v2/chat", "cohere", "command-r7b-12-2024"),
    "XAI_API_KEY": ("https://api.x.ai/v1/chat/completions", "openai", "grok-3-mini"),
    "TOGETHER_API_KEY": ("https://api.together.xyz/v1/chat/completions", "openai",
                         "meta-llama/Llama-3.2-3B-Instruct-Turbo"),
    "DASHSCOPE_API_KEY": ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions",
                          "openai", "qwen-turbo"),
}

_BILLING_WORDS = ("credit", "balance", "billing", "quota", "insufficient", "subscription",
                  "payment", "exceeded your current")


def classify_live(status: int, note: str) -> str:
    """Verdict of a completion: ok, no credits, auth, model not found, rate limit, error.

    Billing is told apart from auth: 402 is always billing; 400/403/429 are billing when the
    message talks about credit, balance, quota or a subscription (an OpenAI 429 "no credits"
    is not a rate limit); 401 and the other 403 are auth; 404 is a retired or unknown model.
    """
    text = note.lower()
    billing = any(word in text for word in _BILLING_WORDS)
    if 200 <= status < 300:
        return "ok"
    if status == 402 or (status in (400, 403, 429) and billing):
        return "no credits"
    if status in (401, 403):
        return "auth"
    if status == 404:
        return "model not found"
    if status == 429:
        return "rate limit"
    return "connection error" if status == 0 else "error"


def _post(url: str, headers: Dict[str, str], body: Dict[str, object],
          timeout: float) -> Tuple[int, str]:
    """POST a JSON body; HTTP status and a short error message (never the answer)."""
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={**headers, "Content-Type": "application/json", "User-Agent": "ai-platform/0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read(65536)
            return response.status, ""
    except urllib.error.HTTPError as exc:
        raw = exc.read(2000).decode("utf-8", "replace")
        try:
            detail = json.loads(raw)
            detail = detail.get("error", detail) if isinstance(detail, dict) else detail
            detail = detail.get("message", detail) if isinstance(detail, dict) else detail
        except ValueError:
            detail = raw
        return exc.code, redact(str(detail))[:160]   # providers echo (part of) the key
    except (urllib.error.URLError, OSError) as exc:
        return 0, redact(str(exc))[:160]


def check_live(name: str, timeout: float = 30.0) -> Dict[str, object]:
    """One billed completion ("Say OK", 3 tokens) of one provider; see ``classify_live``."""
    key = os.environ.get(name, "").strip()
    if name not in LIVE:
        return {"name": name, "status": None, "ok": False, "note": "no live check defined",
                "verdict": "skipped"}
    if not key:
        return {"name": name, "status": None, "ok": False, "note": "not set",
                "verdict": "skipped"}
    url, style, default_model = LIVE[name]
    model = os.environ.get(f"AIP_LIVE_MODEL_{name}", default_model)
    body: Dict[str, object] = {"model": model,
                               "messages": [{"role": "user", "content": "Say OK"}],
                               "max_tokens": 3}
    headers = _headers("anthropic" if style == "anthropic" else "bearer", key)
    status, note = _post(url, headers, body, timeout)
    verdict = classify_live(status, note)
    return {"name": name, "status": status, "ok": verdict == "ok", "verdict": verdict,
            "note": note or model}


def main(argv: Optional[List[str]] = None) -> int:
    """Check the requested (or all set) keys; exit 1 if any set key fails."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("names", nargs="*", help="variables to check (default: all set)")
    parser.add_argument("--live", action="store_true",
                        help="BILLED: one minimal completion per provider (opt-in)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    load_env()
    names = args.names or [n for n in CHECKS if has_key(n)]
    if not args.names and has_key("LANGFUSE_SECRET_KEY"):
        names.append("LANGFUSE")
    if args.live:
        results = [check_live(n) for n in names]
        if not args.json:
            for r in results:
                mark = "OK  " if r["ok"] else "FAIL"
                print(f"{mark} {r['name']:<22} {r['status'] or '-':<4} {r['verdict']:<16} "
                      f"{r['note']}")
            return 0 if all(r["ok"] for r in results if r["verdict"] != "skipped") else 1
    else:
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
