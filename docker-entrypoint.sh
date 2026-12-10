#!/bin/bash
set -e

cd /app

# Restore saved settings and video cache from MongoDB (DATABASE_URL), if configured
python -m HELPERS.state_store restore || echo "[state] restore skipped"

# ---------------------------------------------------------------------------
# Light mode (LIGHT_MODE=1), for small hosts such as Render free (512 MB RAM):
#   - no web dashboard: a tiny HTTP server only keeps $PORT open
#   - optional keep-alive ping of the public URL, so the free instance
#     does not sleep after 15 minutes without inbound HTTP
#   - LOW_MEMORY=1 is implied (small limits, one download at a time)
# Settings come from environment variables (see CONFIG/config_env.py)
# when CONFIG/config.py is not present.
# ---------------------------------------------------------------------------
if [ "${LIGHT_MODE:-0}" = "1" ] || [ "${LIGHT_MODE:-0}" = "true" ]; then
    export LOW_MEMORY="${LOW_MEMORY:-1}"
    export MALLOC_ARENA_MAX="${MALLOC_ARENA_MAX:-2}"
    export PYTHONUNBUFFERED=1

    PORT="${PORT:-10000}"
    mkdir -p /tmp/health && echo ok > /tmp/health/index.html
    python -m http.server "$PORT" --bind 0.0.0.0 --directory /tmp/health >/dev/null 2>&1 &
    echo "[light] health endpoint listening on port $PORT"

    KEEPALIVE_URL="${KEEPALIVE_URL:-$RENDER_EXTERNAL_URL}"
    KEEPALIVE_INTERVAL="${KEEPALIVE_INTERVAL:-300}"
    if [ -n "$KEEPALIVE_URL" ] && [ "${KEEPALIVE:-1}" != "0" ]; then
        (
            sleep 60
            while true; do
                python -c "import sys, urllib.request
try: urllib.request.urlopen(sys.argv[1], timeout=30)
except Exception: pass" "$KEEPALIVE_URL/" >/dev/null 2>&1 || true
                # Drop leftover media older than 2 hours (small ephemeral disk)
                find /app/users -type f \( -name '*.mp4' -o -name '*.mkv' -o -name '*.webm' -o -name '*.part' \
                    -o -name '*.mp3' -o -name '*.m4a' -o -name '*.ytdl' \) -mmin +120 -delete 2>/dev/null || true
                sleep "$KEEPALIVE_INTERVAL"
            done
        ) &
        echo "[light] keep-alive ping every ${KEEPALIVE_INTERVAL}s to $KEEPALIVE_URL"
    fi

    if [ "${DASHBOARD_ENABLED:-0}" != "1" ]; then
        echo "Starting Telegram bot (light mode, no dashboard)..."
        exec python magic.py
    fi
fi

# Cleanup handler for termination signals
cleanup() {
    echo "Termination signal received, stopping processes..."
    kill $BOT_PID $DASHBOARD_PID 2>/dev/null || true
    wait $BOT_PID $DASHBOARD_PID 2>/dev/null || true
    exit 0
}

# Install signal handlers
trap cleanup SIGTERM SIGINT

# Read dashboard port from config (default: 5555)
DASHBOARD_PORT=$(python -c "from CONFIG.config import Config; print(getattr(Config, 'DASHBOARD_PORT', 5555))" 2>/dev/null || echo "5555")

# Start the bot in background
echo "Starting Telegram bot..."
python magic.py &
BOT_PID=$!

# The dashboard's web libraries are not in the base install: fetch them the first time it runs.
# A failed install must not stop the container (set -e): the bot keeps running without the dashboard.
DASHBOARD_PID=""
if python -c "import fastapi, uvicorn, jinja2, multipart" 2>/dev/null \
    || pip install --no-cache-dir -q -r requirements-dashboard.txt \
    || { echo "Dashboard libraries could not be installed: running without the dashboard"; false; }; then
    echo "Starting dashboard on port ${DASHBOARD_PORT}..."
    python -m uvicorn web.dashboard_app:app --host 0.0.0.0 --port ${DASHBOARD_PORT} &
    DASHBOARD_PID=$!
    echo "Bot and dashboard started"
    echo "Dashboard is available at http://localhost:${DASHBOARD_PORT}"
else
    echo "Bot started (no dashboard)"
fi

# Wait for processes to exit
wait $BOT_PID $DASHBOARD_PID
