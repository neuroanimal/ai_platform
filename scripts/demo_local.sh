#!/usr/bin/env bash
# Starts the ai_platform REST API (port 8800) and the Streamlit app (port 8501) on 127.0.0.1
# with demo inputs ready, prints the URLs and stops both on Ctrl+C.
# Usage: scripts/demo_local.sh            (env: PYTHON, API_PORT, UI_PORT, DEMO_DIR)
# LOCAL ONLY, no authentication. Models come from the Hugging Face cache and are
# downloaded on first use of a page (translation, zero-shot, ...): OCR and PII need none.
cd "$(dirname "$0")/.." || exit 1
PYTHON="${PYTHON:-$HOME/repo/.venv.ai313/bin/python}"
API_PORT="${API_PORT:-8800}"
UI_PORT="${UI_PORT:-8501}"
DEMO_DIR="${DEMO_DIR:-/tmp/aip_demo_local}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}" TF_CPP_MIN_LOG_LEVEL=3

"$PYTHON" scripts/demo_local_samples.py "$DEMO_DIR" || exit 1
mkdir -p "$DEMO_DIR/logs"

pids=()
cleanup() {
  trap - INT TERM EXIT
  echo; echo "Stopping..."
  for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  echo "Stopped."
}
trap 'exit 130' INT TERM
trap cleanup EXIT

"$PYTHON" -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server \
  --host 127.0.0.1 --port "$API_PORT" >"$DEMO_DIR/logs/api.log" 2>&1 &
pids+=($!)
"$PYTHON" -m streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py \
  --server.address 127.0.0.1 --server.port "$UI_PORT" --server.headless true \
  --browser.gatherUsageStats false >"$DEMO_DIR/logs/streamlit.log" 2>&1 &
pids+=($!)

for _ in $(seq 1 60); do
  api=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$API_PORT/docs")
  ui=$(curl -s "http://127.0.0.1:$UI_PORT/_stcore/health")
  [ "$api" = 200 ] && [ "$ui" = ok ] && break
  sleep 1
done
echo "REST API (docs):  http://127.0.0.1:$API_PORT/docs   [HTTP $api]"
echo "Streamlit app:    http://127.0.0.1:$UI_PORT         [health: ${ui:-none}]"
echo "Demo inputs:      $DEMO_DIR  (ocr_sample.png, sample_pl.txt, sample_en.txt, sample_pii.txt, sample.html)"
echo "Try:  curl -s -F image=@$DEMO_DIR/ocr_sample.png http://127.0.0.1:$API_PORT/ocr"
echo "Logs: $DEMO_DIR/logs/   Ctrl+C stops both."
[ -n "$DEMO_ONESHOT" ] && exit 0
wait
