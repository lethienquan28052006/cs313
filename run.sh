#!/usr/bin/env bash
# One command to start the D-Tracker demo locally:  ./run.sh
#   PORT=8000          port to serve on
#   SKIP_FETCH=1       do not fetch on start; CRYPTO_AUTO defaults to 0 as well
#   CRYPTO_AUTO=1      explicitly enable the five-minute crypto updater even with SKIP_FETCH
#   NO_BROWSER=1       do not open a browser
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8000}"

# 1. python >= 3.10
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
[ -n "$PY" ] || { echo "Cần Python >= 3.10 (https://www.python.org/downloads/)"; exit 1; }

# 2. virtualenv + dependencies (only reinstalled when requirements.txt changes)
if [ ! -x .venv/bin/python ]; then
  echo "==> Tạo môi trường .venv bằng $PY"
  "$PY" -m venv .venv
fi
VPY=.venv/bin/python
if ! cmp -s requirements.txt .venv/.req-installed 2>/dev/null; then
  echo "==> Cài thư viện"
  "$VPY" -m pip install -q --upgrade pip
  "$VPY" -m pip install -q -r requirements.txt
  cp requirements.txt .venv/.req-installed
fi

# 3. fresh air quality data (falls back to the committed snapshot when offline)
if [ "${SKIP_FETCH:-0}" != "1" ]; then
  echo "==> Lấy dữ liệu chất lượng không khí mới nhất (Open-Meteo)"
  "$VPY" -m data_sources.airquality || echo "   (không tải được, dùng dữ liệu đã có trong data/processed/)"
  echo "==> Lấy dữ liệu Binance Spot 5 phút mới nhất"
  "$VPY" -m data_sources.crypto || echo "   (không tải được, dùng snapshot crypto hiện có nếu có)"
fi

# 4. run / resume the D-Tracker stream (cached in data/processed/state/)
for ds in aq_hourly aq_daily vn_air device pythonlib programming crypto covid ecommerce disease; do
  echo "==> D-Tracker stream: $ds"
  "$VPY" -m web.store "$ds"
done

# 5. serve
URL="http://localhost:${PORT}"
echo "==> Demo chạy tại $URL  (Ctrl+C để dừng)"
if [ "${NO_BROWSER:-0}" != "1" ]; then
  ( sleep 2; (command -v open >/dev/null && open "$URL") || (command -v xdg-open >/dev/null && xdg-open "$URL") || true ) >/dev/null 2>&1 &
fi
if [ -z "${CRYPTO_AUTO+x}" ]; then
  if [ "${SKIP_FETCH:-0}" = "1" ]; then CRYPTO_AUTO=0; else CRYPTO_AUTO=1; fi
fi
CRYPTO_AUTO="$CRYPTO_AUTO" exec "$VPY" -m uvicorn web.server:app --host 127.0.0.1 --port "$PORT"
