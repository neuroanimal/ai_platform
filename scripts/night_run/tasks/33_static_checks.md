TODO "Next" item 2: fix the static-check findings in `code/backend/service_layer/ai_algorithms/`:
`make lint-ruff` (F401 unused imports, E722 bare except), `make typecheck-ty`, `make typecheck-pyrefly`
(`FeatureResult.__init__` unexpected keyword `metadata` - a real bug: find the callers). Fix real
defects; for false positives use a targeted, commented suppression. Keep every existing comment; no
behaviour changes beyond the defects. Tests of the touched modules must stay green. Record the counts
before/after.