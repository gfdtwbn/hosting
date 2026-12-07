"""Framework-agnostic API router shared by FastAPI and Standalone ASGI/HTTP server."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .auth import AuthError, get_user_by_token, login_user, logout_token, register_user, require_project_access
from .config import settings
from .db import db, utc_now
from .env_manager import delete_env_var, list_env_vars, upsert_env_var
from .executor import (
    _sync_file_metadata,
    _use_docker,
    analyze_and_configure_project,
    deploy_project,
    refresh_project_metrics,
    rollback_deployment,
    start_or_restart_project,
    stop_project,
)
from .file_manager import (
    build_file_tree,
    build_project_zip_bytes,
    create_project_folder,
    delete_project_path,
    read_project_file,
    rename_project_path,
    search_project_files,
    write_project_file,
)
from .installer import get_project_venv_dir
from .logs import log_hub
from .mongo_sync import mongo_store
from .recovery import recovery_manager
from .scanner import _which_available
from .security import SecurityError, hash_password, rate_limiter, safe_extract_archive, safe_join

_SUPPORTED_SINGLE_EXTS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".html", ".htm", ".css", ".php", ".go", ".java", ".rb", ".sh", ".json", ".txt", ".md", ".yml", ".yaml", ".toml", ".env",
}
_ARCHIVE_EXTS = (".zip", ".tar", ".tar.gz", ".tgz")
_DB_FILE_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm")
_PRESERVED_RUNTIME_NAMES = {"audio_cache.json", "users.json", "state.json", "data.json"}


def _preserved_db_dir(user_id: str, project_name: str) -> Path:
    safe_name = re.sub(r"[^a-z0-9_-]+", "_", project_name.strip().lower()).strip("_") or "default"
    return settings.data_dir / "preserved_db" / user_id / safe_name


def _backup_project_db_state(pid: str, user_id: str, project_name: str, pdir: Path) -> int:
    """Save runtime DB/state files & encrypted env vars so re-uploading same project name keeps DB."""
    dest = _preserved_db_dir(user_id, project_name)
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    files_root = dest / "files"
    saved = 0

    if pdir.is_dir():
        for root, dirs, fnames in os.walk(pdir):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__", ".venv", "venv")]
            for fn in fnames:
                low = fn.lower()
                fp = Path(root) / fn
                if low.endswith(_DB_FILE_SUFFIXES) or low in _PRESERVED_RUNTIME_NAMES:
                    rel = fp.relative_to(pdir)
                    target = files_root / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(fp, target)
                    saved += 1

    env_rows = db.fetch_all(
        "SELECT key, encrypted_value, is_secret, required FROM env_vars WHERE project_id = ?",
        (pid,),
    )
    if env_rows:
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "env_vars.json").write_text(json.dumps(env_rows), encoding="utf-8")
        saved += len(env_rows)

    if saved == 0 and dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    safe_name = re.sub(r"[^a-z0-9_-]+", "_", project_name.strip().lower()).strip("_") or "default"
    mongo_store.sync_preserved_db(user_id, safe_name, dest)
    return saved


def _restore_project_db_state(pid: str, user_id: str, project_name: str, pdir: Path) -> int:
    """Restore previously preserved DB/state files & env vars if matching project name is re-uploaded."""
    src = _preserved_db_dir(user_id, project_name)
    if not src.is_dir():
        return 0
    restored = 0
    files_root = src / "files"
    if files_root.is_dir():
        for root, _, fnames in os.walk(files_root):
            for fn in fnames:
                fp = Path(root) / fn
                rel = str(fp.relative_to(files_root))
                target = safe_join(pdir, rel)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(fp, target)
                    restored += 1
    env_file = src / "env_vars.json"
    if env_file.is_file():
        try:
            env_rows = json.loads(env_file.read_text(encoding="utf-8"))
            now = utc_now()
            for r in env_rows:
                existing = db.fetch_one("SELECT id FROM env_vars WHERE project_id = ? AND key = ?", (pid, r["key"]))
                if not existing:
                    db.execute(
                        "INSERT INTO env_vars (id, project_id, key, encrypted_value, is_secret, required, created_at, updated_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        ("env_" + uuid.uuid4().hex[:12], pid, r["key"], r["encrypted_value"], bool(r["is_secret"]), bool(r["required"]), now, now),
                    )
                    restored += 1
        except Exception:
            pass
    return restored


@dataclass
class APIResponse:
    status: int = 200
    body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)
    raw_bytes: Optional[bytes] = None


_RESERVED_SLUGS = {"www", "api", "admin", "preview", "site", "ws", "static", "assets", "autohost", "localhost"}


def _parse_domain_input(raw_name: str) -> Tuple[str, str]:
    """Return (normalized_slug, custom_domain) from user input like 'hosting' or 'hosting.myurl'."""
    s = raw_name.strip().lower()
    s = re.sub(r"^https?://", "", s).split("/", 1)[0].split(":", 1)[0].strip()
    if "." in s:
        first_label = re.sub(r"[^a-z0-9-]+", "-", s.split(".", 1)[0]).strip("-")
        clean_domain = re.sub(r"[^a-z0-9.-]+", "", s).strip(".")
        return first_label, clean_domain
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", s).strip("-")
    return clean_slug, ""


def check_domain_availability(raw_name: str, exclude_project_id: str = "") -> Dict[str, Any]:
    slug, custom_domain = _parse_domain_input(raw_name)
    if not slug or len(slug) < 2:
        return {
            "available": False,
            "normalized_slug": slug,
            "custom_domain": custom_domain,
            "reason": "Site/domain name must be at least 2 alphanumeric characters.",
            "suggestions": [],
        }
    if slug in _RESERVED_SLUGS:
        return {
            "available": False,
            "normalized_slug": slug,
            "custom_domain": custom_domain,
            "reason": f"'{slug}' is a reserved platform name.",
            "suggestions": [f"{slug}-app", f"{slug}-site", f"my-{slug}"],
        }

    if custom_domain:
        existing = db.fetch_one(
            "SELECT id, name, slug, custom_domain FROM projects "
            "WHERE id != ? AND (LOWER(slug) = ? OR (custom_domain != '' AND LOWER(custom_domain) = ?))",
            (exclude_project_id, slug, custom_domain),
        )
    else:
        existing = db.fetch_one(
            "SELECT id, name, slug, custom_domain FROM projects WHERE id != ? AND LOWER(slug) = ?",
            (exclude_project_id, slug),
        )

    if existing:
        suggestions = []
        for suf in ("2", "web", "app", "live"):
            cand = f"{slug[:24]}-{suf}"
            if not db.fetch_one("SELECT id FROM projects WHERE LOWER(slug) = ?", (cand,)):
                suggestions.append(f"{cand}.{custom_domain.split('.', 1)[1]}" if "." in custom_domain else cand)
        return {
            "available": False,
            "normalized_slug": slug,
            "custom_domain": custom_domain,
            "reason": f"Name '{custom_domain or slug}' already exists (used by project '{existing['name']}').",
            "suggestions": suggestions[:3],
        }

    return {
        "available": True,
        "normalized_slug": slug,
        "custom_domain": custom_domain or f"{slug}.{settings.domain}",
        "reason": "Available",
        "suggestions": [],
    }


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-") or "project"
    return f"{base[:28]}-{uuid.uuid4().hex[:6]}"


def _serialize_project(proj: Dict[str, Any], include_metrics: bool = False) -> Dict[str, Any]:
    out = dict(proj)
    try:
        out["analysis"] = json.loads(out.pop("analysis_json", "{}") or "{}")
    except Exception:
        out["analysis"] = {}
    out["auto_restart"] = bool(out.get("auto_restart", True))
    out["manually_stopped"] = bool(out.get("manually_stopped", False))
    out["site_url"] = f"/site/{out['slug']}/" if out.get("slug") else ""
    if include_metrics and out.get("status") == "running":
        m = refresh_project_metrics(proj)
        out["cpu_percent"] = m.get("cpu_percent", out.get("cpu_percent", 0.0))
        out["memory_mb"] = m.get("memory_mb", out.get("memory_mb", 0.0))
    return out


def _get_host_health() -> Dict[str, Any]:
    disk = shutil.disk_usage(settings.data_dir)
    load1 = 0.0
    try:
        load1 = round(os.getloadavg()[0], 2)
    except Exception:
        pass
    mem_total_mb = 0.0
    mem_used_mb = 0.0
    try:
        import psutil  # type: ignore
        vm = psutil.virtual_memory()
        mem_total_mb = round(vm.total / (1024 * 1024), 1)
        mem_used_mb = round(vm.used / (1024 * 1024), 1)
    except Exception:
        pass
    return {
        "load_1m": load1,
        "cpu_count": os.cpu_count() or 1,
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "disk_used_gb": round(disk.used / (1024 ** 3), 2),
        "disk_free_gb": round(disk.free / (1024 ** 3), 2),
        "mem_total_mb": mem_total_mb,
        "mem_used_mb": mem_used_mb,
    }


def _require_auth(headers: Dict[str, str], query: Dict[str, str]) -> Dict[str, Any]:
    tok = headers.get("authorization") or headers.get("x-autohost-token") or query.get("token") or ""
    if not tok and "cookie" in headers:
        for part in headers["cookie"].split(";"):
            k, _, v = part.strip().partition("=")
            if k == "autohost_token":
                tok = v
                break
    user = get_user_by_token(tok)
    if not user:
        raise AuthError("Authentication required", 401)
    return user


def _audit(user_id: Optional[str], action: str, target_type: str = "", target_id: str = "", details: str = "", ip: str = "") -> None:
    db.execute(
        "INSERT INTO audit_logs (id, user_id, action, target_type, target_id, details, ip_address, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("aud_" + uuid.uuid4().hex[:12], user_id, action, target_type, target_id, details, ip, utc_now()),
    )


def dispatch_api(
    method: str,
    path: str,
    query: Dict[str, str],
    headers: Dict[str, str],
    json_body: Optional[Dict[str, Any]] = None,
    uploaded_files: Optional[List[Dict[str, Any]]] = None,
    form_fields: Optional[Dict[str, str]] = None,
    client_ip: str = "127.0.0.1",
) -> APIResponse:
    """Central API dispatcher used by both FastAPI and Standalone HTTP Server."""
    norm_headers = {k.lower(): v for k, v in headers.items()}
    if not rate_limiter.allow(client_ip):
        return APIResponse(429, {"error": "Rate limit exceeded. Please slow down."})

    body = json_body or {}
    fields = form_fields or {}
    files = uploaded_files or []

    try:
        # --- Public Health & Auth ---
        if method == "GET" and path == "/api/health":
            avail = {k: bool(v) for k, v in _which_available().items()}
            return APIResponse(200, {
                "status": "ok",
                "version": "1.0.0",
                "database": f"mongodb ({settings.mongo_db_name}) + sqlite" if mongo_store.enabled else ("postgresql" if db.is_postgres else "sqlite"),
                "mongodb": "connected" if mongo_store.enabled else "disabled",
                "runtime_engine": "docker" if _use_docker() else "sandbox",
                "recovery": recovery_manager.status_summary,
                "available_runtimes": avail,
            })

        if method == "POST" and path == "/api/auth/register":
            return APIResponse(403, {"error": "Public registration is disabled. Please ask an admin to create your ID and password."})

        if method == "POST" and path == "/api/auth/login":
            sess = login_user(
                body.get("email", ""),
                body.get("password", ""),
                client_ip,
                norm_headers.get("user-agent", ""),
            )
            _audit(sess["user"]["id"], "login", "user", sess["user"]["id"], ip=client_ip)
            return APIResponse(200, sess)

        if method == "POST" and path == "/api/auth/logout":
            tok = norm_headers.get("authorization") or ""
            logout_token(tok)
            return APIResponse(200, {"ok": True})

        # --- Authenticated Routes ---
        user = _require_auth(norm_headers, query)

        if method == "GET" and path == "/api/auth/me":
            return APIResponse(200, {"user": user})

        if method == "GET" and path == "/api/domains/check":
            res = check_domain_availability(query.get("name", ""), query.get("exclude_project_id", ""))
            return APIResponse(200, res)

        # --- Dashboard Overview & Analytics ---
        if method == "GET" and path == "/api/dashboard/overview":
            uid = user["id"]
            projs = db.fetch_all("SELECT * FROM projects WHERE user_id = ? ORDER BY updated_at DESC", (uid,))
            running = sum(1 for p in projs if p["status"] == "running")
            stopped = sum(1 for p in projs if p["status"] in ("stopped", "ready", "created"))
            failed_p = sum(1 for p in projs if p["status"] in ("failed", "crashed"))
            total_storage = sum(int(p.get("storage_bytes") or 0) for p in projs)
            failed_deps = db.fetch_one("SELECT COUNT(*) AS c FROM deployments WHERE user_id = ? AND status = 'failed'", (uid,))
            total_deps = db.fetch_one("SELECT COUNT(*) AS c FROM deployments WHERE user_id = ?", (uid,))
            recent_deps = db.fetch_all(
                "SELECT d.*, p.name AS project_name, p.slug AS project_slug "
                "FROM deployments d JOIN projects p ON d.project_id = p.id "
                "WHERE d.user_id = ? ORDER BY d.created_at DESC LIMIT 10",
                (uid,),
            )
            return APIResponse(200, {
                "stats": {
                    "total_projects": len(projs),
                    "running_projects": running,
                    "stopped_projects": stopped,
                    "failed_projects": failed_p,
                    "failed_deployments": int(failed_deps["c"]) if failed_deps else 0,
                    "total_deployments": int(total_deps["c"]) if total_deps else 0,
                    "total_storage_bytes": total_storage,
                },
                "recent_deployments": recent_deps,
                "projects": [_serialize_project(p, include_metrics=True) for p in projs[:6]],
                "recovery": recovery_manager.status_summary,
                "runtime_engine": "docker" if _use_docker() else "sandbox",
            })

        if method == "GET" and path == "/api/analytics":
            uid = user["id"]
            projs = db.fetch_all("SELECT id, name, runtime, framework, status, cpu_percent, memory_mb, storage_bytes, restart_count FROM projects WHERE user_id = ?", (uid,))
            deps = db.fetch_all("SELECT id, status, trigger_type, duration_ms, created_at FROM deployments WHERE user_id = ? ORDER BY created_at DESC LIMIT 50", (uid,))
            runtime_counts: Dict[str, int] = {}
            for p in projs:
                rt = p.get("runtime") or "unknown"
                runtime_counts[rt] = runtime_counts.get(rt, 0) + 1
            return APIResponse(200, {
                "projects": projs,
                "deployments": deps,
                "runtime_breakdown": runtime_counts,
            })

        # --- Upload History ---
        if method == "GET" and path == "/api/uploads/history":
            rows = db.fetch_all(
                "SELECT * FROM upload_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 50",
                (user["id"],),
            )
            return APIResponse(200, {"uploads": rows})

        up_del = re.match(r"^/api/uploads/history/([^/]+)$", path)
        if method == "DELETE" and up_del:
            cnt = db.execute("DELETE FROM upload_history WHERE id = ? AND user_id = ?", (up_del.group(1), user["id"]))
            return APIResponse(200, {"ok": cnt > 0})

        # --- Project Upload & Creation ---
        if method == "POST" and path == "/api/projects/upload":
            return _handle_project_upload(user, files, fields, client_ip)

        if method == "GET" and path == "/api/projects":
            rows = db.fetch_all("SELECT * FROM projects WHERE user_id = ? ORDER BY updated_at DESC", (user["id"],))
            return APIResponse(200, {"projects": [_serialize_project(r, include_metrics=True) for r in rows]})

        if method == "POST" and path == "/api/projects":
            name = (body.get("name") or "untitled-project").strip()
            pid = "prj_" + uuid.uuid4().hex[:12]
            slug = _slugify(name)
            pdir = settings.projects_dir / pid
            pdir.mkdir(parents=True, exist_ok=True)
            now = utc_now()
            db.execute(
                "INSERT INTO projects (id, user_id, name, slug, project_dir, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (pid, user["id"], name, slug, str(pdir), now, now),
            )
            _audit(user["id"], "create_project", "project", pid, name, client_ip)
            proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
            return APIResponse(201, {"project": _serialize_project(proj)})

        # --- Global Deployments & Recovery & Logs ---
        if method == "GET" and path == "/api/deployments":
            rows = db.fetch_all(
                "SELECT d.*, p.name AS project_name, p.slug AS project_slug "
                "FROM deployments d JOIN projects p ON d.project_id = p.id "
                "WHERE d.user_id = ? ORDER BY d.created_at DESC LIMIT 100",
                (user["id"],),
            )
            return APIResponse(200, {"deployments": rows})

        if method == "POST" and path == "/api/recovery/start-all":
            return APIResponse(200, recovery_manager.start_all(user["id"]))

        if method == "POST" and path == "/api/recovery/stop-all":
            return APIResponse(200, recovery_manager.stop_all(user["id"]))

        if method == "POST" and path == "/api/recovery/restart-all":
            return APIResponse(200, recovery_manager.restart_all(user["id"]))

        if method == "GET" and path == "/api/recovery/events":
            if user.get("role") == "admin":
                rows = db.fetch_all("SELECT * FROM recovery_events ORDER BY created_at DESC LIMIT 100")
            else:
                rows = db.fetch_all(
                    "SELECT r.* FROM recovery_events r JOIN projects p ON r.project_id = p.id "
                    "WHERE p.user_id = ? ORDER BY r.created_at DESC LIMIT 100",
                    (user["id"],),
                )
            return APIResponse(200, {"events": rows, "status": recovery_manager.status_summary})

        if method == "GET" and path == "/api/logs":
            pid = query.get("project_id")
            if pid:
                require_project_access(pid, user, allow_admin=True)
                entries = log_hub.query(
                    project_id=pid,
                    deployment_id=query.get("deployment_id") or None,
                    level=query.get("level"),
                    source=query.get("source"),
                    search=query.get("search"),
                    limit=int(query.get("limit", "300")),
                    after_id=int(query.get("after_id", "0")),
                )
            else:
                # Filter to user's projects
                user_pids = {r["id"] for r in db.fetch_all("SELECT id FROM projects WHERE user_id = ?", (user["id"],))}
                raw_entries = log_hub.query(
                    level=query.get("level"),
                    source=query.get("source"),
                    search=query.get("search"),
                    limit=500,
                    after_id=int(query.get("after_id", "0")),
                )
                entries = [e for e in raw_entries if e["project_id"] in user_pids or user.get("role") == "admin"]
            return APIResponse(200, {"logs": entries})

        # --- Admin Endpoints ---
        if path.startswith("/api/admin/"):
            if user.get("role") != "admin":
                raise AuthError("Administrator privileges required", 403)
            return _handle_admin(method, path, body, user, client_ip)

        # --- Project-Scoped Endpoints ---
        m = re.match(r"^/api/projects/([^/]+)(/.*)?$", path)
        if m:
            project_id = m.group(1)
            sub = m.group(2) or ""
            proj = require_project_access(project_id, user, allow_admin=True)
            return _handle_project_route(method, sub, proj, query, body, files, user, client_ip)

        return APIResponse(404, {"error": f"Endpoint not found: {method} {path}"})

    except AuthError as ae:
        return APIResponse(ae.status_code, {"error": str(ae)})
    except SecurityError as se:
        return APIResponse(400, {"error": str(se)})
    except FileNotFoundError as fnf:
        return APIResponse(404, {"error": str(fnf)})
    except ValueError as ve:
        return APIResponse(400, {"error": str(ve)})
    except Exception as exc:
        return APIResponse(500, {"error": f"Internal server error: {exc}"})


def _handle_project_upload(
    user: Dict[str, Any],
    files: List[Dict[str, Any]],
    fields: Dict[str, str],
    client_ip: str,
) -> APIResponse:
    if not files:
        return APIResponse(400, {"error": "No files were uploaded"})

    total_upload_size = sum(len(f["content"]) for f in files)
    if total_upload_size > settings.max_upload_bytes:
        return APIResponse(413, {"error": f"Upload size ({total_upload_size} bytes) exceeds limit ({settings.max_upload_bytes} bytes)"})

    raw_domain_name = (fields.get("domain_name") or fields.get("slug") or "").strip()
    project_name = (fields.get("name") or "").strip()
    if not project_name and raw_domain_name:
        parsed_slug, parsed_dom = _parse_domain_input(raw_domain_name)
        project_name = parsed_dom or parsed_slug
    if not project_name:
        first_name = Path(files[0]["filename"]).name
        for ext in _ARCHIVE_EXTS:
            if first_name.lower().endswith(ext):
                first_name = first_name[: -len(ext)]
                break
        project_name = Path(first_name).stem or "autohost-app"

    target_project_id = (fields.get("target_project_id") or "").strip()
    update_existing = fields.get("update_existing", "true").lower() in ("1", "true", "yes")
    existing_proj = None
    if target_project_id:
        existing_proj = require_project_access(target_project_id, user, allow_admin=True)
    elif update_existing:
        if raw_domain_name:
            d_slug, d_dom = _parse_domain_input(raw_domain_name)
            existing_proj = db.fetch_one(
                "SELECT * FROM projects WHERE user_id = ? AND (LOWER(slug) = LOWER(?) OR (custom_domain != '' AND LOWER(custom_domain) = LOWER(?))) ORDER BY updated_at DESC LIMIT 1",
                (user["id"], d_slug, d_dom or raw_domain_name),
            )
        else:
            existing_proj = db.fetch_one(
                "SELECT * FROM projects WHERE user_id = ? AND LOWER(name) = LOWER(?) ORDER BY updated_at DESC LIMIT 1",
                (user["id"], project_name),
            )

    is_update = existing_proj is not None
    pid = existing_proj["id"] if existing_proj else ("prj_" + uuid.uuid4().hex[:12])

    # Optional explicit domain/subdomain name (e.g. "hosting" or "hosting.myurl")
    custom_domain = existing_proj.get("custom_domain", "") if existing_proj else ""
    if raw_domain_name:
        chk = check_domain_availability(raw_domain_name, exclude_project_id=pid if is_update else "")
        if not chk["available"]:
            return APIResponse(409, {"error": chk["reason"], "suggestions": chk["suggestions"]})
        slug = chk["normalized_slug"]
        custom_domain = chk["custom_domain"]
    else:
        slug = existing_proj["slug"] if existing_proj else _slugify(project_name)
        if not custom_domain:
            custom_domain = f"{slug}.{settings.domain}"

    pdir = Path(existing_proj["project_dir"]) if existing_proj else (settings.projects_dir / pid)
    pdir.mkdir(parents=True, exist_ok=True)
    up_id = "upl_" + uuid.uuid4().hex[:12]
    now = utc_now()

    if is_update:
        if existing_proj.get("status") == "running":
            stop_project(pid, manual=False)
        # Reset auto-detected runtime fields so new uploaded files are cleanly re-detected
        db.execute(
            "UPDATE projects SET entry_point = '', install_command = '', build_command = '', start_command = '', updated_at = ? WHERE id = ?",
            (now, pid),
        )

    try:
        # Single archive upload
        if len(files) == 1 and files[0]["filename"].lower().endswith(_ARCHIVE_EXTS):
            fname = Path(files[0]["filename"]).name
            arc_path = settings.uploads_dir / f"{up_id}_{fname}"
            arc_path.write_bytes(files[0]["content"])
            try:
                extract_info = safe_extract_archive(arc_path, pdir)
            finally:
                if arc_path.exists():
                    arc_path.unlink()
            db.execute(
                "INSERT INTO upload_history (id, user_id, project_id, filename, size_bytes, status, created_at) VALUES (?, ?, ?, ?, ?, 'completed', ?)",
                (up_id, user["id"], pid if is_update else None, fname, total_upload_size, now),
            )
        else:
            # Individual files or folder upload (preserving relative paths)
            saved_names = []
            for idx, f in enumerate(files):
                rel = f.get("rel_path") or f["filename"]
                target = safe_join(pdir, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f["content"])
                saved_names.append(rel)
            extract_info = {"files_extracted": len(files), "total_bytes": total_upload_size}
            db.execute(
                "INSERT INTO upload_history (id, user_id, project_id, filename, size_bytes, status, created_at) VALUES (?, ?, ?, ?, ?, 'completed', ?)",
                (up_id, user["id"], pid if is_update else None, ", ".join(saved_names[:3]), total_upload_size, now),
            )
    except SecurityError as se:
        if not is_update:
            shutil.rmtree(pdir, ignore_errors=True)
        db.execute(
            "INSERT INTO upload_history (id, user_id, project_id, filename, size_bytes, status, error_message, created_at) VALUES (?, ?, NULL, ?, ?, 'blocked', ?, ?)",
            (up_id, user["id"], files[0]["filename"], total_upload_size, str(se), now),
        )
        return APIResponse(400, {"error": str(se)})

    if not is_update:
        db.execute(
            "INSERT INTO projects (id, user_id, name, slug, custom_domain, project_dir, storage_bytes, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (pid, user["id"], project_name, slug, custom_domain, str(pdir), extract_info["total_bytes"], now, now),
        )
        db.execute("UPDATE upload_history SET project_id = ? WHERE id = ?", (pid, up_id))
        restored_cnt = _restore_project_db_state(pid, user["id"], project_name, pdir)
        if restored_cnt:
            log_hub.emit(pid, f"Restored {restored_cnt} preserved database/env items for '{project_name}'.", level="INFO", source="system")
    else:
        if raw_domain_name:
            db.execute("UPDATE projects SET slug = ?, custom_domain = ? WHERE id = ?", (slug, custom_domain, pid))
        log_hub.emit(pid, f"Updated existing project '{existing_proj['name']}' with {len(files)} uploaded file(s) (same DB & env preserved).", level="INFO", source="system")

    analysis = analyze_and_configure_project(pid)
    auto_deploy = fields.get("auto_deploy", "false").lower() in ("1", "true", "yes")
    async_deploy = fields.get("async_deploy", "false").lower() in ("1", "true", "yes")
    deploy_result = None
    deployment_queued = False
    if auto_deploy and not (analysis.get("security_scan") or {}).get("blocked"):
        if async_deploy:
            deployment_queued = True
            db.execute("UPDATE projects SET status = 'installing', updated_at = ? WHERE id = ?", (utc_now(), pid))
            threading.Thread(target=deploy_project, args=(pid, "upload"), daemon=True, name=f"deploy-{pid}").start()
        else:
            deploy_result = deploy_project(pid, trigger_type="upload")

    _audit(user["id"], "upload_project", "project", pid, project_name, client_ip)
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
    return APIResponse(202 if deployment_queued else (200 if is_update else 201), {
        "project": _serialize_project(proj, include_metrics=True),
        "analysis": analysis,
        "deployment": deploy_result,
        "deployment_queued": deployment_queued,
        "upload_id": up_id,
        "updated_existing": is_update,
    })


def _handle_project_route(
    method: str,
    sub: str,
    proj: Dict[str, Any],
    query: Dict[str, str],
    body: Dict[str, Any],
    files: List[Dict[str, Any]],
    user: Dict[str, Any],
    client_ip: str,
) -> APIResponse:
    pid = proj["id"]
    pdir = Path(proj["project_dir"])

    if method == "GET" and sub == "":
        deps = db.fetch_all("SELECT * FROM deployments WHERE project_id = ? ORDER BY version DESC", (pid,))
        for d in deps:
            try:
                d["diagnostics"] = json.loads(d.pop("diagnostics_json", "{}") or "{}")
            except Exception:
                d["diagnostics"] = {}
        envs = list_env_vars(pid)
        return APIResponse(200, {
            "project": _serialize_project(proj, include_metrics=True),
            "deployments": deps,
            "env_vars": envs,
        })

    if method == "PATCH" and sub == "":
        allowed = (
            "name", "description", "entry_point", "working_subdir", "install_command",
            "build_command", "start_command", "port", "custom_domain", "slug", "restart_policy", "auto_restart",
        )
        if "slug" in body or "custom_domain" in body:
            raw_d = str(body.get("custom_domain") or body.get("slug") or "").strip()
            if raw_d:
                chk = check_domain_availability(raw_d, exclude_project_id=pid)
                if not chk["available"]:
                    return APIResponse(409, {"error": chk["reason"], "suggestions": chk["suggestions"]})
                if "slug" in body:
                    body["slug"] = chk["normalized_slug"]
                if "custom_domain" in body:
                    body["custom_domain"] = chk["custom_domain"]
        updates = []
        vals: List[Any] = []
        for k in allowed:
            if k in body:
                if k == "restart_policy" and body[k] not in ("always", "on-failure", "unless-stopped", "never"):
                    raise ValueError("Invalid restart policy")
                updates.append(f"{k} = ?")
                vals.append(body[k])
        if updates:
            updates.append("updated_at = ?")
            vals.append(utc_now())
            vals.append(pid)
            db.execute(f"UPDATE projects SET {', '.join(updates)} WHERE id = ?", tuple(vals))
            _audit(user["id"], "update_project", "project", pid, str(list(body.keys())), client_ip)
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200, {"project": _serialize_project(updated, include_metrics=True)})

    if method == "DELETE" and sub == "":
        stop_project(pid, manual=True)
        purge = query.get("purge", "false").lower() in ("1", "true", "yes")
        preserved = 0
        if purge:
            p_dir = _preserved_db_dir(proj["user_id"], proj["name"])
            shutil.rmtree(p_dir, ignore_errors=True)
            safe_name = re.sub(r"[^a-z0-9_-]+", "_", proj["name"].strip().lower()).strip("_") or "default"
            mongo_store.sync_preserved_db(proj["user_id"], safe_name, p_dir)
        else:
            preserved = _backup_project_db_state(pid, proj["user_id"], proj["name"], pdir)
        mongo_store.delete_project_blobs(pid)
        shutil.rmtree(pdir, ignore_errors=True)
        shutil.rmtree(get_project_venv_dir(pid), ignore_errors=True)
        shutil.rmtree(settings.snapshots_dir / pid, ignore_errors=True)
        db.execute("DELETE FROM projects WHERE id = ?", (pid,))
        _audit(user["id"], "delete_project", "project", pid, proj["name"], client_ip)
        return APIResponse(200, {"ok": True, "preserved_db_items": preserved})

    if method == "POST" and sub == "/scan":
        analysis = analyze_and_configure_project(pid)
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200, {"analysis": analysis, "project": _serialize_project(updated)})

    if method == "POST" and sub == "/deploy":
        force = bool(body.get("force_install", False))
        res = deploy_project(pid, trigger_type="manual", force_install=force)
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200 if res.get("ok") else 422, {"result": res, "project": _serialize_project(updated, include_metrics=True)})

    if method == "POST" and sub == "/rebuild":
        stop_project(pid, manual=False)
        res = deploy_project(pid, trigger_type="rebuild", force_install=True)
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200 if res.get("ok") else 422, {"result": res, "project": _serialize_project(updated, include_metrics=True)})

    if method == "POST" and sub == "/start":
        res = start_or_restart_project(pid, trigger_type="manual")
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200 if res.get("ok") else 422, {"result": res, "project": _serialize_project(updated, include_metrics=True)})

    if method == "POST" and sub == "/stop":
        res = stop_project(pid, manual=True)
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200, {"result": res, "project": _serialize_project(updated)})

    if method == "POST" and sub == "/restart":
        res = start_or_restart_project(pid, trigger_type="manual")
        if res.get("ok"):
            now = utc_now()
            db.execute("UPDATE projects SET restart_count = restart_count + 1, last_restart_at = ? WHERE id = ?", (now, pid))
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200 if res.get("ok") else 422, {"result": res, "project": _serialize_project(updated, include_metrics=True)})

    rb_m = re.match(r"^/rollback/([^/]+)$", sub)
    if method == "POST" and rb_m:
        res = rollback_deployment(pid, rb_m.group(1))
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200 if res.get("ok") else 422, {"result": res, "project": _serialize_project(updated, include_metrics=True)})

    if method == "GET" and sub == "/deployments":
        deps = db.fetch_all("SELECT * FROM deployments WHERE project_id = ? ORDER BY version DESC", (pid,))
        return APIResponse(200, {"deployments": deps})

    if method == "GET" and sub == "/download":
        zbytes = build_project_zip_bytes(pdir)
        return APIResponse(200, raw_bytes=zbytes, headers={
            "Content-Type": "application/zip",
            "Content-Disposition": f'attachment; filename="{proj["slug"]}.zip"',
        })

    # --- File Manager ---
    if method == "GET" and sub == "/files":
        return APIResponse(200, {"tree": build_file_tree(pdir)})

    if method == "GET" and sub == "/files/read":
        return APIResponse(200, read_project_file(pdir, query.get("path", "")))

    if method == "POST" and sub == "/files/write":
        res = write_project_file(pdir, body.get("path", ""), body.get("content", ""))
        _sync_file_metadata(pid, pdir)
        return APIResponse(200, res)

    if method == "POST" and sub == "/files/mkdir":
        return APIResponse(200, create_project_folder(pdir, body.get("path", "")))

    if method == "POST" and sub == "/files/rename":
        res = rename_project_path(pdir, body.get("old_path", ""), body.get("new_path", ""))
        _sync_file_metadata(pid, pdir)
        return APIResponse(200, res)

    if method == "DELETE" and sub == "/files":
        del_path = query.get("path", "")
        delete_project_path(pdir, del_path)
        if proj.get("entry_point") and (proj["entry_point"] == del_path or not (pdir / proj["entry_point"]).exists()):
            db.execute(
                "UPDATE projects SET entry_point = '', install_command = '', build_command = '', start_command = '', updated_at = ? WHERE id = ?",
                (utc_now(), pid),
            )
        _sync_file_metadata(pid, pdir)
        return APIResponse(200, {"ok": True})

    if method == "GET" and sub == "/files/search":
        return APIResponse(200, {"matches": search_project_files(pdir, query.get("q", ""))})

    if method == "POST" and sub == "/files/upload":
        for f in files:
            rel = f.get("rel_path") or f["filename"]
            target = safe_join(pdir, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f["content"])
        if proj.get("entry_point") and not (pdir / proj["entry_point"]).exists():
            db.execute(
                "UPDATE projects SET entry_point = '', install_command = '', build_command = '', start_command = '', updated_at = ? WHERE id = ?",
                (utc_now(), pid),
            )
        analysis = analyze_and_configure_project(pid)
        auto_deploy = query.get("auto_deploy", "false").lower() in ("1", "true", "yes")
        deploy_res = None
        if auto_deploy and not (analysis.get("security_scan") or {}).get("blocked"):
            deploy_res = deploy_project(pid, trigger_type="manual")
        updated = db.fetch_one("SELECT * FROM projects WHERE id = ?", (pid,))
        return APIResponse(200, {
            "uploaded": len(files),
            "project": _serialize_project(updated, include_metrics=True),
            "analysis": analysis,
            "deployment": deploy_res,
        })

    # --- Environment Variables ---
    if method == "GET" and sub == "/env":
        return APIResponse(200, {"env_vars": list_env_vars(pid)})

    if method == "POST" and sub == "/env":
        item = upsert_env_var(
            pid,
            body.get("key", ""),
            body.get("value", ""),
            is_secret=bool(body.get("is_secret", True)),
            required=bool(body.get("required", False)),
        )
        log_hub.refresh_secrets(pid)
        return APIResponse(200, {"env_var": item})

    env_del = re.match(r"^/env/([^/]+)$", sub)
    if method == "DELETE" and env_del:
        ok = delete_env_var(pid, env_del.group(1))
        log_hub.refresh_secrets(pid)
        return APIResponse(200, {"ok": ok})

    # --- Project Logs ---
    if method == "DELETE" and sub == "/logs":
        log_hub.clear(pid)
        return APIResponse(200, {"ok": True})

    if method == "GET" and sub == "/logs/download":
        entries = log_hub.query(project_id=pid, limit=2000)
        txt = "\n".join(f"[{e['created_at']}] [{e['level']}] [{e['source']}] {e['message']}" for e in entries)
        return APIResponse(200, raw_bytes=txt.encode("utf-8"), headers={
            "Content-Type": "text/plain; charset=utf-8",
            "Content-Disposition": f'attachment; filename="{proj["slug"]}.log"',
        })

    return APIResponse(404, {"error": f"Unknown project route: {method} {sub}"})


def _handle_admin(
    method: str,
    path: str,
    body: Dict[str, Any],
    user: Dict[str, Any],
    client_ip: str,
) -> APIResponse:
    if method == "GET" and path == "/api/admin/overview":
        users = db.fetch_all("SELECT id, email, username, role, is_active, created_at, last_login_at FROM users ORDER BY created_at DESC")
        projs = db.fetch_all("SELECT * FROM projects ORDER BY updated_at DESC")
        failed_deps = db.fetch_one("SELECT COUNT(*) AS c FROM deployments WHERE status = 'failed'")
        audit = db.fetch_all("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 50")
        rec_events = db.fetch_all("SELECT * FROM recovery_events ORDER BY created_at DESC LIMIT 50")
        return APIResponse(200, {
            "stats": {
                "total_users": len(users),
                "total_projects": len(projs),
                "running_containers": sum(1 for p in projs if p["status"] == "running"),
                "stopped_containers": sum(1 for p in projs if p["status"] != "running"),
                "deployment_failures": int(failed_deps["c"]) if failed_deps else 0,
                "total_storage_bytes": sum(int(p.get("storage_bytes") or 0) for p in projs),
            },
            "server_health": _get_host_health(),
            "recovery": recovery_manager.status_summary,
            "limits": {
                "container_cpu": settings.container_cpu,
                "container_mem_mb": settings.container_mem_mb,
                "container_disk_mb": settings.container_disk_mb,
                "container_pids": settings.container_pids,
                "max_upload_mb": settings.max_upload_bytes // (1024 * 1024),
            },
            "audit_logs": audit,
            "recovery_events": rec_events,
        })

    if method == "GET" and path == "/api/admin/users":
        users = db.fetch_all("SELECT id, email, username, role, is_active, created_at, last_login_at FROM users ORDER BY created_at DESC")
        return APIResponse(200, {"users": users})

    if method == "POST" and path == "/api/admin/users":
        new_user = register_user(
            body.get("email", ""),
            body.get("username", ""),
            body.get("password", ""),
            role=body.get("role", "user"),
        )
        _audit(user["id"], "admin_create_user", "user", new_user["id"], json.dumps({"username": new_user["username"], "email": new_user["email"], "role": new_user["role"]}), client_ip)
        return APIResponse(201, {"user": new_user})

    um = re.match(r"^/api/admin/users/([^/]+)$", path)
    if method == "PATCH" and um:
        target_uid = um.group(1)
        if "role" in body and body["role"] in ("user", "admin"):
            db.execute("UPDATE users SET role = ? WHERE id = ?", (body["role"], target_uid))
        if "is_active" in body:
            db.execute("UPDATE users SET is_active = ? WHERE id = ?", (bool(body["is_active"]), target_uid))
        if "password" in body and str(body["password"]).strip():
            new_pw = str(body["password"])
            if len(new_pw) < 4:
                return APIResponse(400, {"error": "Password must be at least 4 characters"})
            db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pw), target_uid))
        audit_payload = {k: v for k, v in body.items() if k != "password"}
        if "password" in body:
            audit_payload["password_reset"] = True
        _audit(user["id"], "admin_update_user", "user", target_uid, json.dumps(audit_payload), client_ip)
        return APIResponse(200, {"ok": True})

    if method == "DELETE" and um:
        target_uid = um.group(1)
        if target_uid == user["id"]:
            return APIResponse(400, {"error": "You cannot delete your own active admin account"})
        db.execute("DELETE FROM sessions WHERE user_id = ?", (target_uid,))
        db.execute("DELETE FROM users WHERE id = ?", (target_uid,))
        _audit(user["id"], "admin_delete_user", "user", target_uid, "", client_ip)
        return APIResponse(200, {"ok": True})

    if method == "GET" and path == "/api/admin/projects":
        projs = db.fetch_all(
            "SELECT p.*, u.email AS owner_email FROM projects p JOIN users u ON p.user_id = u.id ORDER BY p.updated_at DESC"
        )
        return APIResponse(200, {"projects": [_serialize_project(p, include_metrics=True) for p in projs]})

    if method == "POST" and path == "/api/admin/limits":
        if "container_cpu" in body:
            settings.container_cpu = float(body["container_cpu"])
        if "container_mem_mb" in body:
            settings.container_mem_mb = int(body["container_mem_mb"])
        if "container_pids" in body:
            settings.container_pids = int(body["container_pids"])
        if "max_upload_mb" in body:
            settings.max_upload_bytes = int(body["max_upload_mb"]) * 1024 * 1024
        _audit(user["id"], "admin_update_limits", "system", "limits", json.dumps(body), client_ip)
        return APIResponse(200, {"ok": True})

    if method == "POST" and path == "/api/admin/recovery/trigger":
        summary = recovery_manager.recover_on_startup()
        return APIResponse(200, {"recovery": summary})

    return APIResponse(404, {"error": "Admin route not found"})
