#!/usr/bin/env bash
# Night run: execute every task in tasks/ with a fresh kiro-cli session each,
# one after another, timed, with a network check before each task.
#
# Usage:  scripts/night_run/run.sh            # all tasks not yet done
#         scripts/night_run/run.sh 03 07      # only these task ids
# Stop:   touch scripts/night_run/STOP        # finishes the current task, then stops
#
# Every task runs as: kiro-cli chat --no-interactive --trust-all-tools "<preamble + task>"
# so each has its own, empty context window (no /compact needed). Tasks run
# sequentially on purpose: they share the repository index, the venv and pip.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
LOGS="$HERE/logs"; RES="$HERE/results"; mkdir -p "$LOGS" "$RES"
SUMMARY="$RES/summary.md"
TASK_LIMIT_S="${TASK_LIMIT_S:-4500}"    # hard cap per task in seconds of RUNNING time (75 min)

# Seconds the machine has been running, excluding sleep (from /proc/uptime).
# On 2026-12-13 Windows slept from about 01:20 to 10:00: a wall-clock limit
# (timeout 75m) did not fire, and the task resumed into a broken network.
run_seconds() { cut -d. -f1 /proc/uptime; }

# Run "$@" in its own process group; kill the group when RUNNING time exceeds
# the limit, or when the machine was asleep for more than 10 minutes (wall
# clock advanced much more than uptime). Returns the command's exit code,
# 124 on time limit, 125 on sleep detected.
run_limited() {
  setsid "$@" & local pid=$!
  local up0 wall0 up wall
  up0=$(run_seconds); wall0=$(date +%s)
  while kill -0 "$pid" 2>/dev/null; do
    sleep 20
    up=$(run_seconds); wall=$(date +%s)
    if (( (wall - wall0) - (up - up0) > 600 )); then
      log "machine slept $(( (wall - wall0 - up + up0) / 60 )) min - stopping task"
      kill -TERM -- -"$pid" 2>/dev/null; sleep 10; kill -KILL -- -"$pid" 2>/dev/null
      wait "$pid" 2>/dev/null; return 125
    fi
    if (( up - up0 > TASK_LIMIT_S )); then
      kill -TERM -- -"$pid" 2>/dev/null; sleep 10; kill -KILL -- -"$pid" 2>/dev/null
      wait "$pid" 2>/dev/null; return 124
    fi
  done
  wait "$pid"
}

# Remove containers a task left behind (tasks name them aip-*).
cleanup_containers() {
  local left; left=$(docker ps -aq --filter name=aip- 2>/dev/null)
  [ -n "$left" ] && { log "removing leftover containers: $(docker ps -a --filter name=aip- --format '{{.Names}}' | tr '\n' ' ')"; docker rm -f $left >/dev/null; }
  return 0
}

log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOGS/run.log"; }

net_ok() {  # public internet (pip, Hugging Face, GitHub) - VPN routes are not needed here
  # HEAD requests: a GET of pypi.org/simple/ downloads a 30 MB index and times out
  timeout 15 curl -sfI -o /dev/null -m 10 https://pypi.org/simple/pip/ &&
  timeout 15 curl -sfI -o /dev/null -m 10 https://huggingface.co/api/models/gpt2
}

ensure_net() {
  local attempt
  for attempt in 1 2 3 4 5 6; do
    net_ok && return 0
    log "network down (attempt $attempt); trying fix-wsl-net / fix-wsl-rut (sudo -n, no prompt)"
    sudo -n systemctl restart systemd-resolved 2>>"$LOGS/run.log" || log "fix-wsl-net needs sudo password - skipped"
    bash -ic 'fix-wsl-rut' >>"$LOGS/run.log" 2>&1 || true
    sleep 300
  done
  return 1
}

# Keep Windows awake for the duration of this script only (SetThreadExecutionState in a
# PowerShell child; killed by the EXIT trap). A separate watcher using pgrep matched its own
# command line on 2026-12-14 and kept the laptop awake after the run had ended.
PS=/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
if [ -x "$PS" ]; then
  "$PS" -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$HERE/keepawake.ps1")" >>"$LOGS/run.log" 2>&1 &
  KEEPAWAKE_PID=$!
  trap 'kill "$KEEPAWAKE_PID" 2>/dev/null' EXIT
fi

[ -f "$SUMMARY" ] || printf '| task | status | start | end | minutes | exit | commit |\n|---|---|---|---|---|---|---|\n' > "$SUMMARY"

ids=("$@")
for task in "$HERE"/tasks/[0-9]*.md; do
  id="$(basename "$task" .md)"
  short="${id%%_*}"
  if [ ${#ids[@]} -gt 0 ] && [[ ! " ${ids[*]} " =~ " $short " ]]; then continue; fi
  [ -f "$RES/$id.done" ] && { log "$id already done - skipped"; continue; }
  [ -f "$HERE/STOP" ] && { log "STOP file found - stopping"; break; }
  if ! ensure_net; then
    log "$id: no network after 30 min - skipped"
    echo "| $id | skipped (network) | | | | | |" >> "$SUMMARY"; continue
  fi
  start=$(date +%s); start_h=$(date '+%H:%M')
  log "START $id"
  prompt="$(cat "$HERE/preamble.md")

---
TASK_ID: $id

$(cat "$task")"
  # stdin from /dev/null: without it kiro-cli --no-interactive waits forever (checked 2026-12-13)
  ( cd "$REPO" && run_limited kiro-cli chat --no-interactive --trust-all-tools "$prompt" ) \
      < /dev/null > "$LOGS/$id.log" 2>&1
  rc=$?
  cleanup_containers
  end=$(date +%s); minutes=$(( (end - start + 59) / 60 ))
  commit=$(git -C "$REPO" log -1 --format=%h)
  status="done"; [ $rc -ne 0 ] && status="exit $rc"; [ $rc -eq 124 ] && status="timeout"
  [ $rc -eq 125 ] && status="stopped: machine slept"
  [ -f "$RES/$id.md" ] || status="$status, no result file"
  echo "| $id | $status | $start_h | $(date '+%H:%M') | $minutes | $rc | $commit |" >> "$SUMMARY"
  [ $rc -eq 0 ] && touch "$RES/$id.done"
  log "END $id rc=$rc ${minutes}min commit=$commit"
  if [ $rc -eq 125 ]; then log "stopping the run after sleep; restart run.sh when the machine stays awake"; break; fi
done

# HTML copy of the summary for reading in the morning
python3 - "$SUMMARY" <<'EOF'
import html, sys
rows = [l.strip().strip("|").split("|") for l in open(sys.argv[1]) if l.startswith("|")]
head, body = rows[0], [r for r in rows[2:]]
cells = lambda r, t: "".join(f"<{t}>{html.escape(c.strip())}</{t}>" for c in r)
out = ("<html><head><meta charset='utf-8'><title>Night run</title><style>"
       "table{border-collapse:collapse}td,th{border:1px solid #999;padding:4px 8px}"
       "</style></head><body><h1>Night run summary</h1><table><tr>" + cells(head, "th") + "</tr>"
       + "".join("<tr>" + cells(r, "td") + "</tr>" for r in body) + "</table></body></html>")
open(sys.argv[1].replace(".md", ".html"), "w").write(out)
EOF
( cd "$REPO" && git add scripts/night_run/results/summary.md scripts/night_run/results/summary.html \
    && git commit -q -m "chore(night-run): summary $(date '+%F %H:%M')" ) || true
log "night run finished"
