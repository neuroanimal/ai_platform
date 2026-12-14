"""Local Ray adapter: parallel map and a parallel hyper-parameter sweep.

Ray starts its own processes, so callers (and tests) must call ``shutdown``;
the adapter is also a context manager.  ``ray`` is imported lazily.
"""

from __future__ import annotations

import itertools
from typing import Any, Callable, Dict, Iterable, List, Optional


def _import_ray():
    """Import ray lazily so a missing library disables only this adapter."""
    import ray  # pylint: disable=import-outside-toplevel
    return ray


def _score_one(estimator: Any, params: Dict[str, Any], x: Any, y: Any, cv: int):
    """Mean cross-validated score of ``estimator`` with ``params`` set."""
    from sklearn.base import clone  # pylint: disable=import-outside-toplevel
    from sklearn.model_selection import cross_val_score  # pylint: disable=import-outside-toplevel
    model = clone(estimator).set_params(**params)
    return float(cross_val_score(model, x, y, cv=cv).mean())


class RayAdapter:
    """Local Ray cluster with ``map`` and ``sweep``."""

    def __init__(self, num_cpus: int = 4):
        """Remember the CPU count; Ray is started by ``init``."""
        self.num_cpus = num_cpus
        self._ray = None

    def init(self) -> "RayAdapter":
        """Start local Ray (no dashboard)."""
        ray = _import_ray()
        if not ray.is_initialized():
            ray.init(num_cpus=self.num_cpus, include_dashboard=False,
                     log_to_driver=False, ignore_reinit_error=True)
        self._ray = ray
        return self

    def shutdown(self) -> None:
        """Stop Ray; safe to call repeatedly."""
        ray = self._ray or _import_ray()
        if ray.is_initialized():
            ray.shutdown()
        self._ray = None

    def __enter__(self) -> "RayAdapter":
        """Start Ray on entering the context."""
        return self.init()

    def __exit__(self, *exc) -> None:
        """Stop Ray on leaving the context."""
        self.shutdown()

    def map(self, func: Callable[[Any], Any], items: Iterable[Any]) -> List[Any]:
        """Apply ``func`` to every item as a Ray task; order is preserved."""
        if self._ray is None:
            self.init()
        remote = self._ray.remote(func)
        return self._ray.get([remote.remote(i) for i in items])

    def sweep(self, estimator: Any, grid: Dict[str, List[Any]], x: Any, y: Any,  # pylint: disable=too-many-positional-arguments
              cv: int = 3, use_tune: bool = False) -> Dict[str, Any]:
        """Evaluate every grid point in parallel; return best params and all results.

        With ``use_tune`` the points are run by Ray Tune, otherwise by plain
        Ray tasks.  Result: ``{"best_params", "best_score", "results", "engine"}``.
        """
        if self._ray is None:
            self.init()
        ray = self._ray
        keys = list(grid)
        points = [dict(zip(keys, v)) for v in itertools.product(*grid.values())]
        if use_tune:
            results = self._sweep_tune(estimator, points, x, y, cv)
        else:
            task = ray.remote(_score_one)
            x_ref, y_ref = ray.put(x), ray.put(y)
            scores = ray.get([task.remote(estimator, p, x_ref, y_ref, cv) for p in points])
            results = [{"params": p, "score": s} for p, s in zip(points, scores)]
        best = max(results, key=lambda r: r["score"])
        return {"best_params": best["params"], "best_score": best["score"],
                "results": results, "engine": "tune" if use_tune else "tasks"}

    def _sweep_tune(self, estimator: Any, points: List[Dict[str, Any]], x: Any,
                    y: Any, cv: int) -> List[Dict[str, Any]]:
        """Run the grid points through Ray Tune and collect the scores."""
        from ray import tune  # pylint: disable=import-outside-toplevel
        import tempfile  # pylint: disable=import-outside-toplevel

        def trainable(config: Dict[str, Any]) -> None:
            """Tune trainable: score one grid point."""
            idx = config["idx"]
            tune.report({"score": _score_one(estimator, points[idx], x, y, cv)})

        with tempfile.TemporaryDirectory() as tmp:
            grid = tune.Tuner(
                trainable,
                param_space={"idx": tune.grid_search(list(range(len(points))))},
                run_config=tune.RunConfig(storage_path=tmp, verbose=0),
            ).fit()
            return [{"params": points[r.config["idx"]], "score": float(r.metrics["score"])}
                    for r in grid]


def ray_available() -> Optional[str]:
    """Return the Ray version, or None when ray is not installed."""
    try:
        return _import_ray().__version__
    except ImportError:
        return None
