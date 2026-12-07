"""Automatic dependency installation engine with isolation, caching, and real log streaming."""

from __future__ import annotations

import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .config import settings
from .logs import log_hub
from .security import safe_join


def _compute_manifest_hash(work_dir: Path, extra_tokens: Optional[List[str]] = None) -> str:
    h = hashlib.sha256()
    for name in ("requirements.txt", "pyproject.toml", "Pipfile", "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "go.mod"):
        p = work_dir / name
        if p.is_file():
            h.update(name.encode())
            h.update(p.read_bytes())
    if extra_tokens:
        h.update(",".join(sorted(extra_tokens)).encode())
    return h.hexdigest()[:16]


def _run_streamed_cmd(
    cmd: List[str],
    cwd: Path,
    env: Dict[str, str],
    project_id: str,
    deployment_id: str,
    source: str,
    timeout_sec: int,
    collected_logs: List[str],
) -> int:
    log_hub.emit(project_id, f"$ {' '.join(cmd)}", level="INFO", source=source, deployment_id=deployment_id)
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        start_new_session=True,
    )
    deadline = time.monotonic() + timeout_sec
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            s = line.rstrip("\r\n")
            if s:
                collected_logs.append(s)
                low_s = s.lower()
                lvl = "ERROR" if any(k in low_s for k in ("error:", "traceback", "fatal:", "err!")) or low_s.startswith("error ") else (
                    "WARNING" if "warning:" in low_s or low_s.startswith("warn") else "INFO"
                )
                log_hub.emit(project_id, s, level=lvl, source=source, deployment_id=deployment_id)
            if time.monotonic() > deadline:
                proc.kill()
                msg = f"Command timed out after {timeout_sec}s"
                collected_logs.append(msg)
                log_hub.emit(project_id, msg, level="ERROR", source=source, deployment_id=deployment_id)
                return 124
        return proc.wait(timeout=max(1, int(deadline - time.monotonic())))
    except subprocess.TimeoutExpired:
        proc.kill()
        msg = f"Command timed out after {timeout_sec}s"
        collected_logs.append(msg)
        log_hub.emit(project_id, msg, level="ERROR", source=source, deployment_id=deployment_id)
        return 124
    finally:
        try:
            proc.stdout.close()
        except Exception:
            pass


def get_project_venv_dir(project_id: str) -> Path:
    return settings.venvs_dir / project_id


