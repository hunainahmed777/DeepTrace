#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ -x .venv/bin/uvicorn && -f frontend/dist/index.html ]] || { echo 'Run ./setup.sh first'; exit 1; }
mkdir -p .runtime
exec 9>.runtime/start.lock
flock 9
source .venv/bin/activate
if [[ -f .runtime/pid && -f .runtime/url ]] && kill -0 "$(cat .runtime/pid)" 2>/dev/null && curl -fsS "$(cat .runtime/url)/api/status" >/dev/null; then cat .runtime/url; exit 0; fi
python -c 'from backend.store import db; from backend.api import status; print(status()); db().__enter__()'
port=$(python - <<'PY'
import socket
for p in range(8000,8100):
    with socket.socket() as s:
        try:s.bind(("127.0.0.1",p))
        except OSError:continue
        print(p);break
else:raise SystemExit("No localhost port available")
PY
)
url="http://127.0.0.1:$port"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 nohup python -m uvicorn backend.api:app --host 127.0.0.1 --port "$port" 9>&- >.runtime/server.log 2>&1 </dev/null &
pid=$!
for attempt in {1..80}; do
  if curl -fsS "$url/api/status" >/dev/null 2>&1; then echo "$pid" > .runtime/pid; echo "$url" | tee .runtime/url; exit 0; fi
  kill -0 "$pid" 2>/dev/null || break
  sleep .25
done
cat .runtime/server.log >&2
exit 1
