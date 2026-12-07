# Development Guide

## Repository Layout
- `backend/autohost/`: Shared core engine (`scanner.py`, `security.py`, `installer.py`, `executor.py`, `recovery.py`, `file_manager.py`, `env_manager.py`, `proxy.py`, `logs.py`, `api_router.py`).
- `backend/autohost/fastapi_app.py`: Production FastAPI ASGI app.
- `backend/autohost/standalone_app.py`: Zero-dependency stdlib HTTP + WebSocket + SSE server.
- `frontend/src/`: Next.js 15 App Router + TypeScript + Tailwind CSS + Framer Motion + Monaco Editor + xterm.js.
- `migrations/`: Idempotent SQL migrations applied automatically at startup.
- `tests/`: End-to-end integration & security test suite.

## Running Tests
```bash
python3 tests/test_autohost_e2e.py
```
