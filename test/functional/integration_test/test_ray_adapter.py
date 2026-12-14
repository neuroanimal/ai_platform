"""Live test of the Ray adapter; runs in a subprocess (Ray spawns processes)."""
import subprocess
import sys

import pytest

pytest.importorskip("ray")

SCRIPT = r"""
import json
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from ai_platform.common.engine.distributed.ray_adapter import RayAdapter

def sq(v):
    return v * v

out = {}
with RayAdapter(num_cpus=2) as r:
    out["map"] = r.map(sq, range(6))
    x, y = load_iris(return_X_y=True)
    grid = {"C": [0.1, 1.0, 10.0]}
    for use_tune in (False, True):
        s = r.sweep(LogisticRegression(max_iter=500), grid, x, y, use_tune=use_tune)
        out[s["engine"]] = [len(s["results"]), s["best_score"] > 0.9, s["best_params"] in [{"C": c} for c in grid["C"]]]
print("RESULT" + json.dumps(out))
"""


def test_ray_map_and_sweep():
    """map and both sweep engines work in a clean subprocess."""
    p = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True,
                       timeout=400, check=False)
    line = [l for l in p.stdout.splitlines() if l.startswith("RESULT")]
    assert line, p.stdout[-1500:] + p.stderr[-1500:]
    import json
    out = json.loads(line[0][6:])
    assert out["map"] == [0, 1, 4, 9, 16, 25]
    assert out["tasks"] == [3, True, True]
    assert out["tune"] == [3, True, True]
