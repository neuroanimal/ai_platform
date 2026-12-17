"""find_tool also looks in ~/.TinyTeX/bin/<arch> when the program is not on PATH."""

import os
import stat

import pytest

from ai_platform.common.util.cli_runner import ToolNotFoundError, find_tool


def test_find_tool_falls_back_to_tinytex(tmp_path, monkeypatch):
    bin_dir = tmp_path / ".TinyTeX" / "bin" / "x86_64-linux"
    bin_dir.mkdir(parents=True)
    tool = bin_dir / "aipfaketex"
    tool.write_text("#!/bin/sh\n")
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert os.path.samefile(find_tool(["aipfaketex"]), tool)
    with pytest.raises(ToolNotFoundError):
        find_tool(["aipnosuchtool"])
