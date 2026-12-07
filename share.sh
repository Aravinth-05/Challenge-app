#!/usr/bin/env bash
# macOS/Linux wrapper: start the app plus a public tunnel link for friends.
cd "$(dirname "$0")"
for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    exec "$candidate" manage.py share
  fi
done
echo "ERROR: Python 3.10+ is required." >&2
exit 1
