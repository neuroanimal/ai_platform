"""
Optional dependencies of ai_algorithms, imported on first use.

Heavy libraries (torch, transformers, diffusers, ...) are imported inside the
methods that need them, so importing ``ai_algorithms`` stays cheap and a
missing library disables only the methods that use it. ``require`` raises an
``ImportError`` naming the pip package to install.
"""
import importlib
import importlib.util
import sys
from types import ModuleType
from typing import Optional


def require(module: str, pip_name: Optional[str] = None) -> ModuleType:
    """Import ``module`` or raise ImportError with the package to install."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise ImportError(f"{pip_name or module} required (pip install {pip_name or module})") \
            from exc


def available(module: str) -> bool:
    """True when ``module`` can be imported (it is imported to find out)."""
    try:
        importlib.import_module(module)
        return True
    except ImportError:
        return False


def installed(module: str) -> bool:
    """True when ``module`` is installed, WITHOUT importing it.

    Used for TensorFlow: importing it at module level made every import of
    ai_algorithms slow, and ``import tensorflow`` followed by ``import paddle``
    segfaults (PaddleOCR), as does ``tensorflow`` then ``triton``. A module
    blocked with ``sys.modules[name] = None`` counts as not installed.
    """
    if module in sys.modules:
        return sys.modules[module] is not None
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError, AttributeError):
        return False
