"""Reverse proxy forwarding `/preview/<slug>/...` and subdomain requests to running project ports."""

from __future__ import annotations

import http.client
import re
from typing import Dict, List, Optional, Tuple

from .config import settings
from .db import db

_HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "host",
}
_IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def resolve_preview_target(path: str, host_header: str = "", referer_header: str = "") -> Optional[Tuple[Dict, str]]:
    """Resolve (project_row, upstream_path) from /preview/<slug>/..., /site/<slug>/..., Host subdomain, or asset Referer."""
    for prefix in ("/preview/", "/site/"):
        if path.startswith(prefix):
            rest = path[len(prefix):]
            parts = rest.split("/", 1)
            slug = parts[0].strip().lower()
            upstream_path = "/" + parts[1] if len(parts) > 1 else "/"
            if not slug:
                return None
            proj = db.fetch_one("SELECT * FROM projects WHERE LOWER(slug) = ?", (slug,))
            if not proj:
                return None
            return proj, upstream_path

    # Support root-relative static/Next.js/SPA assets (e.g. /_next/..., /css/..., /style.css) when loaded via /site/<slug>/ or /preview/<slug>/
    if referer_header and not path.startswith("/api/") and not path.startswith("/ws/"):
        m_ref = re.search(r"/(?:site|preview)/([a-z0-9-]+)(?:/|$)", referer_header, re.I)
        if m_ref:
            static_prefix = (
                "/_next/", "/static/", "/assets/", "/css/", "/js/", "/images/", "/img/",
                "/fonts/", "/media/", "/build/", "/dist/",
            )
            static_ext = (
                ".css", ".js", ".mjs", ".map", ".json", ".png", ".jpg", ".jpeg", ".gif",
                ".svg", ".webp", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".webm",
            )
            low_path = path.lower()
            if path.startswith(static_prefix) or path in ("/favicon.ico", "/manifest.json", "/robots.txt") or low_path.endswith(static_ext):
                proj = db.fetch_one("SELECT * FROM projects WHERE LOWER(slug) = ?", (m_ref.group(1).lower(),))
                if proj:
                    return proj, path

    host = host_header.split(":", 1)[0].strip().lower()
    if not host or host == "localhost" or _IP_RE.match(host) or host.endswith(".trycloudflare.com"):
        return None

    # 1. Exact custom domain match (e.g. hosting.myurl or custom.domain.com)
    proj = db.fetch_one("SELECT * FROM projects WHERE custom_domain != '' AND LOWER(custom_domain) = ?", (host,))
    if proj:
        return proj, path or "/"

    # 2. Subdomain match (e.g. hosting.autohost.local, hosting.localhost, hosting.myurl)
    domain = settings.domain.lower()
    if host.endswith("." + domain) and len(host) > len(domain) + 1:
        sub = host[: -(len(domain) + 1)]
        proj = db.fetch_one("SELECT * FROM projects WHERE LOWER(slug) = ?", (sub,))
        if proj:
            return proj, path or "/"
    elif "." in host:
        first_label = host.split(".", 1)[0]
        if first_label not in ("www", "api", "admin"):
            proj = db.fetch_one("SELECT * FROM projects WHERE LOWER(slug) = ?", (first_label,))
            if proj:
                return proj, path or "/"
    return None


def forward_http_request(
    port: int,
    method: str,
    upstream_path: str,
    query_string: str,
    headers: List[Tuple[str, str]],
    body: bytes,
    slug: str = "",
) -> Tuple[int, List[Tuple[str, str]], bytes]:
    target_path = upstream_path + (f"?{query_string}" if query_string else "")
    fwd_headers = {
        k: v for k, v in headers
        if k.lower() not in _HOP_BY_HOP
    }
    fwd_headers["X-Forwarded-Proto"] = settings.public_scheme
    if slug:
        fwd_headers["X-Forwarded-Prefix"] = f"/preview/{slug}"

    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        conn.request(method, target_path, body=body if body else None, headers=fwd_headers)
        resp = conn.getresponse()
        resp_body = resp.read()
        resp_headers = [
            (k, v) for k, v in resp.getheaders()
            if k.lower() not in (
                "transfer-encoding", "connection", "keep-alive",
                "x-frame-options", "content-length", "server", "date",
            )
        ]
        # Allow embedding in AutoHost preview iframe safely
        resp_headers.append(("X-AutoHost-Proxied", "1"))
        return resp.status, resp_headers, resp_body
    finally:
        conn.close()
