"""Real-time logging hub: persistent DB + log file + secret redaction + live subscribers."""

from __future__ import annotations

import queue
import threading
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

from .config import settings
from .db import db, utc_now
from .env_manager import get_decrypted_env_dict
from .security import redact_secrets


class LogHub:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: Dict[str, Set[queue.Queue]] = defaultdict(set)
        self._global_subscribers: Set[queue.Queue] = set()
        self._secret_cache: Dict[str, List[str]] = {}

    def refresh_secrets(self, project_id: str) -> None:
        _, secrets_list = get_decrypted_env_dict(project_id)
        with self._lock:
            self._secret_cache[project_id] = secrets_list

    def _get_secrets(self, project_id: str) -> Iterable[str]:
        with self._lock:
            cached = self._secret_cache.get(project_id)
        if cached is None:
            self.refresh_secrets(project_id)
            with self._lock:
                cached = self._secret_cache.get(project_id, [])
        return cached

    def emit(
        self,
        project_id: str,
        message: str,
        level: str = "INFO",
        source: str = "system",
        deployment_id: str = "",
    ) -> Dict[str, Any]:
        lvl = level.upper()
        if lvl not in ("DEBUG", "INFO", "WARNING", "ERROR"):
            lvl = "INFO"

        clean_msg = redact_secrets(message.rstrip("\r\n"), self._get_secrets(project_id))
        ts = utc_now()

        row_id = db.insert_returning_id(
            "INSERT INTO log_entries (project_id, deployment_id, source, level, message, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, deployment_id, source, lvl, clean_msg, ts),
        )

        # Append to persistent file log
        log_file = settings.logs_dir / f"{project_id}.log"
        try:
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(f"[{ts}] [{lvl}] [{source}] {clean_msg}\n")
        except OSError:
            pass

        entry = {
            "id": row_id,
            "project_id": project_id,
            "deployment_id": deployment_id,
            "source": source,
            "level": lvl,
            "message": clean_msg,
            "created_at": ts,
        }

        with self._lock:
            targets = list(self._subscribers.get(project_id, ())) + list(self._global_subscribers)
        for q in targets:
            try:
                q.put_nowait(entry)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(entry)
                except Exception:
                    pass
        return entry

    def subscribe(self, project_id: Optional[str] = None) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=1000)
        with self._lock:
            if project_id:
                self._subscribers[project_id].add(q)
            else:
                self._global_subscribers.add(q)
        return q

    def unsubscribe(self, q: queue.Queue, project_id: Optional[str] = None) -> None:
        with self._lock:
            if project_id:
                self._subscribers[project_id].discard(q)
            else:
                self._global_subscribers.discard(q)

    def query(
        self,
        project_id: Optional[str] = None,
        deployment_id: Optional[str] = None,
        level: Optional[str] = None,
        source: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 300,
        after_id: int = 0,
    ) -> List[Dict[str, Any]]:
        clauses = ["id > ?"]
        params: List[Any] = [after_id]
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        if deployment_id:
            clauses.append("deployment_id = ?")
            params.append(deployment_id)
        if level and level.upper() != "ALL":
            clauses.append("level = ?")
            params.append(level.upper())
        if source and source != "all":
            clauses.append("source = ?")
            params.append(source)
        if search:
            clauses.append("LOWER(message) LIKE ?")
            params.append(f"%{search.lower()}%")

        sql = (
            "SELECT id, project_id, deployment_id, source, level, message, created_at "
            f"FROM log_entries WHERE {' AND '.join(clauses)} "
            "ORDER BY id DESC LIMIT ?"
        )
        params.append(min(max(limit, 1), 2000))
        rows = db.fetch_all(sql, tuple(params))
        rows.reverse()
        return rows

    def clear(self, project_id: str) -> None:
        db.execute("DELETE FROM log_entries WHERE project_id = ?", (project_id,))
        log_file = settings.logs_dir / f"{project_id}.log"
        if log_file.exists():
            try:
                log_file.write_text("", encoding="utf-8")
            except OSError:
                pass


log_hub = LogHub()
