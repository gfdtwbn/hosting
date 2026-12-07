"""Production FastAPI ASGI entrypoint with WebSockets, SSE, reverse proxy, and Recovery Manager."""

from __future__ import annotations

import asyncio
import json
import queue
from contextlib import asynccontextmanager
from typing import Any, Dict, List

from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .api_router import dispatch_api
from .auth import get_user_by_token, require_project_access
from .db import db
from .logs import log_hub
from .proxy import forward_http_request, resolve_preview_target
from .recovery import recovery_manager


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.run_migrations()
    recovery_manager.start()
    try:
        yield
    finally:
        recovery_manager.stop()
        db.close()


app = FastAPI(title="AutoHost API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/logs/stream")
async def sse_log_stream(request: Request, project_id: str = "", token: str = ""):
    user = get_user_by_token(token or request.headers.get("authorization"))
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    if project_id:
        require_project_access(project_id, user, allow_admin=True)

    q = log_hub.subscribe(project_id or None)

    async def event_gen():
        try:
            history = log_hub.query(project_id=project_id or None, limit=100)
            for item in history:
                yield f"data: {json.dumps(item)}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    entry = q.get_nowait()
                    yield f"data: {json.dumps(entry)}\n\n"
                except queue.Empty:
                    yield ": keepalive\n\n"
                    await asyncio.sleep(0.4)
        finally:
            log_hub.unsubscribe(q, project_id or None)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.websocket("/ws/logs/{project_id}")
async def ws_log_stream(websocket: WebSocket, project_id: str):
    token = websocket.query_params.get("token", "")
    user = get_user_by_token(token)
    if not user:
        await websocket.close(code=4401)
        return
    try:
        require_project_access(project_id, user, allow_admin=True)
    except Exception:
        await websocket.close(code=4403)
        return

    await websocket.accept()
    q = log_hub.subscribe(project_id)
    try:
        for item in log_hub.query(project_id=project_id, limit=150):
            await websocket.send_text(json.dumps(item))
        while True:
            try:
                entry = q.get_nowait()
                await websocket.send_text(json.dumps(entry))
            except queue.Empty:
                await asyncio.sleep(0.25)
    except WebSocketDisconnect:
        pass
    finally:
        log_hub.unsubscribe(q, project_id)


@app.api_route("/preview/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
@app.api_route("/site/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def preview_proxy(request: Request, full_path: str):
    target = resolve_preview_target(request.url.path, request.headers.get("host", ""))
    if not target:
        return JSONResponse({"error": "Preview project not found"}, status_code=404)
    proj, upstream_path = target
    if proj["status"] != "running" or not proj.get("port"):
        return JSONResponse({"error": f"Project '{proj['name']}' is currently {proj['status']}"}, status_code=503)
    body = await request.body()
    status, resp_headers, resp_body = forward_http_request(
        int(proj["port"]),
        request.method,
        upstream_path,
        request.url.query,
        list(request.headers.items()),
        body,
        slug=proj["slug"],
    )
    return Response(content=resp_body, status_code=status, headers=dict(resp_headers))


@app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def catch_all_api(request: Request):
    ctype = request.headers.get("content-type", "")
    json_body: Dict[str, Any] = {}
    uploaded_files: List[Dict[str, Any]] = []
    form_fields: Dict[str, str] = {}

    if "multipart/form-data" in ctype:
        form = await request.form()
        rel_paths = form.getlist("rel_paths") if hasattr(form, "getlist") else []
        idx = 0
        for key, val in form.multi_items():
            if hasattr(val, "read"):
                content = await val.read()
                rel = str(rel_paths[idx]) if idx < len(rel_paths) else val.filename
                uploaded_files.append({"filename": val.filename, "rel_path": rel, "content": content})
                idx += 1
            elif key != "rel_paths":
                form_fields[key] = str(val)
    elif "application/json" in ctype:
        try:
            json_body = await request.json()
        except Exception:
            json_body = {}

    resp = dispatch_api(
        method=request.method,
        path=request.url.path,
        query=dict(request.query_params),
        headers=dict(request.headers),
        json_body=json_body,
        uploaded_files=uploaded_files,
        form_fields=form_fields,
        client_ip=request.client.host if request.client else "127.0.0.1",
    )
    if resp.raw_bytes is not None:
        return Response(content=resp.raw_bytes, status_code=resp.status, headers=resp.headers)
    return JSONResponse(content=resp.body, status_code=resp.status, headers=resp.headers)
