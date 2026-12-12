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
TASK_TIMEOUT="${TASK_TIMEOUT:-75m}"     # hard cap per task (the task itself aims at 60 min)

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
  ( cd "$REPO" && timeout "$TASK_TIMEOUT" kiro-cli chat --no-interactive --trust-all-tools "$prompt" < /dev/null ) \
      > "$LOGS/$id.log" 2>&1
  rc=$?
  end=$(date +%s); minutes=$(( (end - start + 59) / 60 ))
  commit=$(git -C "$REPO" log -1 --format=%h)
  status="done"; [ $rc -ne 0 ] && status="exit $rc"; [ $rc -eq 124 ] && status="timeout"
  [ -f "$RES/$id.md" ] || status="$status, no result file"
  echo "| $id | $status | $start_h | $(date '+%H:%M') | $minutes | $rc | $commit |" >> "$SUMMARY"
  [ $rc -eq 0 ] && touch "$RES/$id.done"
  log "END $id rc=$rc ${minutes}min commit=$commit"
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
