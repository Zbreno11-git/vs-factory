"""Catálogo SQLite: fonte de verdade de gravações, sets, fontes, separações, renders, jobs e eventos."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS: list[str] = [
    # 001 — esquema mínimo da spec 02 seção 3
    """
    CREATE TABLE recordings (
        id TEXT PRIMARY KEY,
        artist TEXT NOT NULL, title TEXT NOT NULL, version TEXT NOT NULL DEFAULT '',
        artist_norm TEXT NOT NULL, title_norm TEXT NOT NULL,
        album TEXT, duration_ms INTEGER, isrc TEXT, genre TEXT, external_ids TEXT,
        selected_asset TEXT REFERENCES assets(sha256),
        selection_reason TEXT, selection_manual INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        UNIQUE(artist_norm, title_norm, version)
    );
    CREATE TABLE sets (id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE set_items (
        set_id TEXT NOT NULL REFERENCES sets(id), position INTEGER NOT NULL,
        recording_id TEXT NOT NULL REFERENCES recordings(id),
        approved_render TEXT, PRIMARY KEY(set_id, position)
    );
    CREATE TABLE assets (
        sha256 TEXT PRIMARY KEY, rel_path TEXT NOT NULL, bytes INTEGER NOT NULL,
        codec TEXT, sample_rate INTEGER, channels INTEGER, duration_s REAL, samples INTEGER,
        provenance TEXT, allowed_scope TEXT, created_at TEXT NOT NULL
    );
    CREATE TABLE separations (
        key TEXT PRIMARY KEY, asset_sha256 TEXT NOT NULL REFERENCES assets(sha256),
        provider TEXT NOT NULL, model TEXT NOT NULL, options TEXT NOT NULL,
        remote_hash TEXT, state TEXT NOT NULL, rel_dir TEXT,
        drums_sha256 TEXT, bass_sha256 TEXT, manifest TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE TABLE renders (
        id TEXT PRIMARY KEY, recording_id TEXT NOT NULL REFERENCES recordings(id),
        revision INTEGER NOT NULL, separation_key TEXT NOT NULL REFERENCES separations(key),
        parent_id TEXT REFERENCES renders(id), render_key TEXT NOT NULL,
        params TEXT NOT NULL, metrics TEXT, rel_dir TEXT NOT NULL, status TEXT NOT NULL,
        approved_scope TEXT, created_at TEXT NOT NULL,
        UNIQUE(recording_id, revision)
    );
    CREATE TABLE requests (request_id TEXT PRIMARY KEY, op TEXT NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, op_key TEXT NOT NULL,
        state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, lease_owner TEXT, lease_until TEXT,
        next_attempt_at TEXT, last_error TEXT, payload TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE UNIQUE INDEX jobs_active_op ON jobs(op_key) WHERE state NOT IN ('done','failed','cancelled');
    CREATE TABLE events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER, subject TEXT, at TEXT NOT NULL,
        old_state TEXT, new_state TEXT, reason TEXT, cost TEXT
    );
    """,
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Catalog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, isolation_level=None, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self._migrate()

    def _migrate(self) -> None:
        v = self.db.execute("PRAGMA user_version").fetchone()[0]
        for i, sql in enumerate(MIGRATIONS[v:], start=v + 1):
            with self.tx():
                for stmt in _split(sql):
                    self.db.execute(stmt)
                self.db.execute(f"PRAGMA user_version={i}")

    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def q(self, sql: str, *args):
        return self.db.execute(sql, args).fetchall()

    def one(self, sql: str, *args):
        return self.db.execute(sql, args).fetchone()

    def event(self, subject: str, old: str | None, new: str | None, reason: str = "", job_id=None, cost="0") -> None:
        self.db.execute(
            "INSERT INTO events(job_id,subject,at,old_state,new_state,reason,cost) VALUES(?,?,?,?,?,?,?)",
            (job_id, subject, now(), old, new, reason[:500], cost),
        )

    # idempotência por request_id
    def request_result(self, request_id: str):
        r = self.one("SELECT result FROM requests WHERE request_id=?", request_id)
        return json.loads(r["result"]) if r else None

    def save_request(self, request_id: str, op: str, result: dict) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO requests(request_id,op,result,created_at) VALUES(?,?,?,?)",
            (request_id, op, json.dumps(result, ensure_ascii=False), now()),
        )

    def close(self) -> None:
        self.db.close()


def _split(sql: str) -> list[str]:
    return [s.strip() for s in sql.split(";") if s.strip()]
