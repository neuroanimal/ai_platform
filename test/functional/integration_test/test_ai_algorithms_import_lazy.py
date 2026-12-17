"""Importing ai_algorithms must not import the heavy optional libraries."""
import subprocess
import sys

HEAVY = ["torch", "tensorflow", "transformers", "spacy", "pgmpy", "prophet", "statsmodels"]


def test_import_does_not_load_heavy_libraries():
    """A fresh interpreter imports the package; none of the heavy libraries may be loaded."""
    code = (
        "import sys\n"
        "import ai_platform.backend.service_layer.ai_algorithms\n"
        f"print([m for m in {HEAVY!r} if m in sys.modules])\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=300, check=True)
    assert out.stdout.strip().splitlines()[-1] == "[]"
