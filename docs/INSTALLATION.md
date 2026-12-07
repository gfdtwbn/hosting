# Installation Guide

## Prerequisites
- **Production**: Linux VPS (Ubuntu 22.04/24.04 or Debian 12) with Docker Engine 24+, Docker Compose v2+, and root/sudo access. Note: shared web hosting cannot run isolated Docker containers.
- **Local Development**: Python 3.9+ (plus Node.js 20+ if running the standalone Next.js frontend dev server).

## 1. Local Zero-Dependency Setup
```bash
git clone <your-repo> autohost && cd autohost
python3 backend/run_local.py
```
This starts the HTTP + WebSocket + SSE + Reverse Proxy server on `http://0.0.0.0:8000` backed by SQLite WAL and the built-in SaaS console.

## 2. Full Stack Setup (FastAPI + Next.js)
Backend:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
PYTHONPATH=backend uvicorn autohost.fastapi_app:app --host 0.0.0.0 --port 8000
```
Frontend:
```bash
cd frontend
npm install
npm run dev
```

## 3. Docker Runtime Base Images
Build the non-root isolated runtime images before starting production containers:
```bash
docker build -t autohost-runtime-python:latest -f infra/dockerfiles/runtime-python.Dockerfile .
docker build -t autohost-runtime-node:latest -f infra/dockerfiles/runtime-node.Dockerfile .
docker build -t autohost-runtime-static:latest -f infra/dockerfiles/runtime-static.Dockerfile .
```
