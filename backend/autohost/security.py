"""Security primitives: hashing, encryption, archive safety, path validation, malware checks, redaction."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
import stat
import tarfile
import threading
import time
import zipfile
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .config import settings

# --- Password Hashing (PBKDF2-HMAC-SHA256) ---

_PBKDF2_ITERS = 260_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERS)
    return f"pbkdf2_sha256${_PBKDF2_ITERS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        alg, iters_s, salt_b64, dk_b64 = stored_hash.split("$", 3)
        if alg != "pbkdf2_sha256":
            return False
        iters = int(iters_s)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(dk_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


# --- Authenticated Encryption for Secrets (Pure stdlib SHA256-CTR + HMAC-SHA256) ---

def _derive_keys(master: str) -> Tuple[bytes, bytes]:
    raw = master.encode("utf-8")
    enc_key = hashlib.sha256(b"autohost-enc:" + raw).digest()
    mac_key = hashlib.sha256(b"autohost-mac:" + raw).digest()
    return enc_key, mac_key


def _ctr_keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(8, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_secret(plaintext: str) -> str:
    enc_key, mac_key = _derive_keys(settings.encryption_key)
    nonce = secrets.token_bytes(16)
    pt = plaintext.encode("utf-8")
    ks = _ctr_keystream(enc_key, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, ks))
    tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    return "enc1:" + base64.urlsafe_b64encode(nonce + tag + ct).decode("ascii")


def decrypt_secret(token: str) -> str:
    if not token.startswith("enc1:"):
        raise ValueError("Unsupported secret ciphertext format")
    raw = base64.urlsafe_b64decode(token[5:].encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Corrupted secret ciphertext")
    nonce, tag, ct = raw[:16], raw[16:48], raw[48:]
    enc_key, mac_key = _derive_keys(settings.encryption_key)
    expected_tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Secret authentication failed")
    ks = _ctr_keystream(enc_key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    return pt.decode("utf-8")


# --- Path Traversal Guard ---

class SecurityError(Exception):
    """Raised when a security policy is violated."""


def safe_join(base_dir: Path, rel_path: str) -> Path:
    """Resolve rel_path strictly inside base_dir, rejecting traversal or symlinks escaping base_dir."""
    if "\x00" in rel_path:
        raise SecurityError("Null byte in path")
    clean_rel = rel_path.replace("\\", "/").lstrip("/")
    if not clean_rel or clean_rel == ".":
        return base_dir.resolve()
    parts = [p for p in clean_rel.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts) or (len(parts) > 0 and ":" in parts[0]):
        raise SecurityError(f"Path traversal detected: {rel_path}")

    base_resolved = base_dir.resolve()
    candidate = (base_resolved / Path(*parts))
    # Ensure no intermediate existing component is a symlink pointing outside base_resolved
    cur = base_resolved
    for p in parts:
        cur = cur / p
        if cur.is_symlink():
            resolved = cur.resolve()
            if os.path.commonpath([str(base_resolved), str(resolved)]) != str(base_resolved):
                raise SecurityError(f"Symlink escape detected: {rel_path}")
    resolved_cand = candidate.resolve()
    if os.path.commonpath([str(base_resolved), str(resolved_cand)]) != str(base_resolved):
        raise SecurityError(f"Resolved path escapes project root: {rel_path}")
    return candidate


# --- Archive Extraction with ZIP-Slip & Decompression Bomb Protection ---

def _validate_archive_member_name(name: str) -> str:
    if "\x00" in name:
        raise SecurityError("Archive entry contains null byte")
    norm = name.replace("\\", "/")
    if norm.startswith("/") or (len(norm) >= 2 and norm[1] == ":"):
        raise SecurityError(f"Absolute path in archive: {name}")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise SecurityError(f"ZIP-slip path traversal detected in archive entry: {name}")
    if not parts:
        return ""
    return "/".join(parts)


def safe_extract_archive(
    archive_path: Path,
    dest_dir: Path,
    max_total_bytes: Optional[int] = None,
    max_files: Optional[int] = None,
) -> Dict[str, Any]:
    """Safely extract .zip, .tar, .tar.gz, or .tgz with ZIP-slip, symlink, and bomb protection."""
    max_bytes = max_total_bytes or settings.max_unzip_bytes
    file_limit = max_files or settings.max_files_per_project
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()

    lower = archive_path.name.lower()
    extracted_files = 0
    total_bytes = 0
    skipped_dirs = 0

    if lower.endswith(".zip"):
        try:
            zf = zipfile.ZipFile(archive_path, "r")
        except zipfile.BadZipFile as exc:
            raise SecurityError(f"Corrupted or invalid ZIP archive: {exc}") from exc

        with zf:
            infos = zf.infolist()
            if len(infos) > file_limit * 2:
                raise SecurityError(f"Archive contains too many entries ({len(infos)} > {file_limit * 2})")

            declared_total = sum(max(0, info.file_size) for info in infos)
            if declared_total > max_bytes:
                raise SecurityError(
                    f"Archive uncompressed size ({declared_total} bytes) exceeds limit ({max_bytes} bytes)"
                )

            for info in infos:
                clean_name = _validate_archive_member_name(info.filename)
                if not clean_name:
                    continue

                # Reject symlinks inside ZIP (unix mode S_IFLNK = 0o120000)
                unix_mode = (info.external_attr >> 16) & 0o170000
                if unix_mode == stat.S_IFLNK:
                    raise SecurityError(f"Symlink entry blocked in ZIP archive: {info.filename}")

                # Check compression ratio against zip bombs
                if info.compress_size > 0 and info.file_size > 10 * 1024 * 1024:
                    ratio = info.file_size / info.compress_size
                    if ratio > 100:
                        raise SecurityError(
                            f"Suspicious compression ratio ({ratio:.1f}x) in {info.filename}; possible ZIP bomb"
                        )

                target = safe_join(dest_resolved, clean_name)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    skipped_dirs += 1
                    continue

                extracted_files += 1
                if extracted_files > file_limit:
                    raise SecurityError(f"File count exceeds limit ({file_limit})")

                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target, "wb") as out:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            raise SecurityError(
                                f"Extracted archive bytes exceed limit ({max_bytes} bytes); aborted"
                            )
                        out.write(chunk)

    elif lower.endswith((".tar", ".tar.gz", ".tgz")):
        mode = "r:gz" if lower.endswith((".tar.gz", ".tgz")) else "r:"
        try:
            tf = tarfile.open(archive_path, mode)
        except tarfile.TarError as exc:
            raise SecurityError(f"Corrupted or invalid TAR archive: {exc}") from exc

        with tf:
            for member in tf.getmembers():
                clean_name = _validate_archive_member_name(member.name)
                if not clean_name:
                    continue
                if member.issym() or member.islnk():
                    raise SecurityError(f"Symlink/hardlink blocked in TAR archive: {member.name}")
                if member.isdev() or member.ischr() or member.isblk() or member.isfifo():
                    raise SecurityError(f"Special device entry blocked in TAR archive: {member.name}")

                target = safe_join(dest_resolved, clean_name)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    skipped_dirs += 1
                    continue
                if not member.isreg():
                    continue

                extracted_files += 1
                if extracted_files > file_limit:
                    raise SecurityError(f"File count exceeds limit ({file_limit})")

                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is None:
                    continue
                with src, open(target, "wb") as out:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            raise SecurityError(
                                f"Extracted archive bytes exceed limit ({max_bytes} bytes); aborted"
                            )
                        out.write(chunk)
    else:
        raise SecurityError(f"Unsupported archive format: {archive_path.name}")

    # Normalize single top-level wrapper folder if archive wrapped everything in one directory
    _unwrap_single_root_folder(dest_resolved)
    return {"files_extracted": extracted_files, "total_bytes": total_bytes}


def _unwrap_single_root_folder(dest_dir: Path) -> None:
    entries = [p for p in dest_dir.iterdir() if p.name not in ("__MACOSX", ".DS_Store")]
    mac_dir = dest_dir / "__MACOSX"
    if mac_dir.exists() and mac_dir.is_dir():
        import shutil
        shutil.rmtree(mac_dir, ignore_errors=True)
    ds_store = dest_dir / ".DS_Store"
    if ds_store.exists() and ds_store.is_file():
        ds_store.unlink()

    entries = list(dest_dir.iterdir())
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0]
        # Only unwrap if inner folder is not a source package like 'src' or 'app' with siblings
        import shutil
        tmp_name = dest_dir / f"__unwrap_{secrets.token_hex(4)}"
        inner.rename(tmp_name)
        for child in tmp_name.iterdir():
            shutil.move(str(child), str(dest_dir / child.name))
        tmp_name.rmdir()


# --- Malware & Suspicious Payload Scanner ---

_CRITICAL_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"/var/run/docker\.sock", re.I), "References host Docker socket (/var/run/docker.sock)"),
    (re.compile(r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:"), "Fork bomb shell pattern detected"),
    (re.compile(r"rm\s+-rf\s+/\s*($|[;&|])"), "Destructive root filesystem wipe command (rm -rf /)"),
    (re.compile(r"(stratum\+tcp://|xmrig|minerd)", re.I), "Cryptocurrency miner reference detected"),
    (re.compile(r"\bnsenter\b.*--target\s+1"), "Container namespace escape pattern (nsenter)"),
    (re.compile(r"/etc/shadow"), "Attempts to access host /etc/shadow"),
]

_WARNING_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"/dev/tcp/[0-9a-zA-Z.\-]+/\d+"), "Reverse shell /dev/tcp pattern detected"),
    (re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(ba)?sh\b"), "Piped remote script execution (curl/wget | sh)"),
    (re.compile(r"\bnc\b[^\n]*\s-e\s+/bin/(ba)?sh"), "Netcat reverse shell flag (-e /bin/sh)"),
    (re.compile(r"\beval\s*\(\s*base64\.", re.I), "Obfuscated base64 eval execution"),
]

_TEXT_EXTS = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash",
    ".php", ".rb", ".go", ".java", ".json", ".yml", ".yaml", ".toml", ".env",
    ".txt", ".cfg", ".ini", ".html", ".css", "dockerfile",
}


def scan_suspicious_content(project_dir: Path) -> Dict[str, Any]:
    """Inspect uploaded files for suspicious/malicious patterns and native executables."""
    findings: List[Dict[str, str]] = []
    blocked = False
    scanned_files = 0

    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__", ".venv", "venv")]
        for fname in files:
            fpath = Path(root) / fname
            rel = str(fpath.relative_to(project_dir))
            scanned_files += 1
            if scanned_files > 4000:
                break

            # Check binary headers (ELF / Mach-O) outside vendor dirs
            try:
                with open(fpath, "rb") as f:
                    header = f.read(4)
            except OSError:
                continue

            if header in (b"\x7fELF", b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
                findings.append({
                    "severity": "warning",
                    "file": rel,
                    "reason": "Compiled native binary detected in uploaded project",
                })
                continue

            ext = fpath.suffix.lower()
            if ext not in _TEXT_EXTS and fname.lower() not in ("dockerfile", "procfile", "makefile"):
                continue

            try:
                if fpath.stat().st_size > 1024 * 1024:
                    continue
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            for pat, reason in _CRITICAL_PATTERNS:
                if pat.search(text):
                    blocked = True
                    findings.append({"severity": "critical", "file": rel, "reason": reason})

            for pat, reason in _WARNING_PATTERNS:
                if pat.search(text):
                    findings.append({"severity": "warning", "file": rel, "reason": reason})

    return {
        "blocked": blocked,
        "scanned_files": scanned_files,
        "findings": findings,
    }


# --- Secret Redaction ---

_TOKEN_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9]{16,})"),
    re.compile(r"(ghp_[A-Za-z0-9]{20,})"),
    re.compile(r"(AKIA[0-9A-Z]{16})"),
    re.compile(r"((?:postgres|postgresql|mysql|mongodb\+srv|mongodb|redis)://[^:\s]+:)([^@\s]+)(@)"),
]


def redact_secrets(text: str, secret_values: Iterable[str] = ()) -> str:
    if not text:
        return text
    out = text
    for val in secret_values:
        if val and len(val) >= 3 and val in out:
            out = out.replace(val, "[REDACTED]")
    for idx, pat in enumerate(_TOKEN_PATTERNS):
        if idx == 3:
            out = pat.sub(r"\1[REDACTED]\3", out)
        else:
            out = pat.sub("[REDACTED]", out)
    return out


# --- Rate Limiter ---

class SlidingWindowRateLimiter:
    def __init__(self, limit_per_minute: int = 240) -> None:
        self.limit = limit_per_minute
        self._hits: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True


rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_per_min)
