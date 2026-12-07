# Security Architecture

AutoHost executes untrusted uploaded user code and enforces defense-in-depth controls:

1. **Container & Process Isolation**:
   - Docker mode runs user apps with `--cap-drop=ALL`, `--security-opt=no-new-privileges:true`, `--read-only` root filesystem, bounded `/tmp`, non-root UID `10001:10001`, `--cpus`, `--memory`, `--pids-limit`, and isolated bridge network.
   - `/var/run/docker.sock` is NEVER mounted into user containers.
   - Local sandbox mode strips all `AUTOHOST_*`, `DATABASE_URL`, and `REDIS_URL` host variables and applies POSIX `resource.setrlimit` caps.
2. **Archive & Path Protections**:
   - `safe_extract_archive` validates every ZIP/TAR entry against path traversal (`..`, absolute paths, drive letters), blocks symlinks/hardlinks/device files, enforces uncompressed byte & file count caps, and rejects suspicious compression ratios (>100:1 over 10MB).
   - `safe_join` verifies resolved paths remain strictly inside the project root.
3. **Static Security Scanner**:
   - Blocks uploads containing Docker socket probes, destructive root wipes, fork bombs, namespace escapes, or crypto miners before installation/execution.
4. **Secret Encryption & Log Redaction**:
   - Environment variable secrets are encrypted at rest (`enc1:` authenticated SHA256-CTR + HMAC-SHA256) and never returned in API responses or logs.
   - `log_hub` redacts known secret values and common token prefixes (`sk-`, `ghp_`, `AKIA`, DB URIs) before persistence and streaming.
5. **Authentication & Tenant Isolation**:
   - Passwords hashed with PBKDF2-HMAC-SHA256 (260,000 iterations).
   - Every project, file, log, deployment, and env var route checks `project.user_id == current_user.id`.
