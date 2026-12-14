# pylint: disable=import-error,no-name-in-module
"""API consistency of ai_algorithms: ``random_state`` aliases and ImportError text format."""
import inspect
import pathlib
import re

import pytest

import ai_platform.backend.service_layer.ai_algorithms as pkg
from ai_platform.backend.service_layer.ai_algorithms import _optional, operations
from ai_platform.backend.service_layer.ai_algorithms.generative import diffusion


def test_require_message_format():
    """``require`` names the pip package and the install command."""
    with pytest.raises(ImportError, match=r"nope_x required \(pip install nope_x\)"):
        _optional.require("nope_x")


def test_hand_written_import_errors_name_install_command():
    """Every ``raise ImportError("<pkg> required ...")`` carries a ``(pip install ...)`` hint."""
    root = pathlib.Path(pkg.__file__).parent
    bad = []
    for path in root.rglob("*.py"):
        for line in path.read_text().splitlines():
            if re.search(r'ImportError\("[^"]* required"\)', line):
                bad.append(f"{path.name}: {line.strip()}")
    assert not bad, bad


def test_random_state_alias_signatures():
    """The classes and functions that took only ``seed`` also accept ``random_state``."""
    assert "random_state" in inspect.signature(operations.simclr).parameters
    assert "random_state" in inspect.signature(diffusion.ToyDDPM.__init__).parameters
    assert "random_state" in inspect.signature(diffusion.ToyDDPM.sample).parameters
