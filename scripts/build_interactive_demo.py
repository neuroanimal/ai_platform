"""Build the interactive (Pyodide) demo page of ai_platform for GitHub Pages.

Usage: python scripts/build_interactive_demo.py <pages_repo>/ai_platform/interactive

The page template is ``scripts/interactive_demo/index.html``. The Python modules it runs are
COPIED unmodified from ``code/backend/service_layer/ai_algorithms`` into ``<out>/py/`` rather
than fetched from raw GitHub URLs at run time. Reasons: the page then works from the repository
that serves it (same origin, no CORS), it is pinned to the version that was tested, it also
works while the source repository is private or the commit is not pushed, and the LGPL licence
text and a notice travel with the files. Pyodide itself is not committed: the page loads it from
the jsDelivr CDN.

Packages ``ai_algorithms``, ``supervised``, ``knowledge`` and ``text`` get an empty
``__init__.py`` here, because the real ones import heavy libraries that do not exist in the
browser; ``algorithms`` and ``evolutionary`` keep their real ``__init__.py``.
"""
# pylint: disable=line-too-long
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "code" / "backend" / "service_layer" / "ai_algorithms"
COPY = [
    "_optional.py",
    "algorithms/__init__.py", "algorithms/greedy.py", "algorithms/dynamic_programming.py",
    "evolutionary/__init__.py", "evolutionary/genetic.py",
    "knowledge/knowledge_base.py",
    "supervised/rvm.py",
    "text/corpora.py", "text/text_mining.py",
]
STUB_PACKAGES = ["", "knowledge", "supervised", "text"]
STUB_TEXT = '"""Empty on purpose in the browser demo: the real package imports libraries Pyodide lacks."""\n'
NOTICE = """These Python files are copied UNMODIFIED from
https://github.com/neuroanimal/ai_platform (code/backend/service_layer/ai_algorithms)
and are licensed under the GNU Lesser General Public License v2.1 (see LICENSE in this folder).
The __init__.py files of ai_algorithms, knowledge, supervised and text are empty stubs written
for this demo; the originals import libraries that are not available in the browser.
Source of the page: scripts/interactive_demo/index.html, built by scripts/build_interactive_demo.py.
"""


def main(out: Path) -> None:
    """Write index.html and the py/ folder into ``out``."""
    py = out / "py"
    if py.exists():
        shutil.rmtree(py)
    files = []
    for rel in COPY:
        target = py / "ai_algorithms" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SRC / rel, target)
        files.append(f"ai_algorithms/{rel}")
    for pkg in STUB_PACKAGES:
        stub = py / "ai_algorithms" / pkg / "__init__.py"
        stub.parent.mkdir(parents=True, exist_ok=True)
        stub.write_text(STUB_TEXT, encoding="utf-8")
        files.append(f"ai_algorithms/{pkg + '/' if pkg else ''}__init__.py")
    shutil.copyfile(ROOT / "LICENSE", py / "LICENSE")
    (py / "NOTICE.txt").write_text(NOTICE, encoding="utf-8")
    (py / "manifest.json").write_text(json.dumps({"files": sorted(set(files))}, indent=1), encoding="utf-8")
    shutil.copyfile(ROOT / "scripts" / "interactive_demo" / "index.html", out / "index.html")
    print("written", out, len(set(files)), "python files")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
