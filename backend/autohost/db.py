"""Database abstraction supporting PostgreSQL (production) and SQLite WAL (local)."""

from __future__ import annotations

import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .config import settings
from .mongo_sync import mongo_store
from .security import hash_password


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, database_url: Optional[str] = None) -> None:
        self.database_url = database_url or settings.database_url
        self.is_postgres = self.database_url.startswith(("postgres://", "postgresql://"))
        self._lock = threading.RLock()
        self._sqlite_conn: Optional[sqlite3.Connection] = None
        self._pg_module = None
        self._pg_pool = None

        if self.is_postgres:
            import psycopg2
            import psycopg2.extras
            import psycopg2.pool
            self._pg_module = psycopg2
            self._pg_extras = psycopg2.extras
            self._pg_pool = psycopg2.pool.ThreadedConnectionPool(1, 20, dsn=self.database_url)
        else:
            db_path = self.database_url.replace("sqlite:///", "", 1)
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            self._sqlite_conn = sqlite3.connect(db_path, check_same_thread=False, timeout=30.0)
            self._sqlite_conn.row_factory = sqlite3.Row
            self._sqlite_conn.execute("PRAGMA journal_mode=WAL;")
            self._sqlite_conn.execute("PRAGMA foreign_keys=ON;")
            self._sqlite_conn.execute("PRAGMA synchronous=NORMAL;")

    def _adapt_sql(self, sql: str) -> str:
        if not self.is_postgres:
            return sql
        # Convert ? placeholders to %s outside string literals
        return sql.replace("?", "%s")

    def _adapt_migration(self, sql: str) -> str:
        if not self.is_postgres:
            return sql
        adapted = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        return adapted

    @contextmanager
    def connection(self) -> Iterator[Any]:
        if self.is_postgres:
            conn = self._pg_pool.getconn()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                self._pg_pool.putconn(conn)
        else:
            with self._lock:
                assert self._sqlite_conn is not None
                try:
                    yield self._sqlite_conn
                    self._sqlite_conn.commit()
                except Exception:
                    self._sqlite_conn.rollback()
                    raise

    def execute(self, sql: str, params: tuple = ()) -> int:
        q = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute(q, params)
                    rc = cur.rowcount
            else:
                cur = conn.execute(q, params)
                rc = cur.rowcount
        mongo_store.notify_sql(sql)
        return rc

    def insert_returning_id(self, sql: str, params: tuple = ()) -> int:
        with self.connection() as conn:
            if self.is_postgres:
                q = self._adapt_sql(sql) + " RETURNING id"
                with conn.cursor() as cur:
                    cur.execute(q, params)
                    row = cur.fetchone()
                    rid = int(row[0]) if row else 0
            else:
                cur = conn.execute(sql, params)
                rid = int(cur.lastrowid or 0)
        mongo_store.notify_sql(sql)
        return rid

    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        q = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.is_postgres:
                with conn.cursor(cursor_factory=self._pg_extras.RealDictCursor) as cur:
                    cur.execute(q, params)
                    row = cur.fetchone()
                    return dict(row) if row else None
            else:
                cur = conn.execute(q, params)
                row = cur.fetchone()
                return dict(row) if row else None

    def fetch_all(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        q = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.is_postgres:
                with conn.cursor(cursor_factory=self._pg_extras.RealDictCursor) as cur:
                    cur.execute(q, params)
                    return [dict(r) for r in cur.fetchall()]
            else:
                cur = conn.execute(q, params)
                return [dict(r) for r in cur.fetchall()]

    def run_migrations(self) -> None:
        mig_dir = settings.root_dir / "migrations"
        files = sorted(mig_dir.glob("*.sql"))
        # Ensure schema_migrations exists first
        with self.connection() as conn:
            ddl = (
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)"
            )
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute(ddl)
            else:
                conn.execute(ddl)

        applied = {r["version"] for r in self.fetch_all("SELECT version FROM schema_migrations")}
        for fpath in files:
            if fpath.name in applied:
                continue
            raw_sql = fpath.read_text(encoding="utf-8")
            sql_text = self._adapt_migration(raw_sql)
            statements = [s.strip() for s in re.split(r";\s*\n", sql_text) if s.strip()]
            with self.connection() as conn:
                if self.is_postgres:
                    with conn.cursor() as cur:
                        for stmt in statements:
                            cur.execute(stmt)
                else:
                    for stmt in statements:
                        conn.execute(stmt)
            self.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (fpath.name, utc_now()),
            )

        if mongo_store.connect(self):
            mongo_store.hydrate_into_sqlite()
        self._ensure_bootstrap_admin()
        if mongo_store.enabled:
            mongo_store.backfill_all_to_mongo()

    def _ensure_bootstrap_admin(self) -> None:
        uname = (settings.admin_username or "sahil").strip().lower()
        email = settings.admin_email.strip().lower()
        existing = self.fetch_one(
            "SELECT id FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?",
            (email, uname),
        )
        if existing:
            self.execute(
                "UPDATE users SET password_hash = ?, role = 'admin', is_active = TRUE WHERE id = ?",
                (hash_password(settings.admin_password), existing["id"]),
            )
            return
        admin_id = "usr_" + uuid.uuid4().hex[:12]
        self.execute(
            "INSERT INTO users (id, email, username, password_hash, role, is_active, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                admin_id,
                email,
                uname,
                hash_password(settings.admin_password),
                "admin",
                True,
                utc_now(),
            ),
        )

    def close(self) -> None:
        mongo_store.close()
        if self._pg_pool is not None:
            self._pg_pool.closeall()
        if self._sqlite_conn is not None:
            self._sqlite_conn.close()


db = Database()
