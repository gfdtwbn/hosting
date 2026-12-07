"""Real error diagnostics for failed installation, build, or startup steps."""

from __future__ import annotations

import re
from typing import Any, Dict, List


_DIAGNOSTIC_RULES = [
    (
        re.compile(r"No module named ['\"]([^'\"]+)['\"]"),
        "Missing Python package: {0}",
        "Add '{0}' to requirements.txt and click 'Reinstall & Redeploy'.",
    ),
    (
        re.compile(r"ModuleNotFoundError: No module named '([^']+)'"),
        "Missing Python dependency '{0}' at runtime.",
        "Add '{0}' to requirements.txt or check your PYTHONPATH / working directory.",
    ),
    (
        re.compile(r"Cannot find module ['\"]([^'\"]+)['\"]"),
        "Missing Node.js module '{0}'.",
        "Ensure '{0}' is listed in package.json dependencies and re-run installation.",
    ),
    (
        re.compile(r"Could not find a version that satisfies the requirement ([^\s]+)"),
        "pip could not resolve package '{0}' (offline environment, typo, or incompatible version).",
        "Verify package name/version in requirements.txt and ensure PyPI network access or wheel cache is available.",
    ),
    (
        re.compile(r"SyntaxError:\s*(.+)"),
        "Python syntax error: {0}",
        "Inspect the reported file and line number in the File Manager and fix the syntax error.",
    ),
    (
        re.compile(r"Address already in use|EADDRINUSE"),
        "Port binding conflict (address already in use).",
        "Ensure the application binds to the injected $PORT environment variable instead of a hardcoded port.",
    ),
    (
        re.compile(r"Permission denied|EACCES"),
        "Filesystem or execution permission denied inside sandbox.",
        "Avoid writing outside the project working directory or binding privileged ports (<1024).",
    ),
    (
        re.compile(r"MemoryError|Killed|OOMKilled|Cannot allocate memory"),
        "Process exceeded its memory quota.",
        "Optimize memory usage or ask an administrator to increase container memory limits.",
    ),
    (
        re.compile(r"timed out|TimeoutExpired", re.I),
        "Operation exceeded maximum allowed execution timeout.",
        "Check for hanging network calls or infinite loops during startup/installation.",
    ),
    (
        re.compile(r"command not found|No such file or directory.*(node|npm|python|go|php|uvicorn|flask)", re.I),
        "Required runtime binary is missing in the current execution environment.",
        "Install the required runtime or run AutoHost in Docker container mode.",
    ),
    (
        re.compile(r"Service did not open port (\d+) within timeout", re.I),
        "Service did not listen on the expected port ({0}) within the startup timeout.",
        "Ensure your app reads process.env.PORT / os.environ.get('PORT') or check runtime logs for crash/config errors (e.g. missing MONGO_URI or env vars).",
    ),
]


def diagnose_failure(step: str, log_lines: List[str], exit_code: int = 1) -> Dict[str, Any]:
    """Analyze real backend logs to pinpoint cause and suggest an actionable fix."""
    joined = "\n".join(log_lines[-120:])
    relevant = [ln for ln in log_lines[-60:] if any(k in ln.lower() for k in ("error", "exception", "traceback", "failed", "fatal", "cannot", "missing", "enoent"))]
    if not relevant:
        relevant = log_lines[-15:]

    cause = f"Step '{step}' exited with non-zero status code {exit_code}."
    suggestion = "Review the relevant log lines below, update your code or configuration, and retry."

    for pattern, cause_tmpl, sugg_tmpl in _DIAGNOSTIC_RULES:
        m = pattern.search(joined)
        if m:
            groups = m.groups()
            try:
                cause = cause_tmpl.format(*groups)
                suggestion = sugg_tmpl.format(*groups)
            except Exception:
                cause = cause_tmpl
                suggestion = sugg_tmpl
            break

    return {
        "failed_step": step,
        "exit_code": exit_code,
        "likely_cause": cause,
        "suggested_fix": suggestion,
        "relevant_lines": relevant[-20:],
    }
