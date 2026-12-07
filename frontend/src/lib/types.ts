export interface User {
  id: string;
  email: string;
  username: string;
  role: "user" | "admin";
}

export interface EntryPointOption {
  file: string;
  framework: string;
  start_command: string;
  is_web_app: boolean;
  priority: number;
}

export interface ProjectAnalysis {
  detected_language: string;
  framework: string;
  runtime_version: string;
  package_manager: string;
  working_subdir: string;
  entry_point: string;
  entry_point_options: EntryPointOption[];
  is_web_app: boolean;
  dependency_files: string[];
  dependencies: string[];
  install_command: string;
  build_command: string;
  start_command: string;
  detected_port: number | null;
  env_requirements: string[];
  database_config: string[];
  monorepo: boolean;
  frontend_backend_separation: boolean;
  sub_applications: Record<string, unknown>[];
  potential_issues: string[];
  missing_requirements: string[];
  security_scan?: {
    blocked: boolean;
    scanned_files: number;
    findings: { severity: string; file: string; reason: string }[];
  };
  file_stats?: {
    total_files: number;
    total_bytes: number;
    max_depth: number;
  };
}

export interface Project {
  id: string;
  user_id: string;
  name: string;
  slug: string;
  runtime: string;
  framework: string;
  runtime_version: string;
  entry_point: string;
  working_subdir: string;
  install_command: string;
  build_command: string;
  start_command: string;
  port: number | null;
  custom_domain: string;
  status: string;
  desired_state: string;
  restart_policy: "always" | "on-failure" | "unless-stopped" | "never";
  auto_restart: boolean;
  manually_stopped: boolean;
  preview_url: string;
  site_url?: string;
  storage_bytes: number;
  restart_count: number;
  last_restart_at: string | null;
  last_deployed_at: string | null;
  health_status: string;
  cpu_percent: number;
  memory_mb: number;
  exit_code: number | null;
  created_at: string;
  updated_at: string;
  analysis?: ProjectAnalysis;
  owner_email?: string;
}

export interface Deployment {
  id: string;
  project_id: string;
  project_name?: string;
  version: number;
  status: string;
  trigger_type: string;
  runtime: string;
  duration_ms: number;
  exit_code: number | null;
  error_summary: string;
  snapshot_dir: string;
  diagnostics?: {
    failed_step: string;
    likely_cause: string;
    suggested_fix: string;
    relevant_lines: string[];
  };
  created_at: string;
  finished_at: string | null;
}

export interface LogEntry {
  id: number;
  project_id: string;
  deployment_id: string;
  source: string;
  level: "DEBUG" | "INFO" | "WARNING" | "ERROR";
  message: string;
  created_at: string;
}

export interface FileTreeNode {
  name: string;
  path: string;
  type: "file" | "directory";
  size: number;
  extension?: string;
  modified_at: string;
  children?: FileTreeNode[];
}
