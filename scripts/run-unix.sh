#!/usr/bin/env sh
# AIBOT Global Stock Research macOS/Linux launcher
set -eu
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if command -v python3 >/dev/null 2>&1; then
    exec python3 "$SCRIPT_DIR/stock.py" "$@"
fi
echo 'Python 3.11+ is required.' >&2
exit 3
