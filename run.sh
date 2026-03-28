#!/bin/bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
source .venv/bin/activate

# Run collectors in background
python scripts/run_collectors.py >> data/app.log 2>&1 &

# Start server if not running
if ! lsof -i :8000 -t > /dev/null 2>&1; then
    nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 \
        --log-level warning >> data/server.log 2>&1 &
    sleep 2
fi

# Open as standalone app window (no tabs, no address bar)
open -na "Google Chrome" --args \
    --app=http://localhost:8000 \
    --window-size=1400,900 \
    --window-position=0,0
