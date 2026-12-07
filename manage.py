#!/usr/bin/env python3
"""Cross-platform setup/run helper (Windows, macOS, Linux). Standard library only.

    python manage.py setup   # venv + dependencies + frontend build + tests
    python manage.py run     # start the app (runs setup first if needed)
    python manage.py share   # start the app + a public tunnel link for friends
    python manage.py stop    # stop a leftover copy of the app that is still using the port
    python manage.py backup               # back up the database right now
    python manage.py backup-dir [folder]  # show / set where backups are saved
    python manage.py restore [file|latest]  # list backups / restore one (stop the app first)

Normally you use the wrappers instead: setup.bat / run.bat on Windows,
./setup.sh / ./run.sh on macOS and Linux.
"""

import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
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


def port_in_use(port):
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=0.5):
            return True
    except OSError:
        return False


def fail_if_port_busy(port):
    """A leftover copy of the app on this port would silently serve OLD code."""
    if not port_in_use(port):
        return
    stop_cmd = "stop.bat" if IS_WIN else "./stop.sh"
    fail(
        f"Port {port} is already in use - an older copy of the app is probably still running,\n"
        "and it would serve OLD code (new pages talking to an old backend).\n"
        f"Stop it with:   {stop_cmd}\n"
        "then run this again. (Or use another port, e.g. PORT=9000.)"
    )


def listening_pids(port):
    """Process IDs that are listening on the given TCP port."""
    pids = set()
    if IS_WIN:
        for proto in ("TCP", "TCPv6"):
            out = subprocess.run(
                ["netstat", "-ano", "-p", proto], capture_output=True, text=True
            ).stdout
            for line in out.splitlines():
                parts = line.split()
                if (
                    len(parts) >= 5
                    and parts[3] == "LISTENING"
                    and parts[1].rsplit(":", 1)[-1] == str(port)
                    and parts[4].isdigit()
                ):
                    pids.add(int(parts[4]))
    else:
        out = subprocess.run(
            ["lsof", "-ti", f"tcp:{port}", "-sTCP:LISTEN"], capture_output=True, text=True
        ).stdout
        pids = {int(p) for p in out.split() if p.isdigit()}
    return pids


def stop():
    """Stop whatever is still running on the app's port (e.g. a leftover old copy)."""
    port = os.environ.get("PORT", "8000")
    pids = sorted(listening_pids(port))
    if not pids:
        print(f"Nothing is running on port {port}.")
        return
    print(f"These process IDs are using port {port}: {', '.join(map(str, pids))}")
    if input("Stop them? [y/N]: ").strip().lower() != "y":
        print("Nothing was changed.")
        return
    for pid in pids:
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    time.sleep(1)
    if port_in_use(port):
        print(f"Port {port} is still busy. Close the window that is running the app and try again.")
    else:
        print(f"Stopped. Port {port} is free.")


