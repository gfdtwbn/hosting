"""MongoDB Atlas persistent store & write-through synchronization for AutoHost (`hosting` database)."""

from __future__ import annotations

import base64
import hashlib
import os
import queue
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .config import settings
from .security import safe_join

_SYNC_TABLES = (
    "users",
    "sessions",
    "projects",
    "project_files",
    "deployments",
    "env_vars",
    "upload_history",
    "recovery_events",
    "audit_logs",
    "log_entries",
)

_PRUNABLE_TABLES = {"users", "sessions", "projects", "project_files", "env_vars", "upload_history"}
_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", ".next", ".nuxt", ".cache"}
_MAX_BLOB_BYTES = 4 * 1024 * 1024  # 4 MB per file (well below 16 MB BSON doc cap)


def _extract_table_from_sql(sql: str) -> Optional[str]:
    m = re.match(
        r"^\s*(?:INSERT\s+(?:OR\s+\w+\s+)?INTO|UPDATE|DELETE\s+FROM)\s+([A-Za-z_][A-Za-z0-9_]*)",
        sql,
        re.I,
    )
    if not m:
        return None
    tbl = m.group(1).lower()
    return tbl if tbl in _SYNC_TABLES else None


class MongoStore:
    def __init__(self) -> None:
        self.enabled = False
        self.client = None
        self.mdb = None
        self.last_error = ""
        self._db_ref = None
        self._lock = threading.Lock()
        self._pending_tables: Set[str] = set()
        self._pending_files: Set[str] = set()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._last_log_id = 0
        self._hydrating = False

    def connect(self, db_ref: Any) -> bool:
        self._db_ref = db_ref
        uri = settings.mongo_uri.strip()
        if not uri:
            return False
        try:
            import pymongo  # type: ignore
            self.client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=8000)
            self.client.admin.command("ping")
            self.mdb = self.client[settings.mongo_db_name or "hosting"]
            self.enabled = True
            self.last_error = ""
            if self._worker is None or not self._worker.is_alive():
                self._stop.clear()
                self._worker = threading.Thread(target=self._loop, daemon=True, name="autohost-mongo-sync")
                self._worker.start()
            return True
        except Exception as exc:
            self.enabled = False
            self.last_error = str(exc)
            return False

    def hydrate_into_sqlite(self) -> Dict[str, int]:
        """Load persisted records and website files from MongoDB `hosting` into local SQLite & disk."""
        if not self.enabled or self.mdb is None or self._db_ref is None:
            return {}
        self._hydrating = True
        try:
            return self._hydrate_inner()
        finally:
            self._hydrating = False

    def _hydrate_inner(self) -> Dict[str, int]:
        stats: Dict[str, int] = {}
        # 1. Hydrate SQLite tables in dependency order
        for tbl in _SYNC_TABLES:
            col = self.mdb[tbl]
            docs = list(col.find({}))
            if not docs:
                continue
            restored = 0
            for doc in docs:
                doc_id = doc.pop("_id", None)
                if "id" not in doc and doc_id is not None:
                    doc["id"] = doc_id
                cols = [k for k in doc.keys() if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k)]
                if not cols:
                    continue
                placeholders = ", ".join("?" for _ in cols)
                col_list = ", ".join(cols)
                vals = tuple(doc[c] for c in cols)
                try:
                    existing = self._db_ref.fetch_one(f"SELECT id FROM {tbl} WHERE id = ?", (doc["id"],))
                    if not existing:
                        self._db_ref.execute(
                            f"INSERT OR IGNORE INTO {tbl} ({col_list}) VALUES ({placeholders})",
                            vals,
                        )
                        restored += 1
                except Exception:
                    pass
            stats[tbl] = restored

        # Track highest log_entries id
        row = self._db_ref.fetch_one("SELECT COALESCE(MAX(id), 0) AS m FROM log_entries")
        if row:
            self._last_log_id = int(row["m"])

        # 2. Restore any missing project files from website_file_blobs
        blob_count = 0
        for b in self.mdb["website_file_blobs"].find({}):
            pid = b.get("project_id")
            rel = b.get("rel_path")
            raw_b64 = b.get("content_b64")
            if not pid or not rel or raw_b64 is None:
                continue
            proj = self._db_ref.fetch_one("SELECT project_dir FROM projects WHERE id = ?", (pid,))
            pdir = Path(proj["project_dir"]) if proj else (settings.projects_dir / pid)
            try:
                target = safe_join(pdir, rel)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(base64.b64decode(raw_b64))
                    blob_count += 1
            except Exception:
                pass
        stats["website_file_blobs"] = blob_count

        # 3. Restore preserved_db backups onto disk
        pres_count = 0
        for pd in self.mdb["preserved_db"].find({}):
            uid = pd.get("user_id")
            sname = pd.get("safe_name")
            if not uid or not sname:
                continue
            dest = settings.data_dir / "preserved_db" / uid / sname
            for fitem in pd.get("files", []):
                try:
                    target = safe_join(dest / "files", fitem["rel_path"])
                    if not target.exists():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(base64.b64decode(fitem["content_b64"]))
                        pres_count += 1
                except Exception:
                    pass
            if pd.get("env_vars_json") and not (dest / "env_vars.json").exists():
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "env_vars.json").write_text(pd["env_vars_json"], encoding="utf-8")
        stats["preserved_db"] = pres_count
        return stats

    def backfill_all_to_mongo(self) -> None:
        """Ensure any local SQLite rows & project files already on disk are synced into MongoDB."""
        if not self.enabled or self._db_ref is None:
            return
        for tbl in _SYNC_TABLES:
            self._sync_table_now(tbl)
        for proj in self._db_ref.fetch_all("SELECT id, project_dir FROM projects"):
            self.sync_project_files_now(proj["id"], Path(proj["project_dir"]))

    def notify_sql(self, sql: str) -> None:
        if not self.enabled or self._hydrating:
            return
        tbl = _extract_table_from_sql(sql)
        if tbl:
            with self._lock:
                self._pending_tables.add(tbl)
            self._wake.set()

    def enqueue_project_files(self, project_id: str) -> None:
        if not self.enabled:
            return
        with self._lock:
            self._pending_files.add(project_id)
        self._wake.set()

    def delete_project_blobs(self, project_id: str) -> None:
        if not self.enabled or self.mdb is None:
            return
        try:
            self.mdb["website_file_blobs"].delete_many({"project_id": project_id})
        except Exception:
            pass

    def sync_preserved_db(self, user_id: str, safe_name: str, preserved_dir: Path) -> None:
        if not self.enabled or self.mdb is None:
            return
        doc_id = f"{user_id}:{safe_name}"
        if not preserved_dir.is_dir():
            try:
                self.mdb["preserved_db"].delete_one({"_id": doc_id})
            except Exception:
                pass
            return
        files_payload = []
        files_root = preserved_dir / "files"
        if files_root.is_dir():
            for root, _, fnames in os.walk(files_root):
                for fn in fnames:
                    fp = Path(root) / fn
                    try:
                        if fp.stat().st_size <= _MAX_BLOB_BYTES:
                            files_payload.append({
                                "rel_path": str(fp.relative_to(files_root)),
                                "content_b64": base64.b64encode(fp.read_bytes()).decode("ascii"),
                            })
                    except OSError:
                        pass
        env_json = ""
        ef = preserved_dir / "env_vars.json"
        if ef.is_file():
            env_json = ef.read_text(encoding="utf-8", errors="ignore")
        try:
            self.mdb["preserved_db"].replace_one(
                {"_id": doc_id},
                {
                    "_id": doc_id,
                    "user_id": user_id,
                    "safe_name": safe_name,
                    "files": files_payload,
                    "env_vars_json": env_json,
                },
                upsert=True,
            )
        except Exception:
            pass

    def sync_project_files_now(self, project_id: str, project_dir: Path) -> None:
        if not self.enabled or self.mdb is None:
            return
        if not project_dir.is_dir():
            self.delete_project_blobs(project_id)
            return
        import pymongo  # type: ignore
        col = self.mdb["website_file_blobs"]
        ops = []
        active_ids: List[str] = []
        for root, dirs, fnames in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
            for fn in fnames:
                fp = Path(root) / fn
                rel = str(fp.relative_to(project_dir))
                doc_id = f"{project_id}:{rel}"
                active_ids.append(doc_id)
                try:
                    raw = fp.read_bytes()
                    if len(raw) > _MAX_BLOB_BYTES:
                        continue
                    sha = hashlib.sha256(raw).hexdigest()
                    ops.append(
                        pymongo.ReplaceOne(
                            {"_id": doc_id},
                            {
                                "_id": doc_id,
                                "project_id": project_id,
                                "rel_path": rel,
                                "sha256": sha,
                                "size_bytes": len(raw),
                                "content_b64": base64.b64encode(raw).decode("ascii"),
                            },
                            upsert=True,
                        )
                    )
                except OSError:
                    pass
        try:
            if ops:
                col.bulk_write(ops, ordered=False)
            col.delete_many({"project_id": project_id, "_id": {"$nin": active_ids}})
        except Exception:
            pass

    def _sync_table_now(self, table: str) -> None:
        if not self.enabled or self.mdb is None or self._db_ref is None:
            return
        import pymongo  # type: ignore
        col = self.mdb[table]
        try:
            if table == "log_entries":
                rows = self._db_ref.fetch_all(
                    "SELECT * FROM log_entries WHERE id > ? ORDER BY id ASC LIMIT 1000",
                    (self._last_log_id,),
                )
                if rows:
                    ops = [pymongo.ReplaceOne({"_id": r["id"]}, {"_id": r["id"], **r}, upsert=True) for r in rows]
                    col.bulk_write(ops, ordered=False)
                    self._last_log_id = max(int(r["id"]) for r in rows)
                return

            rows = self._db_ref.fetch_all(f"SELECT * FROM {table}")
            active_ids = [r["id"] for r in rows]
            if rows:
                ops = [pymongo.ReplaceOne({"_id": r["id"]}, {"_id": r["id"], **r}, upsert=True) for r in rows]
                col.bulk_write(ops, ordered=False)
            if table in _PRUNABLE_TABLES:
                col.delete_many({"_id": {"$nin": active_ids}})
        except Exception:
            pass

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(timeout=1.5)
            self._wake.clear()
            self.flush_once()

    def flush_once(self) -> None:
        if not self.enabled:
            return
        with self._lock:
            tables = list(self._pending_tables)
            self._pending_tables.clear()
            pids = list(self._pending_files)
            self._pending_files.clear()
        for tbl in tables:
            self._sync_table_now(tbl)
        for pid in pids:
            if self._db_ref is not None:
                proj = self._db_ref.fetch_one("SELECT project_dir FROM projects WHERE id = ?", (pid,))
                if proj:
                    self.sync_project_files_now(pid, Path(proj["project_dir"]))
                else:
                    self.delete_project_blobs(pid)

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._worker and self._worker.is_alive():
            self._worker.join(timeout=3)
        self.flush_once()
        if self.client is not None:
            try:
                self.client.close()
            except Exception:
                pass


mongo_store = MongoStore()
