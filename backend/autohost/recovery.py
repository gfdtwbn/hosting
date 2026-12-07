"""Project Recovery Manager: persistent lifecycle, reboot/restart recovery, and crash backoff."""

from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List

from .config import settings
from .db import db, utc_now
from .executor import (
    _http_health_probe,
    _use_docker,
    deploy_project,
    refresh_project_metrics,
    start_or_restart_project,
    stop_project,
)
from .logs import log_hub
from .runtime_docker import docker_runtime
from .runtime_sandbox import is_pid_alive, sandbox_runtime


def _record_event(project_id: str, event_type: str, status: str, details: str = "") -> None:
    db.execute(
        "INSERT INTO recovery_events (id, project_id, event_type, status, details, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ("rec_" + uuid.uuid4().hex[:12], project_id, event_type, status, details, utc_now()),
    )


class ProjectRecoveryManager:
    """Ensures running projects survive frontend/backend restarts, Docker restarts, VPS reboots, and crashes."""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._recovering: set = set()
        self.status_summary: Dict[str, Any] = {
            "state": "idle",
            "last_scan_at": None,
            "reconnected": 0,
            "restarted": 0,
            "skipped_manual": 0,
            "failed": 0,
            "docker_mode": False,
        }

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self.recover_on_startup()
        self._thread = threading.Thread(target=self._watchdog_loop, daemon=True, name="autohost-recovery-watchdog")
        self._thread.start()

    def stop(self) -> None:
        """Graceful platform shutdown: stops monitoring WITHOUT killing independent user containers/processes."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)

    def recover_on_startup(self) -> Dict[str, Any]:
        use_docker = _use_docker()
        self.status_summary.update({
            "state": "recovering",
            "last_scan_at": utc_now(),
            "reconnected": 0,
            "restarted": 0,
            "skipped_manual": 0,
            "failed": 0,
            "docker_mode": use_docker,
        })

        projects = db.fetch_all("SELECT * FROM projects ORDER BY created_at ASC")
        for proj in projects:
            pid_db = proj["id"]
            policy = proj.get("restart_policy") or "unless-stopped"
            manually_stopped = bool(proj.get("manually_stopped"))
            desired = proj.get("desired_state") or "stopped"

            # 1. Check if container/process is ALREADY alive (survived backend/frontend restart!)
            already_alive = False
            if use_docker and proj.get("container_id"):
                info = docker_runtime.inspect_container(proj["container_id"])
                if info and info.get("running"):
                    already_alive = True
                    docker_runtime.attach_log_stream(pid_db, proj["container_id"], proj.get("active_deployment_id") or "")
            elif not use_docker and proj.get("pid"):
                if is_pid_alive(proj["pid"]):
                    already_alive = sandbox_runtime.reconnect_existing(
                        pid_db, int(proj["pid"]), int(proj.get("port") or 0), proj.get("active_deployment_id") or ""
                    )

            if already_alive:
                healthy = _http_health_probe(int(proj["port"])) if proj.get("port") else True
                db.execute(
                    "UPDATE projects SET status = 'running', health_status = ?, updated_at = ? WHERE id = ?",
                    ("healthy" if healthy else "running", utc_now(), pid_db),
                )
                _record_event(pid_db, "reconnect", "succeeded", f"Reconnected to live process/container without interruption (port={proj.get('port')})")
                log_hub.emit(pid_db, "Recovery Manager reconnected to running instance seamlessly.", level="INFO", source="recovery")
                self.status_summary["reconnected"] += 1
                continue

            # 2. Manually stopped projects must remain stopped!
            if manually_stopped:
                if proj["status"] == "running":
                    db.execute("UPDATE projects SET status = 'stopped', pid = NULL, updated_at = ? WHERE id = ?", (utc_now(), pid_db))
                self.status_summary["skipped_manual"] += 1
                continue

            # 3. Determine whether project should be recovered/restarted
            should_restart = False
            if policy == "always" and proj.get("start_command"):
                should_restart = True
            elif policy in ("unless-stopped", "on-failure") and desired == "running":
                should_restart = True

            if not should_restart:
                if proj["status"] == "running":
                    db.execute("UPDATE projects SET status = 'stopped', pid = NULL, updated_at = ? WHERE id = ?", (utc_now(), pid_db))
                continue

            # 4. Restart / Recreate eligible project
            db.execute("UPDATE projects SET status = 'recovering', updated_at = ? WHERE id = ?", (utc_now(), pid_db))
            log_hub.emit(pid_db, f"Startup Recovery Manager restarting project (policy={policy})...", level="INFO", source="recovery")
            _record_event(pid_db, "restart", "started", f"Startup recovery with policy={policy}")
            try:
                res = deploy_project(pid_db, trigger_type="auto_recovery", force_install=False)
                if res.get("ok"):
                    now = utc_now()
                    db.execute(
                        "UPDATE projects SET restart_count = restart_count + 1, last_restart_at = ?, updated_at = ? WHERE id = ?",
                        (now, now, pid_db),
                    )
                    _record_event(pid_db, "restart", "succeeded", f"Recovered on port {res.get('port')}")
                    self.status_summary["restarted"] += 1
                else:
                    _record_event(pid_db, "restart", "failed", res.get("error", "Unknown error"))
                    self.status_summary["failed"] += 1
            except Exception as exc:
                _record_event(pid_db, "restart", "failed", str(exc))
                self.status_summary["failed"] += 1

        self.status_summary["state"] = "monitoring"
        return dict(self.status_summary)

    def _watchdog_loop(self) -> None:
        while not self._stop_event.wait(2.5):
            try:
                running_projs = db.fetch_all("SELECT * FROM projects WHERE status = 'running'")
                for proj in running_projs:
                    if self._stop_event.is_set():
                        break
                    pid_db = proj["id"]
                    with self._lock:
                        if pid_db in self._recovering:
                            continue

                    metrics = refresh_project_metrics(proj)
                    if metrics.get("running"):
                        db.execute(
                            "UPDATE projects SET cpu_percent = ?, memory_mb = ?, updated_at = ? WHERE id = ?",
                            (metrics["cpu_percent"], metrics["memory_mb"], utc_now(), pid_db),
                        )
                        continue

                    # Process/container exited unexpectedly while status == 'running'!
                    ec = metrics.get("exit_code")
                    if ec is None:
                        ec = 1
                    self._handle_crash(proj, int(ec))
            except Exception:
                pass

    def _handle_crash(self, proj: Dict[str, Any], exit_code: int) -> None:
        pid_db = proj["id"]
        if bool(proj.get("manually_stopped")) or proj.get("desired_state") != "running":
            db.execute("UPDATE projects SET status = 'stopped', pid = NULL, exit_code = ?, updated_at = ? WHERE id = ?", (exit_code, utc_now(), pid_db))
            return

        log_hub.emit(pid_db, f"Crash detected: process exited unexpectedly with code {exit_code}.", level="ERROR", source="recovery")
        _record_event(pid_db, "crash_detected", "started", f"exit_code={exit_code}")

        policy = proj.get("restart_policy") or "unless-stopped"
        auto_restart = bool(proj.get("auto_restart", True))
        if not auto_restart or policy == "never" or (policy == "on-failure" and exit_code == 0):
            db.execute(
                "UPDATE projects SET status = 'crashed', pid = NULL, exit_code = ?, health_status = 'crashed', updated_at = ? WHERE id = ?",
                (exit_code, utc_now(), pid_db),
            )
            return

        failures = int(proj.get("consecutive_failures") or 0) + 1
        if failures > settings.max_crash_restarts:
            db.execute(
                "UPDATE projects SET status = 'crashed', pid = NULL, exit_code = ?, consecutive_failures = ?, health_status = 'crashed', updated_at = ? WHERE id = ?",
                (exit_code, failures, utc_now(), pid_db),
            )
            msg = f"Max crash restart limit ({settings.max_crash_restarts}) reached; project marked crashed."
            log_hub.emit(pid_db, msg, level="ERROR", source="recovery")
            _record_event(pid_db, "max_retries_exceeded", "failed", msg)
            return

        backoff = min(30, 2 ** (failures - 1))
        db.execute(
            "UPDATE projects SET status = 'recovering', consecutive_failures = ?, exit_code = ?, updated_at = ? WHERE id = ?",
            (failures, exit_code, utc_now(), pid_db),
        )

        def _recover_async() -> None:
            with self._lock:
                self._recovering.add(pid_db)
            try:
                log_hub.emit(pid_db, f"Applying exponential backoff ({backoff}s) before crash recovery attempt #{failures}...", level="WARNING", source="recovery")
                if self._stop_event.wait(backoff):
                    return
                # Re-check project wasn't manually stopped during backoff
                fresh = db.fetch_one("SELECT manually_stopped, desired_state FROM projects WHERE id = ?", (pid_db,))
                if not fresh or fresh["manually_stopped"] or fresh["desired_state"] != "running":
                    return
                res = deploy_project(pid_db, trigger_type="crash_recovery", force_install=False, skip_install=True)
                now = utc_now()
                if res.get("ok"):
                    db.execute(
                        "UPDATE projects SET restart_count = restart_count + 1, last_restart_at = ?, consecutive_failures = ?, updated_at = ? WHERE id = ?",
                        (now, failures, now, pid_db),
                    )
                    _record_event(pid_db, "crash_recovery", "succeeded", f"Recovered on attempt #{failures}")
                else:
                    _record_event(pid_db, "crash_recovery", "failed", res.get("error", ""))
            finally:
                with self._lock:
                    self._recovering.discard(pid_db)

        threading.Thread(target=_recover_async, daemon=True, name=f"recover-{pid_db}").start()

    # --- Bulk Controls ---

    def start_all(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        sql = "SELECT id FROM projects" + (" WHERE user_id = ?" if user_id else "")
        rows = db.fetch_all(sql, (user_id,) if user_id else ())
        results = []
        for r in rows:
            try:
                res = start_or_restart_project(r["id"], trigger_type="manual")
                results.append({"project_id": r["id"], "ok": res.get("ok", False)})
            except Exception as exc:
                results.append({"project_id": r["id"], "ok": False, "error": str(exc)})
        return {"action": "start_all", "count": len(results), "results": results}

    def stop_all(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        sql = "SELECT id FROM projects WHERE status IN ('running', 'recovering', 'starting')" + (" AND user_id = ?" if user_id else "")
        rows = db.fetch_all(sql, (user_id,) if user_id else ())
        for r in rows:
            stop_project(r["id"], manual=True)
        return {"action": "stop_all", "count": len(rows)}

    def restart_all(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        sql = "SELECT id FROM projects WHERE status = 'running'" + (" AND user_id = ?" if user_id else "")
        rows = db.fetch_all(sql, (user_id,) if user_id else ())
        results = []
        for r in rows:
            res = start_or_restart_project(r["id"], trigger_type="manual")
            db.execute("UPDATE projects SET restart_count = restart_count + 1, last_restart_at = ? WHERE id = ?", (utc_now(), r["id"]))
            results.append({"project_id": r["id"], "ok": res.get("ok", False)})
        return {"action": "restart_all", "count": len(results), "results": results}


recovery_manager = ProjectRecoveryManager()
