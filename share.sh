#!/usr/bin/env bash
# Share the local demo through a public https link (Cloudflare quick tunnel, no account needed).
#
#   ./share.sh                 start the demo (./run.sh) if it is not running, then open a tunnel
#   PORT=8000 ./share.sh       port of the local demo
#   DS=disease ./share.sh      dataset the printed link opens on (default: disease)
#
# The link looks like https://<random-words>.trycloudflare.com and works while this
# script runs; Ctrl+C stops both the tunnel and the demo it started.  A new link is
# issued every time.  For a fixed domain (like cs313.lethienquan.site) you need a
# named Cloudflare tunnel on a domain you own, see README "Chia sẻ link công khai".
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8000}"
DS="${DS:-disease}"

if ! command -v cloudflared >/dev/null 2>&1; then
  cat <<'EOF'
Chưa có cloudflared. Cài một lần (Ubuntu/Debian, x86_64):

  curl -L -o /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
  sudo dpkg -i /tmp/cloudflared.deb

macOS: brew install cloudflared · Windows: winget install --id Cloudflare.cloudflared
Rồi chạy lại ./share.sh
EOF
  exit 1
fi

SERVER_PID=""
cleanup() { [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

if ! curl -fsS "http://127.0.0.1:${PORT}/api/datasets" >/dev/null 2>&1; then
  echo "==> Khởi động demo trên cổng ${PORT} (log: .share-server.log)"
  PORT="$PORT" NO_BROWSER=1 SKIP_FETCH="${SKIP_FETCH:-1}" ./run.sh > .share-server.log 2>&1 &
  SERVER_PID=$!
  for _ in $(seq 1 600); do
    curl -fsS "http://127.0.0.1:${PORT}/api/datasets" >/dev/null 2>&1 && break
    kill -0 "$SERVER_PID" 2>/dev/null || { echo "Demo không chạy được, xem .share-server.log"; exit 1; }
    sleep 1
  done
fi

echo "==> Mở tunnel công khai tới http://127.0.0.1:${PORT}"
cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:${PORT}" 2>&1 | while IFS= read -r line; do
  if [[ "$line" =~ (https://[a-z0-9-]+\.trycloudflare\.com) ]]; then
    url="${BASH_REMATCH[1]}"
    echo
    echo "  Link gửi nhóm:  ${url}/?ds=${DS}"
    echo "  (giữ cửa sổ này mở; Ctrl+C để dừng)"
    echo
  fi
done
