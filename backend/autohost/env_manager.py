"""Encrypted environment variable management and .env parsing."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .db import db, utc_now
from .security import decrypt_secret, encrypt_secret

_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def list_env_vars(project_id: str, reveal_non_secrets: bool = True) -> List[Dict[str, Any]]:
    rows = db.fetch_all(
        "SELECT id, key, encrypted_value, is_secret, required, created_at, updated_at "
        "FROM env_vars WHERE project_id = ? ORDER BY key ASC",
        (project_id,),
    )
    result = []
    for r in rows:
        is_secret = bool(r["is_secret"])
        val_display = "••••••••"
        if not is_secret and reveal_non_secrets:
            try:
                val_display = decrypt_secret(r["encrypted_value"])
            except Exception:
                val_display = ""
        result.append({
            "id": r["id"],
            "key": r["key"],
            "value": val_display,
            "is_secret": is_secret,
            "required": bool(r["required"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        })
    return result


def upsert_env_var(
    project_id: str,
    key: str,
    value: str,
    is_secret: bool = True,
    required: bool = False,
) -> Dict[str, Any]:
    clean_key = key.strip()
    if not _ENV_KEY_RE.match(clean_key):
        raise ValueError(f"Invalid environment variable name: {clean_key}")

    enc = encrypt_secret(value)
    now = utc_now()
    existing = db.fetch_one(
        "SELECT id FROM env_vars WHERE project_id = ? AND key = ?",
        (project_id, clean_key),
    )
    if existing:
        db.execute(
            "UPDATE env_vars SET encrypted_value = ?, is_secret = ?, required = ?, updated_at = ? "
            "WHERE id = ?",
            (enc, is_secret, required, now, existing["id"]),
        )
        var_id = existing["id"]
    else:
        var_id = "env_" + uuid.uuid4().hex[:12]
        db.execute(
            "INSERT INTO env_vars (id, project_id, key, encrypted_value, is_secret, required, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (var_id, project_id, clean_key, enc, is_secret, required, now, now),
        )
    return {
        "id": var_id,
        "key": clean_key,
        "value": "••••••••" if is_secret else value,
        "is_secret": is_secret,
        "required": required,
        "updated_at": now,
    }


def delete_env_var(project_id: str, key: str) -> bool:
    count = db.execute(
        "DELETE FROM env_vars WHERE project_id = ? AND key = ?",
        (project_id, key.strip()),
    )
    return count > 0


def get_decrypted_env_dict(project_id: str) -> Tuple[Dict[str, str], List[str]]:
    """Return (env_dict, secret_values_for_redaction) for runtime injection only."""
    rows = db.fetch_all(
        "SELECT key, encrypted_value, is_secret FROM env_vars WHERE project_id = ?",
        (project_id,),
    )
    env_map: Dict[str, str] = {}
    secrets_list: List[str] = []
    for r in rows:
        try:
            val = decrypt_secret(r["encrypted_value"])
        except Exception:
            continue
        env_map[r["key"]] = val
        if r["is_secret"] and val:
            secrets_list.append(val)
    return env_map, secrets_list


def validate_required_env(project_id: str, required_keys: List[str]) -> List[str]:
    existing = {
        r["key"]
        for r in db.fetch_all("SELECT key FROM env_vars WHERE project_id = ?", (project_id,))
    }
    return [k for k in required_keys if k not in existing]


def parse_dotenv_file(dotenv_path: Path) -> Dict[str, str]:
    parsed: Dict[str, str] = {}
    if not dotenv_path.is_file():
        return parsed
    for line in dotenv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[7:].strip()
        v = v.strip().strip('"').strip("'")
        if _ENV_KEY_RE.match(k):
            parsed[k] = v
    return parsed


def import_dotenv_into_project(project_id: str, dotenv_path: Path) -> int:
    parsed = parse_dotenv_file(dotenv_path)
    count = 0
    for k, v in parsed.items():
        # Never expose uploaded .env secrets in responses
        upsert_env_var(project_id, k, v, is_secret=True, required=False)
        count += 1
    return count
