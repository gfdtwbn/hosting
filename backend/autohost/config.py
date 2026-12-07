"""Configuration and resource limit settings for AutoHost."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv_into_os() -> None:
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


_load_dotenv_into_os()


def _augment_runtime_path() -> None:
    """Include common user-local Node/runtime bin directories (e.g. ~/.local/node/bin, Homebrew, nvm)."""
    home = Path.home()
    candidates = [
        home / ".local" / "node" / "bin",
        home / ".local" / "bin",
        home / ".volta" / "bin",
        home / ".bun" / "bin",
        Path("/opt/homebrew/bin"),
        Path("/usr/local/bin"),
    ]
    nvm_dir = home / ".nvm" / "versions" / "node"
    if nvm_dir.is_dir():
        for ver_dir in sorted(nvm_dir.iterdir(), reverse=True):
            candidates.append(ver_dir / "bin")

    current = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    seen = set(current)
    added = []
    for p in candidates:
        s = str(p)
        try:
            exists = p.is_dir()
        except OSError:
            exists = False
        if exists and s not in seen:
            added.append(s)
            seen.add(s)
    if added:
        os.environ["PATH"] = os.pathsep.join(added + current)


_augment_runtime_path()


def _env_int(name: str, default: int) -> int:
    val = os.getenv(name)
    if val is None or val == "":
        return default
    try:
        return int(val)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    val = os.getenv(name)
    if val is None or val == "":
        return default
    try:
        return float(val)
    except ValueError:
        return default


@dataclass
class Settings:
    env: str = field(default_factory=lambda: os.getenv("AUTOHOST_ENV", "development"))
    host: str = field(default_factory=lambda: os.getenv("AUTOHOST_HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: _env_int("AUTOHOST_PORT", 8000))
    domain: str = field(default_factory=lambda: os.getenv("AUTOHOST_DOMAIN", "autohost.local"))
    public_scheme: str = field(default_factory=lambda: os.getenv("AUTOHOST_PUBLIC_SCHEME", "http"))

    root_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parents[2])
    data_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv("AUTOHOST_DATA_DIR", str(Path(__file__).resolve().parents[2] / "data"))
        ).resolve()
    )
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    mongo_uri: str = field(default_factory=lambda: os.getenv("MONGO_URI", ""))
    mongo_db_name: str = field(default_factory=lambda: os.getenv("MONGO_DB_NAME", os.getenv("DB_NAME", "hosting")))
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", ""))

    secret_key: str = field(
        default_factory=lambda: os.getenv("AUTOHOST_SECRET_KEY", "autohost-dev-session-secret-change-in-prod-32b")
    )
    encryption_key: str = field(
        default_factory=lambda: os.getenv("AUTOHOST_ENCRYPTION_KEY", "autohost-dev-master-enc-key-change-in-prod-32b")
    )

    runtime_mode: str = field(default_factory=lambda: os.getenv("AUTOHOST_RUNTIME_MODE", "auto"))
    docker_network: str = field(default_factory=lambda: os.getenv("AUTOHOST_DOCKER_NETWORK", "autohost_isolated"))

    max_upload_bytes: int = field(default_factory=lambda: _env_int("AUTOHOST_MAX_UPLOAD_MB", 100) * 1024 * 1024)
    max_unzip_bytes: int = field(default_factory=lambda: _env_int("AUTOHOST_MAX_UNZIP_MB", 300) * 1024 * 1024)
    max_files_per_project: int = field(default_factory=lambda: _env_int("AUTOHOST_MAX_FILES_PER_PROJECT", 5000))

    container_cpu: float = field(default_factory=lambda: _env_float("AUTOHOST_CONTAINER_CPU", 0.5))
    container_mem_mb: int = field(default_factory=lambda: _env_int("AUTOHOST_CONTAINER_MEM_MB", 512))
    container_disk_mb: int = field(default_factory=lambda: _env_int("AUTOHOST_CONTAINER_DISK_MB", 1024))
    container_pids: int = field(default_factory=lambda: _env_int("AUTOHOST_CONTAINER_PIDS", 64))

    install_timeout_sec: int = field(default_factory=lambda: _env_int("AUTOHOST_INSTALL_TIMEOUT_SEC", 300))
    build_timeout_sec: int = field(default_factory=lambda: _env_int("AUTOHOST_BUILD_TIMEOUT_SEC", 300))
    health_timeout_sec: int = field(default_factory=lambda: _env_int("AUTOHOST_HEALTH_TIMEOUT_SEC", 25))

    port_range_start: int = field(default_factory=lambda: _env_int("AUTOHOST_PORT_RANGE_START", 10000))
    port_range_end: int = field(default_factory=lambda: _env_int("AUTOHOST_PORT_RANGE_END", 19999))

    rate_limit_per_min: int = field(default_factory=lambda: _env_int("AUTOHOST_RATE_LIMIT_PER_MIN", 240))
    max_crash_restarts: int = field(default_factory=lambda: _env_int("AUTOHOST_MAX_CRASH_RESTARTS", 5))

    admin_email: str = field(default_factory=lambda: os.getenv("AUTOHOST_ADMIN_EMAIL", "sahil@autohost.local"))
    admin_username: str = field(default_factory=lambda: os.getenv("AUTOHOST_ADMIN_USERNAME", "sahil"))
    admin_password: str = field(default_factory=lambda: os.getenv("AUTOHOST_ADMIN_PASSWORD", "sahil@1234"))

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        for sub in ("projects", "uploads", "snapshots", "logs", "cache", "venvs"):
            (self.data_dir / sub).mkdir(parents=True, exist_ok=True)
        if not self.database_url:
            self.database_url = f"sqlite:///{self.data_dir / 'autohost.db'}"
        # Include bundled portable runtimes (e.g. tools/node/bin) if present
        node_bin = self.root_dir / "tools" / "node" / "bin"
        if node_bin.is_dir():
            cur_path = os.environ.get("PATH", "")
            if str(node_bin) not in cur_path.split(os.pathsep):
                os.environ["PATH"] = f"{node_bin}{os.pathsep}{cur_path}" if cur_path else str(node_bin)

    @property
    def projects_dir(self) -> Path:
        return self.data_dir / "projects"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def snapshots_dir(self) -> Path:
        return self.data_dir / "snapshots"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def venvs_dir(self) -> Path:
        return self.data_dir / "venvs"


settings = Settings()
