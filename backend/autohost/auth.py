"""Authentication, session management, and access control."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from .db import db, utc_now
from .security import hash_password, verify_password


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.status_code = status_code


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def register_user(email: str, username: str, password: str, role: str = "user") -> Dict[str, Any]:
    clean_user = username.strip()
    clean_email = email.strip().lower()
    if not clean_user and clean_email and "@" in clean_email:
        clean_user = clean_email.split("@", 1)[0].strip()
    if len(clean_user) < 2:
        raise AuthError("User ID / username must be at least 2 characters", 400)
    if not clean_email:
        clean_email = f"{clean_user.lower()}@autohost.local"
    elif "@" not in clean_email:
        raise AuthError("Valid email address is required (or leave blank to auto-assign)", 400)
    if len(password) < 4:
        raise AuthError("Password must be at least 4 characters", 400)
    clean_role = role if role in ("user", "admin") else "user"

    existing = db.fetch_one(
        "SELECT id FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?",
        (clean_email, clean_user.lower()),
    )
    if existing:
        raise AuthError("An account with that User ID or email already exists", 409)

    user_id = "usr_" + uuid.uuid4().hex[:12]
    now = utc_now()
    db.execute(
        "INSERT INTO users (id, email, username, password_hash, role, is_active, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, clean_email, clean_user, hash_password(password), clean_role, True, now),
    )
    return {
        "id": user_id,
        "email": clean_email,
        "username": clean_user,
        "role": clean_role,
        "is_active": True,
        "created_at": now,
    }


def login_user(
    email: str,
    password: str,
    ip_address: str = "",
    user_agent: str = "",
) -> Dict[str, Any]:
    clean_ident = email.strip().lower()
    user = db.fetch_one(
        "SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?",
        (clean_ident, clean_ident),
    )
    if not user or not verify_password(password, user["password_hash"]):
        raise AuthError("Invalid email or password", 401)
    if not user.get("is_active", True):
        raise AuthError("Account is disabled", 403)

    token = "ah_" + secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    sess_id = "ses_" + uuid.uuid4().hex[:12]
    now = utc_now()
    expires = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

    db.execute(
        "INSERT INTO sessions (id, user_id, token_hash, expires_at, created_at, ip_address, user_agent) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (sess_id, user["id"], token_hash, expires, now, ip_address, user_agent[:250]),
    )
    db.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now, user["id"]))

    return {
        "token": token,
        "expires_at": expires,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "username": user["username"],
            "role": user["role"],
        },
    }


def get_user_by_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    clean = token.strip()
    if clean.lower().startswith("bearer "):
        clean = clean[7:].strip()
    if not clean:
        return None
    row = db.fetch_one(
        "SELECT s.id AS session_id, s.expires_at, u.id, u.email, u.username, u.role, u.is_active "
        "FROM sessions s JOIN users u ON s.user_id = u.id "
        "WHERE s.token_hash = ?",
        (_hash_token(clean),),
    )
    if not row:
        return None
    if not row.get("is_active", True):
        return None
    try:
        exp = datetime.fromisoformat(row["expires_at"])
        if exp < datetime.now(timezone.utc):
            db.execute("DELETE FROM sessions WHERE id = ?", (row["session_id"],))
            return None
    except Exception:
        return None
    return {
        "id": row["id"],
        "email": row["email"],
        "username": row["username"],
        "role": row["role"],
        "session_id": row["session_id"],
    }


def logout_token(token: str) -> None:
    clean = token.strip()
    if clean.lower().startswith("bearer "):
        clean = clean[7:].strip()
    if clean:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(clean),))


def require_project_access(project_id: str, user: Dict[str, Any], allow_admin: bool = False) -> Dict[str, Any]:
    proj = db.fetch_one("SELECT * FROM projects WHERE id = ?", (project_id,))
    if not proj:
        raise AuthError("Project not found", 404)
    if proj["user_id"] != user["id"] and not (allow_admin and user.get("role") == "admin"):
        raise AuthError("Access denied to this project", 403)
    return proj
