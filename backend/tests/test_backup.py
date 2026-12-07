"""Tests for automatic backups and restore (all in temp folders - never the real database)."""

import sqlite3
import time

import pytest

from app import backup


def make_db(path, names=("Owner",)):
    con = sqlite3.connect(str(path))
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    con.execute("CREATE TABLE questions (id INTEGER PRIMARY KEY, text TEXT)")
    con.execute("CREATE TABLE daily_answers (id INTEGER PRIMARY KEY, user_id INTEGER)")
    con.executemany("INSERT INTO users (name) VALUES (?)", [(n,) for n in names])
    con.commit()
    con.close()


def user_names(path):
    con = sqlite3.connect(str(path))
    try:
        return [r[0] for r in con.execute("SELECT name FROM users ORDER BY id")]
    finally:
        con.close()


def test_backup_is_a_valid_copy_with_the_data(tmp_path):
    db = tmp_path / "live.db"
    make_db(db, ("Owner", "Priya"))
    out = backup.make_backup(db, tmp_path / "bk")
    assert out is not None and out.exists()
    assert user_names(out) == ["Owner", "Priya"]
    assert not list((tmp_path / "bk").glob("*.tmp"))


def test_no_database_means_no_backup(tmp_path):
    assert backup.make_backup(tmp_path / "missing.db", tmp_path / "bk") is None


def test_only_newest_copies_are_kept(tmp_path):
    db = tmp_path / "live.db"
    make_db(db)
    dest = tmp_path / "bk"
    dest.mkdir()
    for i in range(5):  # pre-existing older backups
        (dest / f"challenge-2026010{i + 1}-000000.db").write_bytes(b"x")
    backup.make_backup(db, dest, keep=3)
    names = [p.name for p in backup.list_backups(dest)]
    assert len(names) == 3
    assert "challenge-20260101-000000.db" not in names  # oldest pruned
    assert names[-1].startswith("challenge-2026") and names[-1] > "challenge-20260105-000000.db"


def test_startup_gap_skips_a_too_recent_backup(tmp_path):
    db = tmp_path / "live.db"
    make_db(db)
    dest = tmp_path / "bk"
    assert backup.make_backup(db, dest, min_gap=3600) is not None
    assert backup.make_backup(db, dest, min_gap=3600) is None  # just made one
    assert len(backup.list_backups(dest)) == 1


def test_backup_dir_priority(tmp_path, monkeypatch):
    cfg = tmp_path / "backup_dir.txt"
    monkeypatch.setattr(backup, "CONFIG_FILE", cfg)
    monkeypatch.delenv("BACKUP_DIR", raising=False)
    assert backup.backup_dir() == backup.PROJECT_ROOT / "backups"  # default

    cfg.write_text(str(tmp_path / "from-file") + "\n")
    assert backup.backup_dir() == tmp_path / "from-file"  # config file

    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "from-env"))
    assert backup.backup_dir() == tmp_path / "from-env"  # env wins


def test_restore_replaces_data_and_keeps_a_safety_copy(tmp_path):
    live = tmp_path / "live.db"
    make_db(live, ("Owner", "Priya", "Ravi"))
    good = backup.make_backup(live, tmp_path / "bk")

    # the "disaster": data is lost
    live.unlink()
    make_db(live, ("Owner",))

    safety = backup.restore(good, db_path=live, safety_dir=tmp_path / "bk")
    assert user_names(live) == ["Owner", "Priya", "Ravi"]
    assert safety is not None and user_names(safety) == ["Owner"]
    assert safety.name.startswith("before-restore-")
    # safety copies are not mistaken for regular backups (so they are never pruned)
    assert safety not in backup.list_backups(tmp_path / "bk")


def test_restore_works_when_there_is_no_current_database(tmp_path):
    src = tmp_path / "src.db"
    make_db(src, ("Owner", "Priya"))
    live = tmp_path / "fresh-laptop" / "challenge.db"
    live.parent.mkdir()
    assert backup.restore(src, db_path=live, safety_dir=tmp_path / "bk") is None
    assert user_names(live) == ["Owner", "Priya"]


def test_restore_rejects_bad_files_and_leaves_live_db_alone(tmp_path):
    live = tmp_path / "live.db"
    make_db(live, ("Owner",))

    junk = tmp_path / "junk.db"
    junk.write_bytes(b"this is not a database at all")
    with pytest.raises(ValueError):
        backup.restore(junk, db_path=live, safety_dir=tmp_path / "bk")

    other = tmp_path / "other.db"
    con = sqlite3.connect(str(other))
    con.execute("CREATE TABLE something_else (a INTEGER)")
    con.commit()
    con.close()
    with pytest.raises(ValueError):
        backup.restore(other, db_path=live, safety_dir=tmp_path / "bk")

    with pytest.raises(ValueError):
        backup.restore(tmp_path / "nope.db", db_path=live, safety_dir=tmp_path / "bk")

    assert user_names(live) == ["Owner"]  # untouched by every failed attempt


def test_scheduler_runs_at_startup_then_repeatedly_and_survives_errors(monkeypatch):
    calls = []

    def fake_make_backup(**kwargs):
        calls.append(kwargs)
        if len(calls) == 2:
            raise RuntimeError("disk full")  # one failure must not stop the schedule
        return None

    monkeypatch.setattr(backup, "make_backup", fake_make_backup)
    stop = backup.start_scheduler(interval=0.02)
    try:
        deadline = time.time() + 5
        while len(calls) < 3 and time.time() < deadline:
            time.sleep(0.02)
    finally:
        stop.set()
        time.sleep(0.2)  # let the thread exit before the patch is undone

    assert len(calls) >= 3
    assert calls[0] == {"min_gap": backup.STARTUP_MIN_GAP_SECONDS}  # start-up: skip if one is recent
    assert calls[1] == {"min_gap": 0}  # later runs always back up


def test_default_interval_and_retention_are_sensible():
    assert backup.INTERVAL_SECONDS == 6 * 3600
    assert backup.KEEP == 28
    assert backup.DB_PATH.name == "challenge.db"
