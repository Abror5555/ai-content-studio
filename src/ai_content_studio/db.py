"""SQLite baza (`<ma'lumotlar papkasi>/studio.db`): vazifalar, qadamlar, fayllar indeksi, sarf jadvali.

WAL rejimi, har oqim (thread) uchun alohida ulanish, sxema versiyasi `PRAGMA user_version`.
v0.2 dagi `assets.json` birinchi ulanishda bazaga ko'chiriladi (fayl `assets.json.migrated` bo'lib qoladi).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path

from .config import get_settings

SCHEMA = [
    # 1-versiya
    """
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        kind TEXT NOT NULL,
        runner TEXT,
        title TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL,
        progress REAL NOT NULL DEFAULT 0,
        message TEXT NOT NULL DEFAULT '',
        params_json TEXT,
        result_json TEXT,
        error TEXT,
        error_code TEXT,
        error_detail_json TEXT,
        cost_estimate_usd REAL,
        cost_approved_usd REAL,
        cost_spent_usd REAL NOT NULL DEFAULT 0,
        attempts INTEGER NOT NULL DEFAULT 0,
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL
    );
    CREATE INDEX IF NOT EXISTS jobs_created ON jobs(created_at DESC);
    CREATE TABLE IF NOT EXISTS steps (
        job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
        key TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT '',
        model TEXT NOT NULL DEFAULT '',
        external_id TEXT,
        attempt INTEGER NOT NULL DEFAULT 0,
        output_json TEXT,
        cost_usd REAL NOT NULL DEFAULT 0,
        error TEXT,
        started_at REAL,
        finished_at REAL,
        PRIMARY KEY (job_id, key)
    );
    CREATE TABLE IF NOT EXISTS assets (
        id TEXT PRIMARY KEY,
        filename TEXT NOT NULL,
        kind TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT '',
        prompt TEXT NOT NULL DEFAULT '',
        size INTEGER NOT NULL DEFAULT 0,
        meta_json TEXT NOT NULL DEFAULT '{}',
        created_at REAL NOT NULL
    );
    CREATE INDEX IF NOT EXISTS assets_created ON assets(created_at DESC);
    CREATE TABLE IF NOT EXISTS cost_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT,
        step_key TEXT,
        provider TEXT NOT NULL DEFAULT '',
        model TEXT NOT NULL DEFAULT '',
        usage_json TEXT NOT NULL DEFAULT '{}',
        usd REAL NOT NULL DEFAULT 0,
        created_at REAL NOT NULL
    );
    CREATE INDEX IF NOT EXISTS cost_job ON cost_ledger(job_id);
    """,
]

_local = threading.local()
_init_lock = threading.Lock()
_initialized: set[str] = set()


def path() -> Path:
    return get_settings().storage_dir / "studio.db"


def connect() -> sqlite3.Connection:
    p = str(path())
    conn: sqlite3.Connection | None = getattr(_local, "conns", {}).get(p)
    if conn is None:
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(p, timeout=30, isolation_level=None)  # autocommit; tranzaksiyalar qo'lda
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=30000")
        if not hasattr(_local, "conns"):
            _local.conns = {}
        _local.conns[p] = conn
    if p not in _initialized:
        with _init_lock:
            if p not in _initialized:
                _migrate(conn)
                _initialized.add(p)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i, script in enumerate(SCHEMA[version:], start=version + 1):
        conn.executescript(script)
        conn.execute(f"PRAGMA user_version={i}")
    _import_assets_json(conn)


def _import_assets_json(conn: sqlite3.Connection) -> None:
    legacy = get_settings().storage_dir / "assets.json"
    if not legacy.exists():
        return
    try:
        items = json.loads(legacy.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        for item in items.values():
            conn.execute(
                "INSERT OR IGNORE INTO assets(id, filename, kind, source, prompt, size, meta_json, created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (item["id"], item["filename"], item.get("kind", "file"), item.get("source", ""),
                 item.get("prompt", ""), int(item.get("size", 0)), json.dumps(item.get("meta") or {}, ensure_ascii=False),
                 float(item.get("created_at") or time.time())))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    legacy.replace(legacy.with_name("assets.json.migrated"))


def reset_for_tests() -> None:
    """Testlar uchun: ulanishlarni yopadi (ma'lumotlar papkasi almashganda)."""
    for conn in getattr(_local, "conns", {}).values():
        conn.close()
    _local.conns = {}
    _initialized.clear()
