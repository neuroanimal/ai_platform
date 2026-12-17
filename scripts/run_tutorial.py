"""Run the Python blocks of a tutorial Markdown file top to bottom and write their output into it.

Usage: ``python scripts/run_tutorial.py doc/tutorials/01_x.md``

All ```python blocks share one namespace and run in order, as if they were one script. After
each block the text it printed is written into a following ```text block (an existing one is
replaced). A block that raises stops the run and the file is left unchanged, so a tutorial
that does not run cannot be committed with invented output.
"""
import contextlib
import io
import re
import sys
import time
import traceback
from pathlib import Path

BLOCK = re.compile(r"```python\n(.*?)```\n(?:\n?```text\n.*?```\n)?", re.S)


def run(path: Path) -> int:
    """Execute the tutorial at ``path`` and rewrite it with the real output."""
    text = path.read_text(encoding="utf-8")
    namespace = {"__name__": "__tutorial__"}
    parts, last, started = [], 0, time.time()
    for match in BLOCK.finditer(text):
        code = match.group(1)
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                exec(compile(code, str(path), "exec"), namespace)  # pylint: disable=exec-used
        except Exception:  # pylint: disable=broad-exception-caught
            sys.stderr.write(f"FAILED block:\n{code}\n{traceback.format_exc()}")
            return 1
        out = buffer.getvalue().rstrip()
        block = f"```python\n{code}```\n"
        if out:
            block += f"\n```text\n{out}\n```\n"
        parts.append(text[last:match.start()] + block)
        last = match.end()
    path.write_text("".join(parts) + text[last:], encoding="utf-8")
    print(f"{path}: {len(parts)} blocks ran in {time.time() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1])))