def wait_for_server(proc, port, timeout=60):
    """True once the app accepts connections; False if it exits first or never starts."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        if port_in_use(port):
            return True
        time.sleep(0.3)
    return False


def stop_process(proc):
    """Stop a child AND everything it started. On Windows the venv's python.exe is only a
    launcher, so terminate() alone can leave the real server running in the background."""
    if proc.poll() is not None:
        return
    if IS_WIN:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def ensure_ready():
    if not VENV_PY.exists() or not (FRONTEND / "node_modules").is_dir() or not (FRONTEND / "dist").is_dir():
        print("==> First run on this machine - running setup...")
        setup()
    elif frontend_stale():
        print("==> Frontend source changed - rebuilding...")
        sh([shutil.which("npm"), "run", "build", "--silent"], cwd=FRONTEND)


def share():
    """Start the app AND a Cloudflare quick tunnel, then print the public URL."""
    cloudflared = shutil.which("cloudflared")
    if not cloudflared:
        install = (
            "winget install Cloudflare.cloudflared   (then open a NEW terminal)"
            if IS_WIN
            else "brew install cloudflared"
        )
        fail(f"cloudflared is not installed. Install it with:\n    {install}\nthen run this again.")

    ensure_ready()
    port = os.environ.get("PORT", "8000")
    fail_if_port_busy(port)

    server = subprocess.Popen(
        [str(VENV_PY), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port],
        cwd=BACKEND,
    )
    if not wait_for_server(server, port):
        stop_process(server)
        fail("The app did not start - see the messages above.")

    tunnel = subprocess.Popen(
        [cloudflared, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    # If the app dies later, close the tunnel too so this command exits instead of
    # leaving a public link that points at nothing.
    def watch_server():
        server.wait()
        stop_process(tunnel)

    threading.Thread(target=watch_server, daemon=True).start()

    url_pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    announced = False
    try:
        for line in tunnel.stdout:
            match = url_pattern.search(line)
            if match and not announced:
                announced = True
                url = match.group(0)
                print("\n" + "=" * 62)
                print("  SHARE THIS LINK WITH YOUR FRIENDS:")
                print(f"  {url}")
                print("  (changes every time you restart; keep this window open)")
                print("=" * 62 + "\n", flush=True)
            elif "ERR" in line or "error" in line.lower():
                print(line.rstrip(), flush=True)
        # the output ended: the tunnel or the app stopped on its own
        print("\nThe app or the tunnel stopped. Check the messages above and run again.")
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        for proc in (tunnel, server):
            stop_process(proc)


def run():
    ensure_ready()

    port = os.environ.get("PORT", "8000")
    fail_if_port_busy(port)
    ip = lan_ip()
    print("\n==> Challenge Board running:")
    print(f"    this computer : http://localhost:{port}")
    if ip:
        print(f"    same Wi-Fi    : http://{ip}:{port}")
    print("    (Ctrl+C to stop)\n")

    cmd = [str(VENV_PY), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port]
    server = subprocess.Popen(cmd, cwd=BACKEND)
    try:
        server.wait()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        stop_process(server)


def _backup_module():
    sys.path.insert(0, str(BACKEND))
    from app import backup  # standard library only, so no venv needed

    return backup


def backup_now():
    """Make a backup right now."""
    backup = _backup_module()
    path = backup.make_backup()
    if path is None:
        fail("There is no database to back up yet. Start the app and create an account first.")
    dest = backup.backup_dir()
    print(f"Backup saved: {path}")
    print(f"Folder: {dest}  ({len(backup.list_backups(dest))} backups kept, newest 28 are retained)")


def backup_dir_cmd(folder=None):
    """Show or set the folder backups are written to."""
    backup = _backup_module()
    if folder is None:
        print(f"Backups go to: {backup.backup_dir()}")
        print("Change it with:  backup-dir <folder>   (e.g. a OneDrive / Google Drive / Dropbox folder)")
        return
    dest = Path(folder).expanduser()
    try:
        dest.mkdir(parents=True, exist_ok=True)
        probe = dest / ".write-test"
        probe.write_text("ok")
        probe.unlink()
    except OSError as exc:
        fail(f"Cannot write to that folder: {exc}")
    backup.CONFIG_FILE.write_text(str(dest.resolve()) + "\n", encoding="utf-8")
    print(f"Backups will now be saved to: {dest.resolve()}")
    print("Restart the app for it to take effect. Run 'backup' to make one now.")


def restore_cmd(which=None):
    """Replace the current database with a backup (stop the app first)."""
    backup = _backup_module()
    dest = backup.backup_dir()
    available = backup.list_backups(dest)

    if which is None:
        if not available:
            fail(f"No backups found in {dest}")
        print(f"Backups in {dest} (newest last):")
        for p in available:
            print(f"  {p.name}")
        print("\nRestore one with:  restore <file name>   or   restore latest")
        return

    if which == "latest":
        if not available:
            fail(f"No backups found in {dest}")
        source = available[-1]
    else:
        source = Path(which)
        if not source.is_file():
            source = dest / which
    try:
        backup.validate_backup(source)
    except ValueError as exc:
        fail(str(exc))

    print(f"This will REPLACE the current database with: {source}")
    print("Make sure the app is stopped first. The current database is saved before replacing it.")
    if input("Type YES to continue: ").strip() != "YES":
        print("Cancelled. Nothing was changed.")
        return
    safety = backup.restore(source)
    if safety:
        print(f"Previous database saved as: {safety}")
    print("Restore complete. Start the app again.")


if __name__ == "__main__":
    simple = {"setup": setup, "run": run, "share": share, "stop": stop, "backup": backup_now}
    with_arg = {"backup-dir": backup_dir_cmd, "restore": restore_cmd}
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in simple:
        simple[args[0]]()
    elif 1 <= len(args) <= 2 and args[0] in with_arg:
        with_arg[args[0]](*args[1:])
    else:
        print(__doc__)
        sys.exit(2)
