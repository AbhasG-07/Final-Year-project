#!/usr/bin/env bash
# Start FabricSpec for a laptop + phone LAN demo and generate a QR code.
# Usage: bash scripts/run_lan_demo.sh
set -euo pipefail

REPO="/home/abhas/fabricspec"
cd "$REPO"

if [ ! -f .env ]; then
  echo "Missing $REPO/.env"
  echo "Copy .env.example to .env and add FABRICSPEC_OPENCODE_API_KEY."
  exit 1
fi

if [ ! -x backend/.venv/bin/uvicorn ]; then
  echo "Backend venv missing. Run:"
  echo "  python3 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt"
  exit 1
fi

# Build the frontend if it has not been built yet.
if [ ! -f frontend/dist/index.html ]; then
  echo "Building frontend (one-time)..."
  export PATH="$HOME/.local/node/bin:$PATH"
  (cd frontend && npm ci --no-fund --no-audit && npm run build)
fi

# Stop any previous demo server, then start on all interfaces.
pkill -f "[u]vicorn app.main:app" 2>/dev/null || true
sleep 1
cd backend
nohup .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 </dev/null >/tmp/fabricspec-uvicorn.log 2>&1 &
disown
echo $! >/tmp/fabricspec-uvicorn.pid
cd "$REPO"

# Wait for the API.
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
  echo "Backend did not start. Check /tmp/fabricspec-uvicorn.log"
  exit 1
fi

# Use the source address of the default route (the Wi-Fi/network the phone shares).
IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i=1; i<=NF; i++) if ($i=="src") {print $(i+1); exit}}')
if [ -z "${IP:-}" ]; then
  IP=$(hostname -I | awk '{print $1}')
fi
URL="http://${IP}:8000"
QR="$HOME/Desktop/fabricspec-lan-qr.png"

backend/.venv/bin/python - "$URL" "$QR" <<'PY'
import sys, qrcode
url, out = sys.argv[1], sys.argv[2]
qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20, border=4)
qr.add_data(url)
qr.make(fit=True)
qr.make_image(fill_color="#26241F", back_color="#FFFDF9").save(out)
PY

echo ""
echo "FabricSpec is running."
echo "  Laptop:  http://127.0.0.1:8000"
echo "  Phone:   ${URL}   (same Wi-Fi as this laptop)"
echo "  QR:      ${QR}"
echo ""
echo "If the phone cannot connect: disable VPN, avoid guest Wi-Fi/client isolation,"
echo "or allow port 8000: sudo ufw allow 8000/tcp"
echo "Stop the demo server: kill \$(cat /tmp/fabricspec-uvicorn.pid)"
echo ""

if command -v xdg-open >/dev/null 2>&1; then
  nohup xdg-open http://127.0.0.1:8000 </dev/null >/dev/null 2>&1 &
  nohup xdg-open "$QR" </dev/null >/dev/null 2>&1 &
  disown -a || true
fi
