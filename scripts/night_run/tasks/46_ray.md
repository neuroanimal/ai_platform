Ray (approved): `ray` resolved cleanly in `.venv.ai313` (2.61.0); dry-run with --report first.
- `code/common/engine/distributed/ray_adapter.py`: local Ray (`ray.init(num_cpus=4, include_dashboard=False)`),
  `map` of a Python function over items, and a parallel hyper-parameter sweep of an sklearn model via
  Ray Tune if it is part of the install, else plain Ray tasks. Shut Ray down in every test.
- Ray starts its own processes: run its tests in a subprocess with a timeout, never inside an xdist worker.