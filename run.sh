#!/usr/bin/env bash
# macOS/Linux wrapper. All logic lives in manage.py (shared with Windows).
# Use another port with:  PORT=9000 ./run.sh
cd "$(dirname "$0")"
for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    exec "$candidate" manage.py run
  fi
done
echo "ERROR: Python 3.10+ is required. Install it (macOS: 'brew install python') and re-run." >&2
exit 1
