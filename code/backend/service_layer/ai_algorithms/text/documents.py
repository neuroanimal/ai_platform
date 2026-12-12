"""
Documents to Markdown with MarkItDown: PDF, DOCX, XLSX, PPTX, HTML, and URLs.

``to_markdown(path_or_url)`` returns the Markdown text. MarkItDown is imported
on first use, so importing ai_algorithms stays cheap and a missing package
disables only this function.
"""
from pathlib import Path
from typing import Union

from .._optional import require

URL_PREFIXES = ("http://", "https://", "file://", "data:")


def to_markdown(path_or_url: Union[str, Path]) -> str:
    """Convert a document (local path or URL) to Markdown text.

    Raises FileNotFoundError for a local path that does not exist, so a typo
    is not reported as an unsupported format.
    """
    source = str(path_or_url)
    if not source.startswith(URL_PREFIXES) and not Path(source).is_file():
        raise FileNotFoundError(f"document not found: {source}")
    markitdown = require("markitdown", "markitdown[pdf,docx,xlsx,pptx]")
    return markitdown.MarkItDown().convert(source).text_content
