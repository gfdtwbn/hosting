"""Isolated local process sandbox runtime manager (fallback when Docker daemon is unavailable)."""

from __future__ import annotations

import json
import os
import resource
import shlex
import shutil
import signal
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from .config import settings
from .installer import get_project_venv_dir
from .logs import log_hub


def allocate_free_port(exclude: Optional[set] = None) -> int:
    used = exclude or set()
    for port in range(settings.port_range_start, settings.port_range_end + 1):
        if port in used:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No free port available in configured range")


def is_pid_alive(pid: Optional[int]) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def get_pid_metrics(pid: Optional[int]) -> Dict[str, float]:
    if not is_pid_alive(pid):
        return {"cpu_percent": 0.0, "memory_mb": 0.0}
    try:
        res = subprocess.run(
            ["ps", "-o", "pcpu=,rss=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = res.stdout.strip().split()
            cpu = float(parts[0])
            rss_kb = float(parts[1])
            return {"cpu_percent": round(cpu, 2), "memory_mb": round(rss_kb / 1024.0, 2)}
    except Exception:
        pass
    return {"cpu_percent": 0.0, "memory_mb": 0.0}


def _apply_sandbox_limits() -> None:
    """Apply POSIX resource limits and new process session for isolation."""
    os.setsid()
    # Limit max file size created by user app (64 MB)
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
    except Exception:
        pass
    # Limit open file descriptors
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (512, 512))
    except Exception:
        pass


@dataclass
class SandboxHandle:
    project_id: str
    pid: int
    port: int
    proc: Optional[subprocess.Popen]
    started_at: float
    exit_code: Optional[int] = None


class SandboxRuntimeManager:
    """Manages isolated user subprocesses with resource limits, log capture, and state persistence."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._handles: Dict[str, SandboxHandle] = {}
        self._state_dir = settings.data_dir / "runtime_state"
        self._state_dir.mkdir(parents=True, exist_ok=True)

    def _state_file(self, project_id: str) -> Path:
        return self._state_dir / f"{project_id}.json"

    def _save_state(self, project_id: str, pid: int, port: int, started_at: float) -> None:
        self._state_file(project_id).write_text(
            json.dumps({"project_id": project_id, "pid": pid, "port": port, "started_at": started_at}),
            encoding="utf-8",
        )

    def _clear_state(self, project_id: str) -> None:
        sf = self._state_file(project_id)
        if sf.exists():
            sf.unlink()

    def _resolve_command(self, project_id: str, start_command: str, port: int) -> list:
        venv_dir = get_project_venv_dir(project_id)
        venv_python = venv_dir / "bin" / "python"
        cmd_str = start_command.replace("$PORT", str(port)).replace("${PORT}", str(port))
        parts = shlex.split(cmd_str)
        if not parts:
            raise ValueError("Empty start command")
        if parts[0] in ("python", "python3") and venv_python.is_file():
            parts[0] = str(venv_python)
        elif parts[0] in ("uvicorn", "flask", "gunicorn", "streamlit"):
            venv_tool = venv_dir / "bin" / parts[0]
            if venv_tool.is_file():
                parts[0] = str(venv_tool)
        elif parts[0] == "python3" and not shutil.which("python3"):
            import sys
            parts[0] = sys.executable
        return parts

    def start_process(
        self,
        project_id: str,
        work_dir: Path,
        start_command: str,
        port: int,
        env_vars: Dict[str, str],
        deployment_id: str = "",
    ) -> SandboxHandle:
        self.stop_process(project_id)

        cmd_parts = self._resolve_command(project_id, start_command, port)
        venv_bin = get_project_venv_dir(project_id) / "bin"
        path_prefix = f"{venv_bin}:" if venv_bin.is_dir() else ""

        sandbox_home = settings.cache_dir / f"sandbox_home_{project_id}"
        sandbox_home.mkdir(parents=True, exist_ok=True)

        # Sanitized env: strip all AUTOHOST_* / DATABASE_URL / REDIS_URL from host
        safe_env: Dict[str, str] = {
            "PATH": path_prefix + os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(sandbox_home),
            "TMPDIR": "/tmp",
            "PYTHONUNBUFFERED": "1",
            "PORT": str(port),
            "HOST": "0.0.0.0",
        }
        for k, v in env_vars.items():
            if not k.startswith("AUTOHOST_"):
                safe_env[k] = v

        raw_log = settings.logs_dir / f"{project_id}.stdout.log"
        # Redirect stdout/stderr to a persistent append file AND tail it live, so if the
        # AutoHost backend restarts, the child process does NOT get SIGPIPE!
        log_fh = open(raw_log, "a+", encoding="utf-8")
        log_fh.seek(0, os.SEEK_END)
        start_offset = log_fh.tell()

        log_hub.emit(
            project_id,
            f"Starting isolated sandbox process: {' '.join(cmd_parts)} (port={port})",
            level="INFO",
            source="runtime",
            deployment_id=deployment_id,
        )

        proc = subprocess.Popen(
            cmd_parts,
            cwd=str(work_dir),
            env=safe_env,
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            close_fds=True,
            preexec_fn=_apply_sandbox_limits,
        )
        log_fh.close()

        now = time.time()
        handle = SandboxHandle(project_id=project_id, pid=proc.pid, port=port, proc=proc, started_at=now)
        with self._lock:
            self._handles[project_id] = handle
        self._save_state(project_id, proc.pid, port, now)

        self._start_log_tailer(project_id, raw_log, start_offset, proc.pid, deployment_id)
        return handle

    def _start_log_tailer(
        self,
        project_id: str,
        raw_log: Path,
        offset: int,
        pid: int,
        deployment_id: str,
    ) -> None:
        def _tail() -> None:
            pos = offset
            while True:
                if raw_log.exists():
                    try:
                        with open(raw_log, "r", encoding="utf-8", errors="ignore") as f:
                            f.seek(pos)
                            chunk = f.read()
                            pos = f.tell()
                        if chunk:
                            for line in chunk.splitlines():
                                if line.strip():
                                    lvl = (
                                        "ERROR"
                                        if any(k in line.lower() for k in ("traceback", "error", "exception", "critical"))
                                        else ("WARNING" if "warn" in line.lower() else "INFO")
                                    )
                                    log_hub.emit(project_id, line, level=lvl, source="runtime", deployment_id=deployment_id)
                    except OSError:
                        pass

                with self._lock:
                    h = self._handles.get(project_id)
                if not h or h.pid != pid:
                    break
                if h.proc is not None:
                    rc = h.proc.poll()
                    if rc is not None:
                        h.exit_code = rc
                        # Drain any final output once more
                        time.sleep(0.1)
                        try:
                            with open(raw_log, "r", encoding="utf-8", errors="ignore") as f:
                                f.seek(pos)
                                for line in f.read().splitlines():
                                    if line.strip():
                                        log_hub.emit(project_id, line, level="ERROR" if rc != 0 else "INFO", source="runtime", deployment_id=deployment_id)
                        except OSError:
                            pass
                        break
                elif not is_pid_alive(pid):
                    break
                time.sleep(0.2)

        threading.Thread(target=_tail, daemon=True, name=f"tail-{project_id}").start()

    def reconnect_existing(self, project_id: str, pid: int, port: int, deployment_id: str = "") -> bool:
        """Reconnect to a live detached process after AutoHost server restart without killing it."""
        if not is_pid_alive(pid):
            self._clear_state(project_id)
            return False
        with self._lock:
            self._handles[project_id] = SandboxHandle(
                project_id=project_id,
                pid=pid,
                port=port,
                proc=None,
                started_at=time.time(),
            )
        raw_log = settings.logs_dir / f"{project_id}.stdout.log"
        offset = raw_log.stat().st_size if raw_log.exists() else 0
        self._start_log_tailer(project_id, raw_log, offset, pid, deployment_id)
        return True

    def inspect(self, project_id: str, db_pid: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            h = self._handles.get(project_id)
        pid = h.pid if h else db_pid
        if h and h.proc is not None:
            rc = h.proc.poll()
            if rc is not None:
                h.exit_code = rc
                return {"running": False, "pid": pid, "exit_code": rc}
            return {"running": True, "pid": pid, "exit_code": None}
        alive = is_pid_alive(pid)
        return {"running": alive, "pid": pid, "exit_code": None if alive else (h.exit_code if h else 1)}

    def stop_process(self, project_id: str, db_pid: Optional[int] = None) -> None:
        with self._lock:
            h = self._handles.pop(project_id, None)
        pid = h.pid if h else db_pid
        if h and h.proc is not None and h.proc.poll() is None:
            try:
                os.killpg(os.getpgid(h.proc.pid), signal.SIGTERM)
                h.proc.wait(timeout=4)
            except Exception:
                try:
                    os.killpg(os.getpgid(h.proc.pid), signal.SIGKILL)
                except Exception:
                    pass
        elif pid and is_pid_alive(pid):
            try:
                os.killpg(os.getpgid(pid), signal.SIGTERM)
                for _ in range(20):
                    if not is_pid_alive(pid):
                        break
                    time.sleep(0.15)
                if is_pid_alive(pid):
                    os.killpg(os.getpgid(pid), signal.SIGKILL)
            except Exception:
                try:
                    os.kill(pid, signal.SIGKILL)
                except Exception:
                    pass
        self._clear_state(project_id)


sandbox_runtime = SandboxRuntimeManager()
