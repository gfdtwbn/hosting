"""Secure Project File Manager with directory traversal protection."""

from __future__ import annotations

import io
import mimetypes
import os
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from .security import SecurityError, safe_join

_SKIP = {".git", "__pycache__", "node_modules", ".venv", "venv"}


def build_file_tree(project_dir: Path, max_entries: int = 2000) -> List[Dict[str, Any]]:
    root_resolved = project_dir.resolve()
    nodes: List[Dict[str, Any]] = []
    count = 0

    def _walk(cur: Path) -> List[Dict[str, Any]]:
        nonlocal count
        items: List[Dict[str, Any]] = []
        try:
            entries = sorted(cur.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return items
        for entry in entries:
            if entry.name in _SKIP:
                continue
            count += 1
            if count > max_entries:
                break
            rel = str(entry.relative_to(root_resolved))
            st = entry.stat()
            if entry.is_dir():
                items.append({
                    "name": entry.name,
                    "path": rel,
                    "type": "directory",
                    "size": 0,
                    "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                    "children": _walk(entry),
                })
            else:
                mime, _ = mimetypes.guess_type(entry.name)
                items.append({
                    "name": entry.name,
                    "path": rel,
                    "type": "file",
                    "size": st.st_size,
                    "extension": entry.suffix.lower(),
                    "mime": mime or "text/plain",
                    "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                })
        return items

    nodes = _walk(root_resolved)
    return nodes


def read_project_file(project_dir: Path, rel_path: str) -> Dict[str, Any]:
    target = safe_join(project_dir, rel_path)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {rel_path}")
    st = target.stat()
    if st.st_size > 2 * 1024 * 1024:
        raise ValueError("File exceeds 2MB editor limit")
    raw = target.read_bytes()
    if b"\x00" in raw[:1024]:
        raise ValueError("Binary files cannot be opened in text editor")
    mime, _ = mimetypes.guess_type(target.name)
    return {
        "path": rel_path,
        "name": target.name,
        "size": st.st_size,
        "mime": mime or "text/plain",
        "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
        "content": raw.decode("utf-8", errors="replace"),
    }


def write_project_file(project_dir: Path, rel_path: str, content: str) -> Dict[str, Any]:
    target = safe_join(project_dir, rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    st = target.stat()
    return {"path": rel_path, "size": st.st_size}


def create_project_folder(project_dir: Path, rel_path: str) -> Dict[str, Any]:
    target = safe_join(project_dir, rel_path)
    target.mkdir(parents=True, exist_ok=True)
    return {"path": rel_path, "type": "directory"}


def rename_project_path(project_dir: Path, old_rel: str, new_rel: str) -> Dict[str, Any]:
    src = safe_join(project_dir, old_rel)
    dst = safe_join(project_dir, new_rel)
    if not src.exists():
        raise FileNotFoundError(f"Path not found: {old_rel}")
    if dst.exists():
        raise FileExistsError(f"Target already exists: {new_rel}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dst)
    return {"old_path": old_rel, "new_path": new_rel}


def delete_project_path(project_dir: Path, rel_path: str) -> None:
    target = safe_join(project_dir, rel_path)
    if target.resolve() == project_dir.resolve():
        raise SecurityError("Cannot delete project root directory")
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {rel_path}")
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()


def search_project_files(project_dir: Path, query: str) -> List[Dict[str, Any]]:
    q = query.strip().lower()
    if not q:
        return []
    matches: List[Dict[str, Any]] = []
    root_resolved = project_dir.resolve()
    for root, dirs, files in os.walk(root_resolved):
        dirs[:] = [d for d in dirs if d not in _SKIP]
        for fn in files:
            fp = Path(root) / fn
            rel = str(fp.relative_to(root_resolved))
            if q in rel.lower():
                matches.append({"path": rel, "match_type": "filename", "line": None})
                continue
            try:
                if fp.stat().st_size <= 256 * 1024:
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    for idx, line in enumerate(txt.splitlines(), 1):
                        if q in line.lower():
                            matches.append({"path": rel, "match_type": "content", "line": idx, "snippet": line.strip()[:140]})
                            break
            except OSError:
                pass
            if len(matches) >= 50:
                return matches
    return matches


def build_project_zip_bytes(project_dir: Path) -> bytes:
    buf = io.BytesIO()
    root_resolved = project_dir.resolve()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(root_resolved):
            dirs[:] = [d for d in dirs if d not in _SKIP]
            for fn in files:
                fp = Path(root) / fn
                zf.write(fp, str(fp.relative_to(root_resolved)))
    return buf.getvalue()
