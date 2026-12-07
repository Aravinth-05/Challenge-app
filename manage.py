#!/usr/bin/env python3
"""Cross-platform setup/run helper (Windows, macOS, Linux). Standard library only.

    python manage.py setup   # venv + dependencies + frontend build + tests
    python manage.py run     # start the app (runs setup first if needed)

Normally you use the wrappers instead: setup.bat / run.bat on Windows,
./setup.sh / ./run.sh on macOS and Linux.
"""

import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / "venv"
IS_WIN = os.name == "nt"
VENV_PY = VENV / ("Scripts/python.exe" if IS_WIN else "bin/python")


def fail(msg):
    print(f"\nERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def sh(cmd, cwd=None):
    """Run a command, stopping the whole script with a clear message if it fails."""
    try:
        subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)
    except subprocess.CalledProcessError:
        fail(f"Command failed: {' '.join(str(c) for c in cmd)}")
    except FileNotFoundError:
        fail(f"Command not found: {cmd[0]}")


def check_prerequisites():
    if sys.version_info < (3, 10):
        fail(
            f"Python 3.10+ is required (running {sys.version.split()[0]}). "
            "Install it from python.org (Windows: tick 'Add python.exe to PATH') "
            "or 'brew install python' on macOS."
        )
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node or not npm:
        fail(
            "Node.js 20+ is required but was not found. Install the LTS version "
            "from https://nodejs.org (macOS: 'brew install node'), then re-run."
        )
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    try:
        major = int(out.lstrip("v").split(".")[0])
    except ValueError:
        major = 0
    if major < 20:
        fail(f"Node.js 20+ is required (found {out or 'unknown version'}).")
    print(f"==> Using Python {sys.version.split()[0]} and Node {out}")
    return npm


def setup():
    npm = check_prerequisites()

    print("==> Backend: creating virtualenv and installing dependencies...")
    if not VENV_PY.exists():
        shutil.rmtree(VENV, ignore_errors=True)  # drop a venv copied from another machine
        sh([sys.executable, "-m", "venv", VENV])
    sh([VENV_PY, "-m", "pip", "install", "--quiet", "--upgrade", "pip"])
    sh([VENV_PY, "-m", "pip", "install", "--quiet", "-r", BACKEND / "requirements.txt"])

    print("==> Frontend: installing dependencies and building...")
    sh([npm, "ci", "--no-audit", "--no-fund", "--loglevel=error"], cwd=FRONTEND)
    sh([npm, "run", "build", "--silent"], cwd=FRONTEND)

    print("==> Running tests...")
    sh([VENV_PY, "-m", "pytest", "tests", "-q"], cwd=BACKEND)

    print("\nSetup complete. Start the app with:", "run.bat" if IS_WIN else "./run.sh")


def frontend_stale():
    built = FRONTEND / "dist" / "index.html"
    if not built.exists():
        return True
    built_at = built.stat().st_mtime
    watched = [FRONTEND / "index.html", FRONTEND / "package.json"]
    watched += [p for p in (FRONTEND / "src").rglob("*") if p.is_file()]
    return any(p.stat().st_mtime > built_at for p in watched if p.exists())


def lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # no packet is actually sent
            return s.getsockname()[0]
    except OSError:
        return None


def run():
    if not VENV_PY.exists() or not (FRONTEND / "node_modules").is_dir() or not (FRONTEND / "dist").is_dir():
        print("==> First run on this machine - running setup...")
        setup()
    elif frontend_stale():
        print("==> Frontend source changed - rebuilding...")
        sh([shutil.which("npm"), "run", "build", "--silent"], cwd=FRONTEND)

    port = os.environ.get("PORT", "8000")
    ip = lan_ip()
    print("\n==> Challenge Board running:")
    print(f"    this computer : http://localhost:{port}")
    if ip:
        print(f"    same Wi-Fi    : http://{ip}:{port}")
    print("    (Ctrl+C to stop)\n")

    cmd = [str(VENV_PY), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port]
    try:
        subprocess.run(cmd, cwd=BACKEND)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    commands = {"setup": setup, "run": run}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        print(__doc__)
        sys.exit(2)
    commands[sys.argv[1]]()
