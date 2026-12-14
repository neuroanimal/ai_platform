"""The README scenarios that need no model and no server still run and print what the README shows.

The scenario sources are in ``scripts/readme_scenarios``; the README embeds them verbatim.
A scenario is skipped when a library it needs is missing.
"""
# pylint: disable=invalid-name
import os
import subprocess
import sys
from pathlib import Path

import pytest

DIR = Path(__file__).resolve().parents[3] / "scripts" / "readme_scenarios"

# scenario -> text its output must contain (as printed in the README)
EXPECTED = {
    "supervised": "best params: {'C': 10}",
    "unsupervised": "clusters: [50 50 50]",
    "anomaly": "flagged: 3",
    "timeseries": "next 5: [23.07",
    "ga": "fitness:",
    "rl": "(1.0, 0.0)",
    "automl": "decision_tree",
    "knowledge_graph": "['Warsaw', 'Poland', 'EU']",
    "rules": "[{'?who': 'anna'}]",
    "cnn": "accuracy: 1.0",
    "documents": "Hello **world**",
    "latex": "standalone",
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_scenario_output(name):
    """Run one scenario in a fresh interpreter and compare with the README text."""
    env = dict(os.environ, OMP_NUM_THREADS="2", TF_CPP_MIN_LOG_LEVEL="3", HF_HUB_OFFLINE="1")
    res = subprocess.run([sys.executable, str(DIR / f"{name}.py")], capture_output=True,
                         text=True, timeout=300, env=env, check=False)
    if "No module named" in res.stderr or "ImportError" in res.stderr:
        pytest.skip(res.stderr.strip().splitlines()[-1])
    assert res.returncode == 0, res.stderr[-500:]
    assert EXPECTED[name] in res.stdout
