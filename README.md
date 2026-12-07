# AutoHost — Universal Auto Hosting Platform

**"Upload. Detect. Install. Run. Deploy."**

AutoHost is a full-stack hosting platform that accepts individual code files, folders, and ZIP/TAR archives, recursively inspects project structures, installs dependencies in isolated environments, executes applications with resource limits, streams live logs over WebSockets/SSE, routes previews through a reverse proxy, and automatically recovers running applications across crashes, server restarts, and VPS reboots.

## Key Capabilities

- **Deep Recursive Project Scanner**: Inspects every directory and nested subdirectory for Python (`requirements.txt`, `pyproject.toml`, `Pipfile`, `manage.py`, FastAPI, Flask, Django), JavaScript/TypeScript (`package.json`, `pnpm-lock.yaml`, `yarn.lock`, `bun.lock`, Next.js, Vite, React, Express, NestJS), Static HTML, PHP, Go, Ruby, Java, Dockerfiles, monorepos, multi-app archives, `.env` requirements, and database configurations.
- **Automatic Installation & Build Engine**: Isolated Python `venv` and package manager (`npm`, `pnpm`, `yarn`, `bun`) support with dependency manifest caching.
- **Isolated Execution Engine**:
  - **Production Mode**: Docker containers with `--cap-drop=ALL`, `--security-opt=no-new-privileges`, `--read-only`, `--cpus`, `--memory`, `--pids-limit`, non-root user `10001:10001`, isolated bridge network, and zero Docker socket access inside user containers.
  - **Local Sandbox Mode**: Zero-dependency isolated subprocess sandbox with POSIX `resource.setrlimit`, sanitized environment variables, and process-group lifecycle management when Docker is not present.
- **Project Recovery Manager**: Persists desired state, start commands, ports, and encrypted environment variables in PostgreSQL/SQLite. Reconnects seamlessly to live instances when the backend/frontend restarts, restarts eligible apps on VPS reboot, enforces `always` / `on-failure` / `unless-stopped` / `never` policies, preserves manually stopped apps, and applies exponential backoff crash recovery.
- **Live Terminal, File Manager, Env Vars & Reverse Proxy Preview**: Real-time SSE & WebSocket log streaming with secret redaction, syntax-highlighted editor with directory traversal guards, encrypted env var storage, and `/preview/<slug>/` + subdomain routing.

## Quick Start

### Option 1: Zero-Dependency Local Mode (Python 3.9+ only)
```bash
python3 backend/run_local.py
```
Open `http://localhost:8000`. Default bootstrap admin: `admin@autohost.local` / `Admin1234!`.

### Option 2: Production Docker Compose Stack (Linux VPS / Docker Desktop)
```bash
cp .env.example .env
# Edit AUTOHOST_SECRET_KEY, AUTOHOST_ENCRYPTION_KEY, POSTGRES_PASSWORD in .env
docker build -t autohost-runtime-python:latest -f infra/dockerfiles/runtime-python.Dockerfile .
docker build -t autohost-runtime-node:latest -f infra/dockerfiles/runtime-node.Dockerfile .
docker build -t autohost-runtime-static:latest -f infra/dockerfiles/runtime-static.Dockerfile .
docker compose up -d --build
```

## Documentation
- [Installation Guide](docs/INSTALLATION.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Production Deployment Guide](docs/PRODUCTION_DEPLOYMENT.md)
- [Server Requirements](docs/SERVER_REQUIREMENTS.md)
- [Security Architecture](docs/SECURITY.md)
