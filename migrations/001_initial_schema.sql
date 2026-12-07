-- 001_initial_schema.sql
-- Core schema for AutoHost platform (PostgreSQL)

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user', -- 'user' | 'admin'
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TEXT NOT NULL,
    last_login_at TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT UNIQUE NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    ip_address TEXT,
    user_agent TEXT
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT DEFAULT '',
    project_dir TEXT NOT NULL,
    runtime TEXT DEFAULT 'unknown',
    framework TEXT DEFAULT 'unknown',
    runtime_version TEXT DEFAULT '',
    entry_point TEXT DEFAULT '',
    working_subdir TEXT DEFAULT '',
    install_command TEXT DEFAULT '',
    build_command TEXT DEFAULT '',
    start_command TEXT DEFAULT '',
    port INTEGER,
    custom_domain TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'created', -- created, scanning, ready, installing, building, running, stopped, failed, crashed, recovering
    desired_state TEXT NOT NULL DEFAULT 'stopped', -- running, stopped
    restart_policy TEXT NOT NULL DEFAULT 'unless-stopped', -- always, on-failure, unless-stopped, never
    auto_restart BOOLEAN NOT NULL DEFAULT TRUE,
    manually_stopped BOOLEAN NOT NULL DEFAULT FALSE,
    container_id TEXT DEFAULT '',
    pid INTEGER,
    preview_url TEXT DEFAULT '',
    storage_bytes BIGINT NOT NULL DEFAULT 0,
    restart_count INTEGER NOT NULL DEFAULT 0,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    last_restart_at TEXT,
    last_started_at TEXT,
    last_deployed_at TEXT,
    active_deployment_id TEXT,
    analysis_json TEXT DEFAULT '{}',
    health_status TEXT DEFAULT 'unknown',
    cpu_percent REAL DEFAULT 0.0,
    memory_mb REAL DEFAULT 0.0,
    exit_code INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_slug ON projects(slug);

CREATE TABLE IF NOT EXISTS project_files (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    rel_path TEXT NOT NULL,
    size_bytes BIGINT NOT NULL DEFAULT 0,
    sha256 TEXT NOT NULL,
    file_type TEXT NOT NULL DEFAULT 'file',
    updated_at TEXT NOT NULL,
    UNIQUE(project_id, rel_path)
);

CREATE INDEX IF NOT EXISTS idx_project_files_project ON project_files(project_id);

CREATE TABLE IF NOT EXISTS deployments (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    version INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'pending', -- pending, scanning, installing, building, starting, running, stopped, failed, rolled_back
    trigger_type TEXT NOT NULL DEFAULT 'manual', -- upload, manual, redeploy, rebuild, rollback, auto_recovery, crash_recovery
    runtime TEXT DEFAULT '',
    framework TEXT DEFAULT '',
    entry_point TEXT DEFAULT '',
    install_command TEXT DEFAULT '',
    build_command TEXT DEFAULT '',
    start_command TEXT DEFAULT '',
    port INTEGER,
    container_id TEXT DEFAULT '',
    snapshot_dir TEXT DEFAULT '',
    build_cache_key TEXT DEFAULT '',
    duration_ms INTEGER DEFAULT 0,
    exit_code INTEGER,
    error_summary TEXT DEFAULT '',
    diagnostics_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    finished_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_deployments_project ON deployments(project_id);

CREATE TABLE IF NOT EXISTS env_vars (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    encrypted_value TEXT NOT NULL,
    is_secret BOOLEAN NOT NULL DEFAULT TRUE,
    required BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(project_id, key)
);

CREATE TABLE IF NOT EXISTS log_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    deployment_id TEXT DEFAULT '',
    source TEXT NOT NULL DEFAULT 'system', -- upload, scanner, installer, build, runtime, recovery, proxy, system
    level TEXT NOT NULL DEFAULT 'INFO', -- DEBUG, INFO, WARNING, ERROR
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_project_created ON log_entries(project_id, id);

CREATE TABLE IF NOT EXISTS upload_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
    filename TEXT NOT NULL,
    size_bytes BIGINT NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'completed',
    error_message TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
