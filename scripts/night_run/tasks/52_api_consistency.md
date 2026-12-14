Consistency review of `code/backend/service_layer/ai_algorithms/` (no new packages):
- Inventory public classes and functions; list inconsistencies: parameter names for the same thing
  (`X`/`data`, `random_state`/`seed`, `n_components`, `time_budget_s`), result types (dataclasses vs
  dicts vs tuples), error types for a missing library (ImportError message format via `_optional.require`).
- Fix the cheap ones without breaking callers: add the consistent name and keep the old one as an
  accepted alias where needed. Docstrings: every public function has one with arguments and return.
- Write the inventory and decisions to `doc/arch/AI_ALGORITHMS_API.md`. Tests stay green.