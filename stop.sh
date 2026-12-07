#!/usr/bin/env bash
# Stop a leftover copy of the app that is still using the port (default 8000).
cd "$(dirname "$0")"
exec python3 manage.py stop