def install_dependencies(
    project_id: str,
    project_dir: Path,
    analysis: Dict[str, Any],
    deployment_id: str,
    force: bool = False,
    custom_install_cmd: str = "",
) -> Tuple[bool, str, List[str]]:
    """Install dependencies for the analyzed project. Returns (ok, cache_key, log_lines)."""
    logs: List[str] = []
    sec = analysis.get("security_scan") or {}
    if sec.get("blocked"):
        msg = "Installation aborted: project failed static security scan."
        logs.append(msg)
        log_hub.emit(project_id, msg, level="ERROR", source="installer", deployment_id=deployment_id)
        return False, "", logs

    subdir = analysis.get("working_subdir") or ""
    work_dir = safe_join(project_dir, subdir) if subdir else project_dir
    lang = analysis.get("detected_language", "unknown")
    inferred_pkgs: List[str] = list(analysis.get("inferred_packages") or [])
    cache_key = _compute_manifest_hash(work_dir, inferred_pkgs)
    cache_marker = settings.cache_dir / f"{project_id}.install_key"

    # Build sanitized environment without leaking host AutoHost secrets
    safe_env = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(settings.cache_dir / f"home_{project_id}"),
        "TMPDIR": "/tmp",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PYTHONUNBUFFERED": "1",
    }
    Path(safe_env["HOME"]).mkdir(parents=True, exist_ok=True)

    # Check missing runtimes upfront
    missing = analysis.get("missing_requirements") or []
    if missing and not custom_install_cmd:
        for m in missing:
            logs.append(m)
            log_hub.emit(project_id, m, level="ERROR", source="installer", deployment_id=deployment_id)
        return False, cache_key, logs

    # Cache check
    venv_dir = get_project_venv_dir(project_id)
    if not force and cache_marker.is_file() and cache_marker.read_text().strip() == cache_key:
        if lang == "python" and (venv_dir / "bin" / "python").is_file():
            msg = f"Build cache hit ({cache_key}); reusing existing Python virtual environment."
            logs.append(msg)
            log_hub.emit(project_id, msg, level="INFO", source="installer", deployment_id=deployment_id)
            return True, cache_key, logs
        if lang in ("javascript", "typescript") and (work_dir / "node_modules").is_dir():
            msg = f"Build cache hit ({cache_key}); reusing existing node_modules."
            logs.append(msg)
            log_hub.emit(project_id, msg, level="INFO", source="installer", deployment_id=deployment_id)
            return True, cache_key, logs

    if custom_install_cmd.strip():
        rc = _run_streamed_cmd(
            shlex.split(custom_install_cmd),
            work_dir,
            safe_env,
            project_id,
            deployment_id,
            "installer",
            settings.install_timeout_sec,
            logs,
        )
        if rc == 0:
            cache_marker.write_text(cache_key)
        return rc == 0, cache_key, logs

    if lang == "python":
        py_bin = shutil.which("python3") or sys.executable
        if not (venv_dir / "bin" / "python").is_file() or force:
            if venv_dir.exists() and force:
                shutil.rmtree(venv_dir, ignore_errors=True)
            log_hub.emit(project_id, f"Creating isolated Python virtual environment at {venv_dir.name}...", source="installer", deployment_id=deployment_id)
            rc = _run_streamed_cmd(
                [py_bin, "-m", "venv", str(venv_dir)],
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                60,
                logs,
            )
            if rc != 0:
                return False, cache_key, logs

        pip_bin = str(venv_dir / "bin" / "pip")
        req_file = work_dir / "requirements.txt"
        pyproject_file = work_dir / "pyproject.toml"
        pipfile = work_dir / "Pipfile"

        if req_file.is_file() and req_file.read_text(encoding="utf-8", errors="ignore").strip():
            rc = _run_streamed_cmd(
                [pip_bin, "install", "--no-input", "-r", "requirements.txt"],
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                settings.install_timeout_sec,
                logs,
            )
            if rc != 0:
                return False, cache_key, logs
        elif pyproject_file.is_file():
            rc = _run_streamed_cmd(
                [pip_bin, "install", "--no-input", "."],
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                settings.install_timeout_sec,
                logs,
            )
            if rc != 0:
                return False, cache_key, logs
        elif pipfile.is_file():
            rc = _run_streamed_cmd(
                [pip_bin, "install", "--no-input", "pipenv"],
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                settings.install_timeout_sec,
                logs,
            )
            if rc == 0:
                rc = _run_streamed_cmd(
                    [str(venv_dir / "bin" / "pipenv"), "install", "--system"],
                    work_dir,
                    safe_env,
                    project_id,
                    deployment_id,
                    "installer",
                    settings.install_timeout_sec,
                    logs,
                )
            if rc != 0:
                return False, cache_key, logs
        elif inferred_pkgs:
            log_hub.emit(
                project_id,
                f"No requirements.txt found; auto-installing detected third-party packages: {', '.join(inferred_pkgs)}",
                level="INFO",
                source="installer",
                deployment_id=deployment_id,
            )
            rc = _run_streamed_cmd(
                [pip_bin, "install", "--no-input", *inferred_pkgs],
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                settings.install_timeout_sec,
                logs,
            )
            if rc != 0:
                return False, cache_key, logs
        else:
            msg = "No Python dependency manifest with packages found; isolated stdlib virtualenv ready."
            logs.append(msg)
            log_hub.emit(project_id, msg, level="INFO", source="installer", deployment_id=deployment_id)

        cache_marker.write_text(cache_key)
        return True, cache_key, logs

    if lang in ("javascript", "typescript"):
        pm = analysis.get("package_manager") or "npm"
        pm_bin = shutil.which(pm)
        if not pm_bin:
            msg = f"Package manager '{pm}' / Node.js runtime is not installed on this host."
            logs.append(msg)
            log_hub.emit(project_id, msg, level="ERROR", source="installer", deployment_id=deployment_id)
            return False, cache_key, logs
        if (work_dir / "package.json").is_file():
            args = [pm_bin, "install"]
            if pm == "npm":
                args += ["--no-audit", "--no-fund"]
            rc = _run_streamed_cmd(
                args,
                work_dir,
                safe_env,
                project_id,
                deployment_id,
                "installer",
                settings.install_timeout_sec,
                logs,
            )
            if rc != 0:
                return False, cache_key, logs
        cache_marker.write_text(cache_key)
        return True, cache_key, logs

    if lang == "go" and (work_dir / "go.mod").is_file():
        go_bin = shutil.which("go")
        if not go_bin:
            logs.append("Go toolchain not found.")
            return False, cache_key, logs
        rc = _run_streamed_cmd([go_bin, "mod", "download"], work_dir, safe_env, project_id, deployment_id, "installer", settings.install_timeout_sec, logs)
        return rc == 0, cache_key, logs

    if lang in ("html", "ruby", "shell", "php", "java"):
        log_hub.emit(project_id, f"Runtime '{lang}' requires no extra package installation step.", level="INFO", source="installer", deployment_id=deployment_id)
        cache_marker.write_text(cache_key)
        return True, cache_key, logs

    msg = f"Unsupported language/runtime '{lang}' for automatic installation."
    logs.append(msg)
    log_hub.emit(project_id, msg, level="ERROR", source="installer", deployment_id=deployment_id)
    return False, cache_key, logs


def run_build_step(
    project_id: str,
    project_dir: Path,
    analysis: Dict[str, Any],
    build_command: str,
    deployment_id: str,
) -> Tuple[bool, List[str]]:
    logs: List[str] = []
    if not build_command.strip():
        return True, logs

    subdir = analysis.get("working_subdir") or ""
    work_dir = safe_join(project_dir, subdir) if subdir else project_dir
    venv_bin = get_project_venv_dir(project_id) / "bin"
    path_prefix = f"{venv_bin}:" if venv_bin.is_dir() else ""
    build_home = settings.cache_dir / f"home_{project_id}"
    build_home.mkdir(parents=True, exist_ok=True)
    safe_env = {
        "PATH": path_prefix + os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(build_home),
        "TMPDIR": "/tmp",
    }
    rc = _run_streamed_cmd(
        shlex.split(build_command),
        work_dir,
        safe_env,
        project_id,
        deployment_id,
        "build",
        settings.build_timeout_sec,
        logs,
    )
    return rc == 0, logs
