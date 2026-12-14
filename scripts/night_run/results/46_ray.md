# 46_ray

Status: done. Start 12:46, end about 12:55 (2026-12-14).

Done:
- `code/common/engine/distributed/ray_adapter.py`: `RayAdapter` (local Ray, num_cpus=4 default, no dashboard,
  context manager, `shutdown`), `map`, `sweep` (grid of an sklearn model, cross-validated; plain Ray tasks, or Ray Tune with `use_tune=True`).
- Test `test/functional/integration_test/test_ray_adapter.py`: runs in a subprocess with a 400 s timeout (not in an xdist worker), Ray shut down in it. 1 passed (21 s), map, tasks sweep and Tune sweep all verified for real.
- Pylint 10.00/10 (one inline disable: too-many-positional-arguments).

Packages: ray 2.61.0 (wheel 81 MB, checked by HEAD) and tensorboardX 2.6.5 via `pip install "ray[tune]==2.61.0"`, after a dry-run with --report. No conflicts with the constraints.
Back-End venv check: nothing written (find printed nothing). No raylet processes left. No Docker used.
Decision: Tune included because `ray[tune]` resolved cleanly. Tune results go to a temporary directory.
Skipped: nothing. Not done: VERIFIED.md row and README mention (scripts/build_verified.py not edited).
Commit: 17c6244
