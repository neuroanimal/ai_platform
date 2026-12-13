Whole-repository health after two days of integration.
- Run the full suite in `.venv.ai313` with xdist: `test/basic-structural/` and `test/functional/`
  (`-n 8`, background with a log; poll). Then the free venv's tests
  (`/home/estagrz/repo/.venv.ai-free/bin/python`, only the tests written for it).
- Fix every failure that is a real regression of our code. A failure caused by a missing
  server, key or model must become a clean skip with a reason, not an error. Do not weaken an
  assertion to make it pass; if a test is wrong, explain why in the commit message.
- Run the architecture rule test (`test/basic-structural/white-box/architecture_rule/`) and
  fix layer violations introduced by the night runs (e.g. ui_layer importing what it may not).
- Result file: counts before/after (passed/failed/skipped/errors) and what each fix was.
