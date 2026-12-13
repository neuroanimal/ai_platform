"""
Load API keys from the repository's ``.env`` (gitignored; template ``.env.example``).

``load_env()`` reads ``<repo>/.env`` into ``os.environ`` without overriding
variables that are already set, so a key exported in the shell wins. It is a
no-op when the file or python-dotenv is missing. ``${VAR}`` references inside
the file are expanded (python-dotenv interpolation).
"""
import os
from pathlib import Path
from typing import Optional

#: code/common/util/ -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]


def load_env(path: Optional[Path] = None, override: bool = False) -> bool:
    """Load ``.env``; True when a file was read."""
    env_file = Path(path) if path else REPO_ROOT / ".env"
    if not env_file.is_file():
        return False
    try:
        from dotenv import load_dotenv  # pylint: disable=import-outside-toplevel
    except ImportError:
        return False
    return bool(load_dotenv(env_file, override=override))


def has_key(name: str) -> bool:
    """True when the environment variable is set and not empty."""
    return bool(os.environ.get(name, "").strip())
