"""Unified deployment and application execution engine."""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .config import settings
from .db import db, utc_now
from .diagnostics import diagnose_failure
from .env_manager import get_decrypted_env_dict, import_dotenv_into_project
from .installer import install_dependencies, run_build_step
from .logs import log_hub
from .mongo_sync import mongo_store
from .runtime_docker import docker_available, docker_runtime
from .runtime_sandbox import allocate_free_port, get_pid_metrics, sandbox_runtime
from .scanner import scan_project
from .security import safe_join


def _use_docker() -> bool:
    if settings.runtime_mode == "docker":
        return True
    if settings.runtime_mode == "sandbox":
        return False
    return docker_available()


_LOG_PORT_RE = re.compile(
    r"(?:https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0):|listening on (?:port )?|port[:=\s]+)(\d{2,5})",
    re.I,
)
_CONTROL_PORTS = {3000, 8000, 8001}


def _is_port_open(port: int) -> bool:
    if port <= 0 or port > 65535:
        return False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        try:
            return s.connect_ex(("127.0.0.1", port)) == 0
        except OSError:
            return False


def _wait_for_port(port: int, timeout_sec: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        if _is_port_open(port):
            return True
        time.sleep(0.25)
    return False


def _detect_bound_port(
    project_id: str,
    pid: Optional[int],
    dep_id: str,
    used_ports: Set[int],
) -> Optional[int]:
    """Detect if a started web app bound a hardcoded port instead of $PORT."""
    candidates: List[int] = []

    if pid:
        # 1. Try psutil process tree inspection
        try:
            import psutil  # type: ignore

            proc = psutil.Process(pid)
            procs = [proc] + proc.children(recursive=True)
            for p in procs:
                try:
                    for conn in p.net_connections(kind="inet"):
                        if conn.status == psutil.CONN_LISTEN and conn.laddr:
                            candidates.append(int(conn.laddr.port))
                except Exception:
                    pass
        except Exception:
            # 2. Fallback to lsof on macOS / Linux when psutil is unavailable
            try:
                lsof_bin = shutil.which("lsof")
                if lsof_bin:
                    tree_pids = [str(pid)]
                    pgrep_bin = shutil.which("pgrep")
                    if pgrep_bin:
                        ch = subprocess.run([pgrep_bin, "-P", str(pid)], capture_output=True, text=True, timeout=1)
                        tree_pids += [x.strip() for x in ch.stdout.splitlines() if x.strip()]
                    res = subprocess.run(
                        [lsof_bin, "-nP", "-a", "-p", ",".join(tree_pids), "-iTCP", "-sTCP:LISTEN"],
                        capture_output=True,
                        text=True,
                        timeout=2,
                    )
                    for m in re.finditer(r":(\d{2,5})\s+\(LISTEN\)", res.stdout):
                        candidates.append(int(m.group(1)))
            except Exception:
                pass

    # 3. Fallback to recent runtime log lines (e.g. "Running on http://localhost:4000")
    try:
        recent = log_hub.query(project_id=project_id, deployment_id=dep_id, limit=25)
        for row in recent:
            for m in _LOG_PORT_RE.finditer(row.get("message", "")):
                candidates.append(int(m.group(1)))
    except Exception:
        pass

    for cand in candidates:
        if cand in _CONTROL_PORTS or cand in used_ports or cand < 1024:
            continue
        if _is_port_open(cand):
            return cand
    return None


def _http_health_probe(port: int) -> bool:
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            return resp.status < 500
    except urllib.error.HTTPError as he:
        # 404/401/302 still proves HTTP server is alive and responding
        return he.code < 500
    except Exception:
        # Fallback to TCP connect
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            return s.connect_ex(("127.0.0.1", port)) == 0


def _create_snapshot(project_id: str, deployment_id: str, project_dir: Path) -> str:
    snap_dir = settings.snapshots_dir / project_id / deployment_id
    snap_dir.parent.mkdir(parents=True, exist_ok=True)
    if snap_dir.exists():
        shutil.rmtree(snap_dir, ignore_errors=True)
    shutil.copytree(
        project_dir,
        snap_dir,
        ignore=shutil.ignore_patterns("node_modules", ".git", "__pycache__", ".venv", "venv"),
    )
    return str(snap_dir)


def analyze_and_configure_project(project_id: str) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    if not proj:
        raise ValueError("Project not found")

    project_dir = Path(proj["project_dir"])
    db.execute("UPDATE projects SET status = 'scanning', updated_at = ? WHERE id = ?", (utc_now(), project_id))
    log_hub.emit(project_id, "Starting deep recursive project scan...", level="INFO", source="scanner")

    analysis = scan_project(project_dir)

    # Auto-import .env if present (never exposing secrets in response)
    dotenv_path = project_dir / ".env"
    if dotenv_path.is_file():
        imported = import_dotenv_into_project(project_id, dotenv_path)
        if imported:
            log_hub.emit(project_id, f"Securely encrypted and imported {imported} variables from .env", level="INFO", source="scanner")

    sec = analysis.get("security_scan") or {}
    for f in sec.get("findings", []):
        lvl = "ERROR" if f["severity"] == "critical" else "WARNING"
        log_hub.emit(project_id, f"Security check [{f['file']}]: {f['reason']}", level=lvl, source="scanner")

    # Preserve user custom overrides if already set, otherwise apply detected values
    runtime = analysis["detected_language"]
    framework = analysis["framework"]
    runtime_ver = analysis["runtime_version"]
    entry_point = proj["entry_point"] or analysis["entry_point"]
    working_subdir = proj["working_subdir"] if proj["working_subdir"] else analysis["working_subdir"]
    install_cmd = proj["install_command"] or analysis["install_command"]
    build_cmd = proj["build_command"] or analysis["build_command"]
    start_cmd = proj["start_command"] or analysis["start_command"]
    storage_bytes = analysis["file_stats"]["total_bytes"]

    status = "failed" if sec.get("blocked") else "ready"
    now = utc_now()
    db.execute(
        """UPDATE projects SET
            runtime = ?, framework = ?, runtime_version = ?, entry_point = ?,
            working_subdir = ?, install_command = ?, build_command = ?, start_command = ?,
            storage_bytes = ?, analysis_json = ?, status = ?, updated_at = ?
        WHERE id = ?""",
        (
            runtime, framework, runtime_ver, entry_point,
            working_subdir, install_cmd, build_cmd, start_cmd,
            storage_bytes, json.dumps(analysis), status, now, project_id,
        ),
    )

    # Refresh project_files metadata
    _sync_file_metadata(project_id, project_dir)

    log_hub.emit(
        project_id,
        f"Scan complete: language={runtime}, framework={framework}, entry={entry_point or 'none'}, files={analysis['file_stats']['total_files']}",
        level="INFO",
        source="scanner",
    )
    return analysis


def _sync_file_metadata(project_id: str, project_dir: Path) -> None:
    import hashlib
    db.execute("DELETE FROM project_files WHERE project_id = ?", (project_id,))
    now = utc_now()
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__", ".venv", "venv")]
        for fn in files:
            fp = Path(root) / fn
            rel = str(fp.relative_to(project_dir))
            try:
                data = fp.read_bytes()
                sha = hashlib.sha256(data).hexdigest()
                sz = len(data)
            except OSError:
                continue
            db.execute(
                "INSERT INTO project_files (id, project_id, rel_path, size_bytes, sha256, file_type, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("fil_" + uuid.uuid4().hex[:12], project_id, rel, sz, sha, fp.suffix.lower() or "file", now),
            )
    mongo_store.enqueue_project_files(project_id)


_DEPLOY_LOCKS_GUARD = threading.Lock()
_DEPLOY_LOCKS: Dict[str, threading.Lock] = {}


def _get_deploy_lock(project_id: str) -> threading.Lock:
    with _DEPLOY_LOCKS_GUARD:
        if project_id not in _DEPLOY_LOCKS:
            _DEPLOY_LOCKS[project_id] = threading.Lock()
        return _DEPLOY_LOCKS[project_id]


def deploy_project(
    project_id: str,
    trigger_type: str = "manual",
    force_install: bool = False,
    skip_install: bool = False,
) -> Dict[str, Any]:
    """Run full install -> build -> start -> health-check pipeline."""
    with _get_deploy_lock(project_id):
        return _deploy_project_locked(project_id, trigger_type, force_install, skip_install)


def _deploy_project_locked(
    project_id: str,
    trigger_type: str = "manual",
    force_install: bool = False,
    skip_install: bool = False,
) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    if not proj:
        raise ValueError("Project not found")

    t0 = time.monotonic()
    project_dir = Path(proj["project_dir"])
    last_ver_row = db.fetch_one("SELECT COALESCE(MAX(version), 0) AS v FROM deployments WHERE project_id = ?", (project_id,))
    next_ver = int(last_ver_row["v"]) + 1 if last_ver_row else 1
    dep_id = "dep_" + uuid.uuid4().hex[:12]
    now = utc_now()

    analysis = json.loads(proj.get("analysis_json") or "{}")
    if not analysis or trigger_type in ("upload", "rebuild"):
        analysis = analyze_and_configure_project(project_id)
        proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))

    db.execute(
        """INSERT INTO deployments
           (id, project_id, user_id, version, status, trigger_type, runtime, framework, entry_point,
            install_command, build_command, start_command, created_at)
           VALUES (?, ?, ?, ?, 'installing', ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            dep_id, project_id, proj["user_id"], next_ver, trigger_type,
            proj["runtime"], proj["framework"], proj["entry_point"],
            proj["install_command"], proj["build_command"], proj["start_command"], now,
        ),
    )

    log_hub.refresh_secrets(project_id)
    log_hub.emit(project_id, f"Deployment v{next_ver} ({dep_id}) started [{trigger_type}]", level="INFO", source="system", deployment_id=dep_id)

    # Security block check
    if (analysis.get("security_scan") or {}).get("blocked"):
        diag = diagnose_failure("security_scan", ["Critical security policy violation detected in uploaded files."], 1)
        return _fail_deployment(project_id, dep_id, t0, "Security policy violation", diag)

    # Step 1: Install dependencies
    cache_key = ""
    if not skip_install:
        db.execute("UPDATE projects SET status = 'installing', updated_at = ? WHERE id = ?", (utc_now(), project_id))
        ok, cache_key, inst_logs = install_dependencies(
            project_id,
            project_dir,
            analysis,
            dep_id,
            force=force_install,
            custom_install_cmd=proj.get("install_command", "") if proj.get("install_command") != analysis.get("install_command") else "",
        )
        if not ok:
            diag = diagnose_failure("install", inst_logs, 1)
            return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)

    # Step 2: Build step
    build_cmd = proj.get("build_command") or analysis.get("build_command") or ""
    if build_cmd:
        db.execute("UPDATE projects SET status = 'building', updated_at = ? WHERE id = ?", (utc_now(), project_id))
        db.execute("UPDATE deployments SET status = 'building' WHERE id = ?", (dep_id,))
        ok, build_logs = run_build_step(project_id, project_dir, analysis, build_cmd, dep_id)
        if not ok:
            diag = diagnose_failure("build", build_logs, 1)
            return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)

    # Snapshot verified source for rollback support
    snap_dir = _create_snapshot(project_id, dep_id, project_dir)
    db.execute("UPDATE deployments SET snapshot_dir = ?, build_cache_key = ? WHERE id = ?", (snap_dir, cache_key, dep_id))

    # Step 3: Start process / container
    return _start_runtime(project_id, dep_id, analysis, t0, trigger_type)


def _start_runtime(
    project_id: str,
    dep_id: str,
    analysis: Dict[str, Any],
    t0: float,
    trigger_type: str,
) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    assert proj is not None
    project_dir = Path(proj["project_dir"])
    subdir = proj.get("working_subdir") or analysis.get("working_subdir") or ""
    work_dir = safe_join(project_dir, subdir) if subdir else project_dir
    start_cmd = proj.get("start_command") or analysis.get("start_command") or ""
    if not start_cmd:
        diag = diagnose_failure("startup", ["No valid start command configured or detected."], 1)
        return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)

    # Allocate or reuse project port (avoid colliding with other running projects)
    used_ports = {
        int(r["port"])
        for r in db.fetch_all("SELECT port FROM projects WHERE id != ? AND port IS NOT NULL AND status = 'running'", (project_id,))
    }
    port = proj.get("port")
    if not port or port in used_ports:
        port = allocate_free_port(exclude=used_ports)

    env_map, _ = get_decrypted_env_dict(project_id)
    is_web = bool(analysis.get("is_web_app", False))

    db.execute("UPDATE deployments SET status = 'starting', port = ? WHERE id = ?", (port, dep_id))
    use_docker = _use_docker()

    container_id = ""
    pid: Optional[int] = None

    try:
        if use_docker:
            container_id = docker_runtime.start_container(
                project_id=project_id,
                slug=proj["slug"],
                work_dir=work_dir,
                language=proj["runtime"],
                start_command=start_cmd,
                port=port,
                env_vars=env_map,
                restart_policy=proj.get("restart_policy", "unless-stopped"),
                deployment_id=dep_id,
            )
        else:
            handle = sandbox_runtime.start_process(
                project_id=project_id,
                work_dir=work_dir,
                start_command=start_cmd,
                port=port,
                env_vars=env_map,
                deployment_id=dep_id,
            )
            pid = handle.pid
    except Exception as exc:
        diag = diagnose_failure("startup", [str(exc)], 1)
        return _fail_deployment(project_id, dep_id, t0, str(exc), diag)

    # Health check before marking as running!
    preview_url = f"/preview/{proj['slug']}/"
    if is_web:
        timeout_sec = min(settings.health_timeout_sec, 20)
        deadline = time.monotonic() + timeout_sec
        start_wait = time.monotonic()
        ready = False
        last_detect = 0.0

        while time.monotonic() < deadline:
            if _is_port_open(port):
                ready = True
                break
            info = docker_runtime.inspect_container(container_id) if use_docker else sandbox_runtime.inspect(project_id, pid)
            if not info.get("running"):
                break
            now_mono = time.monotonic()
            if not use_docker and (now_mono - start_wait) >= 2.0 and (now_mono - last_detect) >= 1.0:
                last_detect = now_mono
                adopted = _detect_bound_port(project_id, pid, dep_id, used_ports)
                if adopted is not None:
                    log_hub.emit(
                        project_id,
                        f"Detected service listening on port {adopted} (app ignored injected PORT={port}); adopting port {adopted} automatically.",
                        level="INFO",
                        source="system",
                        deployment_id=dep_id,
                    )
                    port = adopted
                    db.execute("UPDATE deployments SET port = ? WHERE id = ?", (port, dep_id))
                    ready = True
                    break
            time.sleep(0.3)

        if not ready:
            # Check if process died during startup
            info = docker_runtime.inspect_container(container_id) if use_docker else sandbox_runtime.inspect(project_id, pid)
            recent = [r["message"] for r in log_hub.query(project_id=project_id, deployment_id=dep_id, limit=40)]
            if not info.get("running"):
                rc = info.get("exit_code") or 1
                diag = diagnose_failure("startup", recent, rc)
                return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)
            # Process is alive but did not bind port in time
            stop_project(project_id, manual=False)
            diag = diagnose_failure("health_check", recent + [f"Service did not open port {port} within timeout."], 1)
            return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)

        healthy = _http_health_probe(port)
        health_status = "healthy" if healthy else "tcp-ready"
        final_status = "running"
        desired = "running"
    else:
        # Non-web script/worker: check after short window whether it exited cleanly or is long-running
        time.sleep(0.8)
        info = docker_runtime.inspect_container(container_id) if use_docker else sandbox_runtime.inspect(project_id, pid)
        if info and info.get("running"):
            final_status = "running"
            desired = "running"
            health_status = "running"
        else:
            rc = info.get("exit_code", 0) if info else 0
            if rc == 0:
                final_status = "stopped"
                desired = "stopped"
                health_status = "completed"
                log_hub.emit(project_id, "Script completed cleanly with exit code 0.", level="INFO", source="runtime", deployment_id=dep_id)
            else:
                recent = [r["message"] for r in log_hub.query(project_id=project_id, deployment_id=dep_id, limit=40)]
                diag = diagnose_failure("runtime", recent, int(rc))
                return _fail_deployment(project_id, dep_id, t0, diag["likely_cause"], diag)

    now = utc_now()
    dur_ms = int((time.monotonic() - t0) * 1000)
    db.execute(
        """UPDATE projects SET
            status = ?, desired_state = ?, manually_stopped = FALSE,
            port = ?, container_id = ?, pid = ?, preview_url = ?,
            active_deployment_id = ?, last_started_at = ?, last_deployed_at = ?,
            health_status = ?, consecutive_failures = 0, exit_code = 0, updated_at = ?
        WHERE id = ?""",
        (
            final_status, desired, port, container_id, pid, preview_url if is_web else "",
            dep_id, now, now, health_status, now, project_id,
        ),
    )
    db.execute(
        "UPDATE deployments SET status = ?, container_id = ?, port = ?, duration_ms = ?, exit_code = 0, finished_at = ? WHERE id = ?",
        (final_status, container_id, port, dur_ms, now, dep_id),
    )

    log_hub.emit(
        project_id,
        f"Deployment v{db.fetch_one('SELECT version FROM deployments WHERE id = ?', (dep_id,))['version']} {final_status} (port={port}, {dur_ms}ms)",
        level="INFO",
        source="system",
        deployment_id=dep_id,
    )
    if mongo_store.enabled:
        mongo_store.flush_once()
    return {
        "ok": True,
        "deployment_id": dep_id,
        "status": final_status,
        "port": port,
        "preview_url": preview_url if is_web else "",
        "duration_ms": dur_ms,
    }


def _fail_deployment(
    project_id: str,
    dep_id: str,
    t0: float,
    summary: str,
    diagnostics: Dict[str, Any],
) -> Dict[str, Any]:
    now = utc_now()
    dur_ms = int((time.monotonic() - t0) * 1000)
    ec = int(diagnostics.get("exit_code") or 1)
    db.execute(
        "UPDATE projects SET status = 'failed', health_status = 'unhealthy', exit_code = ?, updated_at = ? WHERE id = ?",
        (ec, now, project_id),
    )
    db.execute(
        "UPDATE deployments SET status = 'failed', duration_ms = ?, exit_code = ?, error_summary = ?, diagnostics_json = ?, finished_at = ? WHERE id = ?",
        (dur_ms, ec, summary, json.dumps(diagnostics), now, dep_id),
    )
    log_hub.emit(project_id, f"Deployment failed: {summary}", level="ERROR", source="system", deployment_id=dep_id)
    log_hub.emit(project_id, f"Suggested fix: {diagnostics.get('suggested_fix', '')}", level="WARNING", source="system", deployment_id=dep_id)
    return {
        "ok": False,
        "deployment_id": dep_id,
        "status": "failed",
        "error": summary,
        "diagnostics": diagnostics,
    }


def stop_project(project_id: str, manual: bool = True) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    if not proj:
        raise ValueError("Project not found")

    if proj.get("container_id") and _use_docker():
        docker_runtime.stop_container(proj["container_id"])
    else:
        sandbox_runtime.stop_process(project_id, proj.get("pid"))

    now = utc_now()
    db.execute(
        """UPDATE projects SET
            status = 'stopped', desired_state = 'stopped', manually_stopped = ?,
            pid = NULL, cpu_percent = 0.0, memory_mb = 0.0, health_status = 'stopped', updated_at = ?
        WHERE id = ?""",
        (manual, now, project_id),
    )
    if proj.get("active_deployment_id"):
        db.execute("UPDATE deployments SET status = 'stopped' WHERE id = ? AND status = 'running'", (proj["active_deployment_id"],))
    log_hub.emit(project_id, f"Project stopped ({'manual' if manual else 'system'}).", level="INFO", source="system")
    return {"ok": True, "status": "stopped", "manually_stopped": manual}


def start_or_restart_project(project_id: str, trigger_type: str = "manual") -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    if not proj:
        raise ValueError("Project not found")
    stop_project(project_id, manual=False)
    # If already analyzed and venv/deps installed, fast-start via deploy_project (hits cache!)
    return deploy_project(project_id, trigger_type=trigger_type, force_install=False)


def rollback_deployment(project_id: str, target_deployment_id: str) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    dep = db.fetch_one("SELECT * FROM deployments WHERE id = ? AND project_id = ?", (target_deployment_id, project_id))
    if not proj or not dep:
        raise ValueError("Deployment not found")
    snap = dep.get("snapshot_dir")
    if not snap or not Path(snap).is_dir():
        raise ValueError("Snapshot directory for that deployment is not available")

    stop_project(project_id, manual=False)
    project_dir = Path(proj["project_dir"])
    for child in list(project_dir.iterdir()):
        if child.name in ("node_modules", ".venv", "venv"):
            continue
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink()
    shutil.copytree(snap, project_dir, dirs_exist_ok=True)
    log_hub.emit(project_id, f"Rolled back source files to deployment v{dep['version']} ({target_deployment_id})", level="INFO", source="system")
    analyze_and_configure_project(project_id)
    return deploy_project(project_id, trigger_type="rollback")


def refresh_project_metrics(proj: Dict[str, Any]) -> Dict[str, Any]:
    """Read live status, CPU, memory without side effects."""
    project_id = proj["id"]
    if proj["status"] != "running":
        return {"running": False, "cpu_percent": 0.0, "memory_mb": 0.0}
    if proj.get("container_id") and _use_docker():
        info = docker_runtime.inspect_container(proj["container_id"])
        if not info or not info.get("running"):
            return {"running": False, "exit_code": info.get("exit_code") if info else 1, "cpu_percent": 0.0, "memory_mb": 0.0}
        st = docker_runtime.get_stats(proj["container_id"])
        return {"running": True, "exit_code": 0, **st}
    info = sandbox_runtime.inspect(project_id, proj.get("pid"))
    if not info.get("running"):
        return {"running": False, "exit_code": info.get("exit_code", 1), "cpu_percent": 0.0, "memory_mb": 0.0}
    st = get_pid_metrics(info.get("pid"))
    return {"running": True, "exit_code": None, **st}
