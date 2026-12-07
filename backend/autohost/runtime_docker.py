"""Production Docker Engine isolated container manager for AutoHost."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import settings
from .logs import log_hub


def docker_available() -> bool:
    if settings.runtime_mode == "sandbox":
        return False
    if not shutil.which("docker"):
        return False
    try:
        res = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=4)
        return res.returncode == 0
    except Exception:
        return False


def _image_for_runtime(language: str) -> str:
    return {
        "python": "autohost-runtime-python:latest",
        "javascript": "autohost-runtime-node:latest",
        "typescript": "autohost-runtime-node:latest",
        "html": "autohost-runtime-static:latest",
        "php": "php:8.2-cli-alpine",
        "go": "golang:1.22-alpine",
        "ruby": "ruby:3.3-alpine",
        "java": "eclipse-temurin:17-jdk-alpine",
    }.get(language, "autohost-runtime-multi:latest")


def _docker_restart_policy(policy: str) -> str:
    return {
        "always": "always",
        "on-failure": "on-failure:5",
        "unless-stopped": "unless-stopped",
        "never": "no",
    }.get(policy, "unless-stopped")


class DockerRuntimeManager:
    """Manages isolated user containers via Docker CLI with strict security limits."""

    def ensure_network(self) -> None:
        res = subprocess.run(
            ["docker", "network", "inspect", settings.docker_network],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            subprocess.run(
                ["docker", "network", "create", "--driver", "bridge", settings.docker_network],
                capture_output=True,
                text=True,
            )

    def container_name(self, project_id: str) -> str:
        return f"autohost_proj_{project_id}"

    def start_container(
        self,
        project_id: str,
        slug: str,
        work_dir: Path,
        language: str,
        start_command: str,
        port: int,
        env_vars: Dict[str, str],
        restart_policy: str,
        deployment_id: str = "",
    ) -> str:
        self.ensure_network()
        cname = self.container_name(project_id)
        # Remove previous stopped container with same name if any
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True, text=True)

        image = _image_for_runtime(language)
        cmd = [
            "docker", "run", "-d",
            "--name", cname,
            "--label", "autohost.managed=true",
            "--label", f"autohost.project_id={project_id}",
            "--label", f"autohost.slug={slug}",
            "--restart", _docker_restart_policy(restart_policy),
            "--network", settings.docker_network,
            "--cpus", str(settings.container_cpu),
            "--memory", f"{settings.container_mem_mb}m",
            "--memory-swap", f"{settings.container_mem_mb}m",
            "--pids-limit", str(settings.container_pids),
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--user", "10001:10001",
            "-v", f"{work_dir.resolve()}:/app:rw",
            "-w", "/app",
            "-p", f"127.0.0.1:{port}:{port}",
        ]
        # Inject PORT and project env vars (never host secrets or docker.sock)
        merged_env = dict(env_vars)
        merged_env["PORT"] = str(port)
        merged_env["HOST"] = "0.0.0.0"
        for k, v in merged_env.items():
            cmd.extend(["-e", f"{k}={v}"])

        cmd.extend([image, "sh", "-c", start_command])
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode != 0:
            raise RuntimeError(f"Docker container start failed: {res.stderr.strip()}")
        cid = res.stdout.strip()
        self.attach_log_stream(project_id, cid, deployment_id)
        return cid

    def attach_log_stream(self, project_id: str, container_id: str, deployment_id: str = "") -> None:
        def _reader() -> None:
            proc = subprocess.Popen(
                ["docker", "logs", "-f", "--tail", "50", container_id],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                s = line.rstrip("\r\n")
                if s:
                    lvl = "ERROR" if "error" in s.lower() or "traceback" in s.lower() else "INFO"
                    log_hub.emit(project_id, s, level=lvl, source="runtime", deployment_id=deployment_id)

        threading.Thread(target=_reader, daemon=True, name=f"dlogs-{project_id}").start()

    def inspect_container(self, container_id_or_name: str) -> Optional[Dict[str, Any]]:
        if not container_id_or_name:
            return None
        res = subprocess.run(
            ["docker", "inspect", container_id_or_name],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            return None
        try:
            data = json.loads(res.stdout)[0]
            state = data.get("State", {})
            return {
                "id": data.get("Id", ""),
                "running": bool(state.get("Running", False)),
                "exit_code": state.get("ExitCode", 0),
                "started_at": state.get("StartedAt", ""),
                "restart_count": data.get("RestartCount", 0),
            }
        except Exception:
            return None

    def get_stats(self, container_id_or_name: str) -> Dict[str, float]:
        res = subprocess.run(
            ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}|{{.MemUsage}}", container_id_or_name],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode != 0 or "|" not in res.stdout:
            return {"cpu_percent": 0.0, "memory_mb": 0.0}
        try:
            cpu_s, mem_s = res.stdout.strip().split("|", 1)
            cpu = float(cpu_s.replace("%", "").strip() or 0.0)
            mem_part = mem_s.split("/")[0].strip()
            mem_mb = float(mem_part.replace("MiB", "").replace("MB", "").strip()) if "MiB" in mem_part or "MB" in mem_part else 0.0
            return {"cpu_percent": cpu, "memory_mb": mem_mb}
        except Exception:
            return {"cpu_percent": 0.0, "memory_mb": 0.0}

    def stop_container(self, container_id_or_name: str) -> None:
        subprocess.run(["docker", "stop", "-t", "5", container_id_or_name], capture_output=True, text=True)

    def restart_container(self, container_id_or_name: str) -> bool:
        res = subprocess.run(["docker", "restart", "-t", "5", container_id_or_name], capture_output=True, text=True)
        return res.returncode == 0

    def remove_container(self, container_id_or_name: str) -> None:
        subprocess.run(["docker", "rm", "-f", container_id_or_name], capture_output=True, text=True)


docker_runtime = DockerRuntimeManager()
