"""
Checks for input that comes from outside: URLs, uploaded files, error messages.

- :func:`check_public_url` refuses a URL whose host resolves to a loopback, private,
  link-local, reserved or multicast address (SSRF), and any scheme but http(s). The
  environment variable ``AIP_ALLOW_PRIVATE_URLS=1`` (or ``allow_private=True``) switches
  the address check off for a deliberate use on a trusted network.
- :func:`fetch_bytes` downloads a URL with a timeout, a size limit and redirects followed
  by hand, so that every hop is checked again.
- :func:`check_file_size` and :func:`read_upload` enforce a file-size limit
  (``AIP_MAX_UPLOAD_MB``, default 50 MB).
- :func:`verify_sha256` pins a pickle-based model file to a known hash.
- :func:`redact` removes secrets (keys, tokens, passwords) from a message before it is
  logged or returned to a client.
"""
import hashlib
import ipaddress
import os
import re
import socket
from pathlib import Path
from typing import BinaryIO, Optional
from urllib.parse import urljoin, urlsplit

ALLOW_PRIVATE_ENV = "AIP_ALLOW_PRIVATE_URLS"
MAX_UPLOAD_ENV = "AIP_MAX_UPLOAD_MB"
DEFAULT_MAX_UPLOAD_MB = 50
DEFAULT_MAX_DOWNLOAD_MB = 50
MAX_REDIRECTS = 5


class UnsafeInputError(ValueError):
    """The input is refused by a safety check (a ``ValueError``: callers already map it to 422)."""


def max_upload_bytes() -> int:
    """File-size limit in bytes, from ``AIP_MAX_UPLOAD_MB`` (default 50)."""
    try:
        megabytes = float(os.environ.get(MAX_UPLOAD_ENV, DEFAULT_MAX_UPLOAD_MB))
    except ValueError:
        megabytes = DEFAULT_MAX_UPLOAD_MB
    return int(megabytes * 1024 * 1024)


def _private_allowed(allow_private: Optional[bool]) -> bool:
    if allow_private is not None:
        return allow_private
    return os.environ.get(ALLOW_PRIVATE_ENV, "").lower() in ("1", "true", "yes")


def _is_public(address: str) -> bool:
    """True for a globally routable address (IPv4-mapped IPv6 is judged by its IPv4 part)."""
    ip = ipaddress.ip_address(address.split("%", maxsplit=1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def check_public_url(url: str, allow_private: Optional[bool] = None) -> str:
    """Return ``url`` when it is http(s) and every address of its host is public.

    Raises :class:`UnsafeInputError` otherwise. A host that does not resolve is let
    through: the download itself then fails with its own, clearer error.
    """
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in ("http", "https"):
        raise UnsafeInputError("only http and https urls are supported")
    host = parts.hostname
    if not host:
        raise UnsafeInputError("the url has no host")
    if parts.username or parts.password:
        raise UnsafeInputError("credentials inside a url are not accepted")
    if _private_allowed(allow_private):
        return url
    try:
        infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80),
                                   type=socket.SOCK_STREAM)
    except socket.gaierror:
        return url
    for info in infos:
        if not _is_public(info[4][0]):
            raise UnsafeInputError(
                f"refused: {host} resolves to a non-public address "
                f"(set {ALLOW_PRIVATE_ENV}=1 to allow it)")
    return url


def fetch_bytes(url: str, timeout: float = 15.0, max_bytes: Optional[int] = None,
                headers: Optional[dict] = None, allow_private: Optional[bool] = None):
    """Download ``url`` with checks; return ``(final_url, content_bytes, response)``.

    Redirects are followed by hand (at most ``MAX_REDIRECTS``) and each target is checked
    again; the body is read in chunks and refused above ``max_bytes`` (default 50 MB).
    """
    import requests  # pylint: disable=import-outside-toplevel
    limit = max_bytes if max_bytes is not None else DEFAULT_MAX_DOWNLOAD_MB * 1024 * 1024
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        check_public_url(current, allow_private)
        response = requests.get(current, timeout=timeout, headers=headers, stream=True,
                                allow_redirects=False)
        if response.is_redirect or response.status_code in (301, 302, 303, 307, 308):
            target = response.headers.get("Location")
            response.close()
            if not target:
                raise UnsafeInputError("redirect without a Location header")
            current = urljoin(current, target)
            continue
        response.raise_for_status()
        declared = response.headers.get("Content-Length")
        if declared and declared.isdigit() and int(declared) > limit:
            response.close()
            raise UnsafeInputError(f"download larger than {limit} bytes")
        body = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            body.extend(chunk)
            if len(body) > limit:
                response.close()
                raise UnsafeInputError(f"download larger than {limit} bytes")
        return current, bytes(body), response
    raise UnsafeInputError("too many redirects")


def check_file_size(path, max_bytes: Optional[int] = None) -> None:
    """Raise :class:`UnsafeInputError` when the file at ``path`` is larger than the limit."""
    limit = max_bytes if max_bytes is not None else max_upload_bytes()
    size = Path(path).stat().st_size
    if size > limit:
        raise UnsafeInputError(f"file larger than the limit of {limit} bytes ({size} bytes)")


def read_upload(stream: BinaryIO, max_bytes: Optional[int] = None) -> bytes:
    """Read an upload in chunks; raise :class:`UnsafeInputError` above the limit."""
    limit = max_bytes if max_bytes is not None else max_upload_bytes()
    data = bytearray()
    while True:
        chunk = stream.read(65536)
        if not chunk:
            return bytes(data)
        data.extend(chunk)
        if len(data) > limit:
            raise UnsafeInputError(f"upload larger than the limit of {limit} bytes")


def verify_sha256(path, expected: Optional[str]) -> None:
    """Raise :class:`UnsafeInputError` when the file's SHA-256 differs from ``expected``.

    ``expected=None`` skips the check. Use it before unpickling a model that was not
    produced by this process (pickle can execute code).
    """
    if not expected:
        return
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    if digest.hexdigest().lower() != expected.lower():
        raise UnsafeInputError(f"sha256 of {path} does not match the expected value")


_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(sk|pk|rk)-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)(bearer|basic)\s+[A-Za-z0-9._~+/=\-]{12,}"),
    re.compile(r"(?i)((?:api[_-]?key|token|secret|password|passwd|authorization)"
               r"[\"']?\s*[=:]\s*[\"']?)[^\s\"'&,;]{4,}"),
    re.compile(r"(?i)([?&](?:api[_-]?key|key|token|access_token|secret)=)[^\s&\"']+"),
)


def redact(text: str) -> str:
    """Replace secrets (API keys, tokens, passwords, credentials in urls) with ``***``."""
    text = re.sub(r"(://[^/\s:@]+:)[^@\s/]+@", r"\1***@", str(text))
    for pattern in _SECRET_PATTERNS:
        if pattern.groups:
            text = pattern.sub(lambda m: m.group(1) + "***", text)
        else:
            text = pattern.sub("***", text)
    return text
