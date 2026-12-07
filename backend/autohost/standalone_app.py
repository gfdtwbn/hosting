"""Standalone zero-dependency HTTP + RFC6455 WebSocket + SSE + Reverse Proxy server.

Runs all AutoHost features using only Python 3.9+ standard library when FastAPI/Docker
are not installed locally, sharing 100% of core logic via api_router.py.
"""

from __future__ import annotations

import base64
import hashlib
import json
import queue
import re
import socketserver
import struct
import threading
import time
from email.parser import BytesParser
from email.policy import default as email_policy
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs, unquote, urlparse

from .api_router import dispatch_api
from .auth import get_user_by_token, require_project_access
from .db import db
from .local_ui import LOCAL_CONSOLE_HTML
from .logs import log_hub
from .proxy import forward_http_request, resolve_preview_target
from .recovery import recovery_manager

_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _ws_frame(text: str) -> bytes:
    payload = text.encode("utf-8")
    n = len(payload)
    if n < 126:
        header = struct.pack("!BB", 0x81, n)
    elif n < 65536:
        header = struct.pack("!BBH", 0x81, 126, n)
    else:
        header = struct.pack("!BBQ", 0x81, 127, n)
    return header + payload


def _parse_multipart(content_type: str, body: bytes) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Parse multipart/form-data without deprecated cgi module."""
    raw_msg = b"Content-Type: " + content_type.encode("latin-1") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    msg = BytesParser(policy=email_policy).parsebytes(raw_msg)
    files: List[Dict[str, Any]] = []
    fields: Dict[str, str] = {}
    rel_paths: List[str] = []

    if msg.is_multipart():
        for part in msg.iter_parts():
            name = part.get_param("name", header="content-disposition")
            filename = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if filename:
                files.append({"filename": filename, "content": payload})
            elif name == "rel_paths":
                rel_paths.append(payload.decode("utf-8", errors="replace"))
            elif name:
                fields[name] = payload.decode("utf-8", errors="replace")

    for i, f in enumerate(files):
        f["rel_path"] = rel_paths[i] if i < len(rel_paths) else f["filename"]
    return files, fields


class ThreadedHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class AutoHostRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle_one_request(self) -> None:
        try:
            super().handle_one_request()
        except (ConnectionResetError, BrokenPipeError):
            self.close_connection = True

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-AutoHost-Token")

    def _send_json(self, status: int, data: Any, extra_headers: Dict[str, str] = None) -> None:
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self._send_cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, status: int, raw: bytes, headers: Dict[str, str]) -> None:
        self.send_response(status)
        self._send_cors()
        for k, v in headers.items():
            if k.lower() in ("content-length", "server", "date"):
                continue
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_PUT(self) -> None:
        self._handle("PUT")

    def do_DELETE(self) -> None:
        self._handle("DELETE")

    def do_HEAD(self) -> None:
        self._handle("HEAD")

    def _handle(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = {k: v[-1] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
        headers = {k: v for k, v in self.headers.items()}

        # 1. WebSocket live log streaming
        if method == "GET" and path.startswith("/ws/logs/") and headers.get("Upgrade", "").lower() == "websocket":
            project_id = path[len("/ws/logs/"):].strip("/")
            self._handle_ws_logs(project_id, query, headers)
            return

        # 2. SSE live log streaming
        if method == "GET" and path == "/api/logs/stream":
            self._handle_sse_logs(query, headers)
            return

        # 3. Reverse proxy (subdomain, /preview/<slug>/..., or /site/<slug>/...)
        target = resolve_preview_target(path, headers.get("Host", ""), headers.get("Referer", ""))
        if target is not None:
            proj, upstream_path = target
            if proj["status"] != "running" or not proj.get("port"):
                self._send_json(503, {"error": f"Project '{proj['name']}' is currently {proj['status']}"})
                return
            length = int(self.headers.get("Content-Length", "0") or 0)
            body = self.rfile.read(length) if length > 0 else b""
            try:
                status, r_headers, r_body = forward_http_request(
                    int(proj["port"]),
                    method,
                    upstream_path,
                    parsed.query,
                    list(self.headers.items()),
                    body,
                    slug=proj["slug"],
                )
                self._send_bytes(status, r_body, dict(r_headers))
            except Exception as exc:
                self._send_json(502, {"error": f"Upstream preview unavailable: {exc}"})
            return

        if path.startswith("/preview/") or path.startswith("/site/"):
            self._send_json(404, {"error": "Hosted website not found"})
            return

        # 4. API Routes
        if path.startswith("/api/"):
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw_body = self.rfile.read(length) if length > 0 else b""
            ctype = self.headers.get("Content-Type", "")
            json_body: Dict[str, Any] = {}
            files: List[Dict[str, Any]] = []
            fields: Dict[str, str] = {}

            if "multipart/form-data" in ctype:
                files, fields = _parse_multipart(ctype, raw_body)
            elif raw_body and "application/json" in ctype:
                try:
                    json_body = json.loads(raw_body.decode("utf-8"))
                except Exception:
                    json_body = {}
            elif raw_body and ctype == "":
                try:
                    json_body = json.loads(raw_body.decode("utf-8"))
                except Exception:
                    pass

            resp = dispatch_api(
                method=method,
                path=path,
                query=query,
                headers=headers,
                json_body=json_body,
                uploaded_files=files,
                form_fields=fields,
                client_ip=self.client_address[0],
            )
            if resp.raw_bytes is not None:
                self._send_bytes(resp.status, resp.raw_bytes, resp.headers)
            else:
                self._send_json(resp.status, resp.body, resp.headers)
            return

        # 5. Built-in Local SaaS Console UI
        html_bytes = LOCAL_CONSOLE_HTML.encode("utf-8")
        self._send_bytes(200, html_bytes, {"Content-Type": "text/html; charset=utf-8"})

    def _handle_sse_logs(self, query: Dict[str, str], headers: Dict[str, str]) -> None:
        user = get_user_by_token(query.get("token") or headers.get("Authorization"))
        if not user:
            self._send_json(401, {"error": "Authentication required"})
            return
        pid = query.get("project_id") or None
        if pid:
            try:
                require_project_access(pid, user, allow_admin=True)
            except Exception as exc:
                self._send_json(403, {"error": str(exc)})
                return

        self.send_response(200)
        self._send_cors()
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        q = log_hub.subscribe(pid)
        try:
            for item in log_hub.query(project_id=pid, limit=100):
                self.wfile.write(f"data: {json.dumps(item)}\n\n".encode("utf-8"))
            self.wfile.flush()
            while True:
                try:
                    entry = q.get(timeout=5.0)
                    self.wfile.write(f"data: {json.dumps(entry)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                except queue.Empty:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
        except Exception:
            pass
        finally:
            log_hub.unsubscribe(q, pid)

    def _handle_ws_logs(self, project_id: str, query: Dict[str, str], headers: Dict[str, str]) -> None:
        user = get_user_by_token(query.get("token") or headers.get("Authorization"))
        if not user:
            self._send_json(401, {"error": "Unauthorized"})
            return
        try:
            require_project_access(project_id, user, allow_admin=True)
        except Exception:
            self._send_json(403, {"error": "Forbidden"})
            return

        ws_key = headers.get("Sec-WebSocket-Key", "")
        accept = base64.b64encode(hashlib.sha1((ws_key + _WS_GUID).encode("ascii")).digest()).decode("ascii")
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()

        q = log_hub.subscribe(project_id)
        try:
            for item in log_hub.query(project_id=project_id, limit=150):
                self.wfile.write(_ws_frame(json.dumps(item)))
            self.wfile.flush()
            while True:
                try:
                    entry = q.get(timeout=5.0)
                    self.wfile.write(_ws_frame(json.dumps(entry)))
                    self.wfile.flush()
                except queue.Empty:
                    # Send ping frame (0x89, 0x00)
                    self.wfile.write(b"\x89\x00")
                    self.wfile.flush()
        except Exception:
            pass
        finally:
            log_hub.unsubscribe(q, project_id)


def run_standalone(host: str = "0.0.0.0", port: int = 8000) -> None:
    db.run_migrations()
    recovery_manager.start()
    server = ThreadedHTTPServer((host, port), AutoHostRequestHandler)
    print(f"AutoHost running at http://{host}:{port} (engine={'docker' if False else 'sandbox/local'})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        recovery_manager.stop()
        server.server_close()
        db.close()
