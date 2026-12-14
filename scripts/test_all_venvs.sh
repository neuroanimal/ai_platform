#!/usr/bin/env bash
# Runs the tests that belong to each of the four venvs with that venv's own python
# and prints a summary table. A venv that does not exist is skipped.
# Usage: scripts/test_all_venvs.sh [venv-name ...]   (default: all four)
# See doc/VENVS.md. Each run has a timeout of 10 minutes (VENV_TEST_TIMEOUT, seconds).
cd "$(dirname "$0")/.." || exit 1
export OMP_NUM_THREADS=2 TF_CPP_MIN_LOG_LEVEL=3
TIMEOUT="${VENV_TEST_TIMEOUT:-600}"
IT=test/functional/integration_test

# venv name -> test files (space separated)
declare -A TESTS=(
  [ai313]="test/basic-structural/"
  [ai-free]="$IT/test_free_venv_live.py"
  [ai311]="$IT/test_py311_venv_live.py test/basic-structural/static/basic_unit_test/common/test_visualization_adapters.py"
  [ai39]="$IT/test_py39_venv_live.py"
)
ORDER=(ai313 ai-free ai311 ai39)
[ "$#" -gt 0 ] && ORDER=("$@")

rows=(); rc_all=0
for name in "${ORDER[@]}"; do
  py="$HOME/repo/.venv.$name/bin/python"
  if [ ! -x "$py" ]; then
    rows+=("$name|-|-|SKIPPED (venv missing)|-"); continue
  fi
  ver=$("$py" -c 'import platform; print(platform.python_version())')
  xd=""
  "$py" -c 'import xdist' 2>/dev/null && xd="-n 8"
  start=$(date +%s)
  # shellcheck disable=SC2086
  out=$(timeout "$TIMEOUT" "$py" -m pytest --import-mode=importlib -q -p no:cacheprovider $xd ${TESTS[$name]} 2>&1)
  rc=$?
  secs=$(( $(date +%s) - start ))
  summary=$(printf '%s\n' "$out" | grep -E '[0-9]+ (passed|failed|skipped|error)' | tail -1)
  [ "$rc" -eq 124 ] && summary="TIMEOUT after ${TIMEOUT}s"
  [ -z "$summary" ] && summary="no summary (exit $rc)"
  # pytest exit 5 = nothing collected; anything but 0 is a failure
  [ "$rc" -ne 0 ] && rc_all=1
  rows+=("$name|$ver|${xd:-no xdist}|$summary|${secs}s")
done

printf '\n%-9s %-9s %-9s %-60s %s\n' venv python xdist result time
for r in "${rows[@]}"; do
  IFS='|' read -r a b c d e <<<"$r"
  printf '%-9s %-9s %-9s %-60s %s\n' "$a" "$b" "$c" "$d" "$e"
done
exit "$rc_all"
