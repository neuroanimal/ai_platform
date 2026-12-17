"""
Documents to Markdown with MarkItDown: PDF, DOCX, XLSX, PPTX, HTML, and URLs.

``to_markdown(path_or_url)`` returns the Markdown text. MarkItDown is imported
on first use, so importing ai_algorithms stays cheap and a missing package
disables only this function.
"""
import os
import tempfile
from pathlib import Path
from typing import Union
from urllib.parse import urlsplit

from ai_platform.common.util.safe_input import UnsafeInputError, check_file_size, fetch_bytes

from .._optional import require

URL_PREFIXES = ("http://", "https://", "file://", "data:")


def to_markdown(path_or_url: Union[str, Path]) -> str:
    """Convert a document (local path or URL) to Markdown text.

    Raises FileNotFoundError for a local path that does not exist, so a typo
    is not reported as an unsupported format.
    """
    source = str(path_or_url)
    if source.lower().startswith(("http://", "https://")):
        # SSRF guard: the page is downloaded here (checked, size limited), not by MarkItDown
        _, body, response = fetch_bytes(source, timeout=30.0)
        source = _spool(body, response.headers.get("Content-Type", ""), source)
        cleanup = source
    elif source.lower().startswith(("file://", "data:")):
        raise UnsafeInputError("file: and data: sources are not accepted, "
                               "give a path or an http(s) url")
    else:
        cleanup = None
        if not Path(source).is_file():
            raise FileNotFoundError(f"document not found: {source}")
        check_file_size(source)
    markitdown = require("markitdown", "markitdown[pdf,docx,xlsx,pptx]")
    try:
        return markitdown.MarkItDown().convert(source).text_content
    finally:
        if cleanup:
            os.unlink(cleanup)


def _spool(body: bytes, content_type: str, url: str) -> str:
    """Write a downloaded body to a temporary file with a suitable extension; return its path."""
    ext = os.path.splitext(urlsplit(url).path)[1].lower()
    if not ext or len(ext) > 6:
        ext = ".html" if "html" in content_type.lower() else ".bin"
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(body)
    return tmp.name
