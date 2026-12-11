#!/usr/bin/env bash
# State of War - Level Editor Launcher for Linux

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PORT=8088

if [ -d "$DIR/Editor" ]; then
    EDITOR_DIR="$DIR/Editor"
else
    EDITOR_DIR="$DIR"
fi

echo "=================================================="
echo "  State of War - Mission Architect (Level Editor)"
echo "  URL: http://localhost:$PORT"
echo "=================================================="

cd "$EDITOR_DIR"

if ! ss -tuln | grep -q ":$PORT "; then
    python3 app.py &
    sleep 1
else
    echo "Server již běží na portu $PORT."
fi

if [ -n "$DISPLAY" ] || [ -n "$WAYLAND_DISPLAY" ]; then
    if which xdg-open > /dev/null; then
        xdg-open "http://localhost:$PORT" > /dev/null 2>&1 &
    fi
fi

echo "Editor otevřen v prohlížeči na http://localhost:$PORT"
