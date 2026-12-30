"""SQLite persistence: pipeline job history + persistent lookup caches.

Caches make re-uploads and overlapping domains cheap — the original scripts
re-ran every DNS/WHOIS/geo lookup on every execution.
"""

import json
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    url_class TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    stage TEXT,
    progress_done INTEGER DEFAULT 0,
    progress_total INTEGER DEFAULT 0,
    message TEXT,
    error TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS cache_dns (
    domain TEXT PRIMARY KEY,
    ip TEXT,
    ttl REAL,
    ip_count INTEGER,
    ns_count INTEGER,
    fetched_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS cache_geo (
    ip TEXT PRIMARY KEY,
    country TEXT,
    latitude REAL,
    longitude REAL,
    organization TEXT,
    fetched_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS cache_whois (
    domain TEXT PRIMARY KEY,
    creation_date TEXT,
    expiration_date TEXT,
    registrar TEXT,
    registrant TEXT,
    fetched_at REAL NOT NULL
);
"""

TERMINAL_STATUSES = {"done", "failed", "cancelled"}


class Database:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    @contextmanager
    def _cursor(self) -> Iterator[sqlite3.Cursor]:
        with self._lock:
            cur = self._conn.cursor()
            try:
                yield cur
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
            finally:
                cur.close()

    # ------------------------------------------------------------------ jobs
    def create_job(self, url_class: str) -> str:
        job_id = uuid.uuid4().hex[:12]
        now = time.time()
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO jobs (id, url_class, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                (job_id, url_class, "queued", now, now),
            )
        return job_id

    def update_job(
        self,
        job_id: str,
        *,
        status: str | None = None,
        stage: str | None = None,
        progress_done: int | None = None,
        progress_total: int | None = None,
        message: str | None = None,
        error: str | None = None,
    ) -> None:
        fields, values = [], []
        for col, val in (
            ("status", status),
            ("stage", stage),
            ("progress_done", progress_done),
            ("progress_total", progress_total),
            ("message", message),
            ("error", error),
        ):
            if val is not None:
                fields.append(f"{col} = ?")
                values.append(val)
        if not fields:
            return
        fields.append("updated_at = ?")
        values.append(time.time())
        values.append(job_id)
        with self._cursor() as cur:
            cur.execute(f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?", values)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

    def list_jobs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            rows = cur.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def active_job(self) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute(
                "SELECT * FROM jobs WHERE status NOT IN ('done','failed','cancelled') "
                "ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    def fail_stale_jobs(self) -> int:
        """Mark jobs left non-terminal (e.g. after a server restart) as failed."""
        with self._cursor() as cur:
            cur.execute(
                "UPDATE jobs SET status='failed', error='interrupted by restart', "
                "updated_at=? WHERE status NOT IN ('done','failed','cancelled')",
                (time.time(),),
            )
            return cur.rowcount

    # ------------------------------------------------------------- dns cache
    def get_dns(self, domain: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM cache_dns WHERE domain = ?", (domain,)).fetchone()
        return dict(row) if row else None

    def put_dns(self, domain: str, ip: str | None, ttl: float | None,
                ip_count: int, ns_count: int) -> None:
        with self._cursor() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO cache_dns (domain, ip, ttl, ip_count, ns_count, fetched_at) "
                "VALUES (?,?,?,?,?,?)",
                (domain, ip, ttl, ip_count, ns_count, time.time()),
            )

    # ------------------------------------------------------------- geo cache
    def get_geo(self, ip: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM cache_geo WHERE ip = ?", (ip,)).fetchone()
        return dict(row) if row else None

    def put_geo(self, ip: str, country: str | None, lat: float | None,
                lon: float | None, org: str | None) -> None:
        with self._cursor() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO cache_geo (ip, country, latitude, longitude, organization, fetched_at) "
                "VALUES (?,?,?,?,?,?)",
                (ip, country, lat, lon, org, time.time()),
            )

    # ---------------------------------------------------------- whois cache
    def get_whois(self, domain: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM cache_whois WHERE domain = ?", (domain,)).fetchone()
        return dict(row) if row else None

    def put_whois(self, domain: str, creation: str | None, expiration: str | None,
                  registrar: str | None, registrant: Any) -> None:
        registrant_json = json.dumps(registrant, ensure_ascii=False) if registrant is not None else None
        with self._cursor() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO cache_whois (domain, creation_date, expiration_date, "
                "registrar, registrant, fetched_at) VALUES (?,?,?,?,?,?)",
                (domain, creation, expiration, registrar, registrant_json, time.time()),
            )

    def cache_stats(self) -> dict[str, int]:
        stats = {}
        with self._cursor() as cur:
            for table in ("cache_dns", "cache_geo", "cache_whois"):
                stats[table] = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        return stats
