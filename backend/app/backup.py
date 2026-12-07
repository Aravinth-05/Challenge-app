"""Automatic database backups. Standard library only (also used by manage.py).

- The app copies the database every 6 hours and keeps the newest 28 copies
  (about a week), using SQLite's online-backup API, so copies are consistent
  even while friends are using the app.
- Where copies go (first match wins):
    1. the BACKUP_DIR environment variable
    2. the folder named in backend/backup_dir.txt  (set with: manage.py backup-dir <folder>)
    3. <project>/backups/
  Point it at a OneDrive / Google Drive / Dropbox folder to survive losing the laptop.
"""

import os
import shutil
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DB_PATH = BACKEND_DIR / "challenge.db"
CONFIG_FILE = BACKEND_DIR / "backup_dir.txt"

INTERVAL_SECONDS = 6 * 60 * 60
KEEP = 28
STARTUP_MIN_GAP_SECONDS = 60 * 60  # restarting the app repeatedly won't flood backups


def backup_dir() -> Path:
    env = os.environ.get("BACKUP_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    if CONFIG_FILE.exists():
        text = CONFIG_FILE.read_text(encoding="utf-8").strip()
        if text:
            return Path(text).expanduser()
    return PROJECT_ROOT / "backups"


def list_backups(dest: Path) -> list[Path]:
    """Backup files, oldest first."""
    if not dest.is_dir():
        return []
    return sorted(dest.glob("challenge-*.db"))


def make_backup(db_path=DB_PATH, dest=None, keep=KEEP, min_gap=0):
    """Copy the database into the backup folder. Returns the new file, or None if skipped."""
    db_path = Path(db_path)
    dest = Path(dest) if dest else backup_dir()
    if not db_path.exists():
        return None
    dest.mkdir(parents=True, exist_ok=True)

    existing = list_backups(dest)
    if min_gap and existing and time.time() - existing[-1].stat().st_mtime < min_gap:
        return None

    target = dest / f"challenge-{datetime.now():%Y%m%d-%H%M%S}.db"
    tmp = target.with_name(target.name + ".tmp")
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(tmp))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    tmp.replace(target)  # a half-written file never looks like a finished backup

    for old in list_backups(dest)[:-keep]:
        try:
            old.unlink()
        except OSError:
            pass
    return target


def validate_backup(path) -> None:
    """Raise ValueError unless the file is a readable SQLite database holding this app's data."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"File not found: {path}")
    try:
        con = sqlite3.connect(str(path))
        try:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("The file is damaged (integrity check failed).")
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            con.close()
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"Not a valid database file: {exc}") from exc
    if not {"users", "questions", "daily_answers"} <= tables:
        raise ValueError("That file is not a Challenge Board database.")


def restore(src, db_path=DB_PATH, safety_dir=None):
    """Replace the live database with a backup. The current one is saved first.

    Returns the path of the safety copy (or None if there was no current database).
    The app must be stopped while this runs.
    """
    src, db_path = Path(src), Path(db_path)
    validate_backup(src)

    safety = None
    if db_path.exists():
        safety_dir = Path(safety_dir) if safety_dir else backup_dir()
        safety_dir.mkdir(parents=True, exist_ok=True)
        safety = safety_dir / f"before-restore-{datetime.now():%Y%m%d-%H%M%S}.db"
        shutil.copyfile(db_path, safety)

    tmp = db_path.with_name(db_path.name + ".restoring")
    shutil.copyfile(src, tmp)
    os.replace(tmp, db_path)
    return safety


def start_scheduler(interval=INTERVAL_SECONDS):
    """Run backups in a background thread: once at start-up, then every `interval` seconds.

    Returns a threading.Event; set it to stop the scheduler.
    """
    stop = threading.Event()

    def loop():
        first = True
        while not stop.is_set():
            try:
                path = make_backup(min_gap=STARTUP_MIN_GAP_SECONDS if first else 0)
                if path:
                    print(f"[backup] saved {path}", flush=True)
            except Exception as exc:  # never let a backup problem take the app down
                print(f"[backup] FAILED: {exc}", flush=True)
            first = False
            stop.wait(interval)

    threading.Thread(target=loop, daemon=True, name="db-backup").start()
    return stop
