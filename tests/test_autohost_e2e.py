"""Comprehensive real end-to-end integration, security, and recovery tests for AutoHost."""

from __future__ import annotations

import io
import json
import os
import shutil
import signal
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="autohost_e2e_"))
os.environ["AUTOHOST_DATA_DIR"] = str(TEST_DATA_DIR)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATA_DIR / 'test.db'}"
os.environ["MONGO_URI"] = ""
os.environ["AUTOHOST_RUNTIME_MODE"] = "sandbox"
os.environ["AUTOHOST_PORT_RANGE_START"] = "18100"
os.environ["AUTOHOST_PORT_RANGE_END"] = "18250"
os.environ["AUTOHOST_ADMIN_EMAIL"] = "sahil@autohost.local"
os.environ["AUTOHOST_ADMIN_USERNAME"] = "sahil"
os.environ["AUTOHOST_ADMIN_PASSWORD"] = "sahil@1234"

sys.path.insert(0, str(ROOT_DIR / "backend"))

from autohost.config import settings  # noqa: E402
from autohost.db import db  # noqa: E402
from autohost.recovery import recovery_manager  # noqa: E402
from autohost.runtime_sandbox import is_pid_alive  # noqa: E402
from autohost.scanner import scan_project  # noqa: E402
from autohost.standalone_app import AutoHostRequestHandler, ThreadedHTTPServer  # noqa: E402


def _make_zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, content in files.items():
            zf.writestr(path, content)
    return buf.getvalue()


def _multipart_upload(url: str, token: str, filename: str, content: bytes, fields: dict) -> tuple[int, dict]:
    boundary = "----AutoHostTestBoundary7f8a9b"
    parts = []
    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{filename}\"\r\n"
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        return he.code, json.loads(he.read().decode("utf-8"))


def _api_json(base_url: str, method: str, path: str, token: str = "", body: dict = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{base_url}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        return he.code, json.loads(he.read().decode("utf-8"))


class AutoHostE2ETests(unittest.TestCase):
    server: ThreadedHTTPServer
    server_thread: threading.Thread
    base_url: str
    token: str
    other_token: str

    @classmethod
    def setUpClass(cls) -> None:
        db.run_migrations()
        recovery_manager.start()
        cls.server = ThreadedHTTPServer(("127.0.0.1", 0), AutoHostRequestHandler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()

        st, reg = _api_json(cls.base_url, "POST", "/api/auth/register", body={
            "email": "user1@example.com", "username": "user1", "password": "Password123!"
        })
        assert st == 201, reg
        cls.token = reg["token"]

        st2, reg2 = _api_json(cls.base_url, "POST", "/api/auth/register", body={
            "email": "user2@example.com", "username": "user2", "password": "Password123!"
        })
        assert st2 == 201, reg2
        cls.other_token = reg2["token"]

    @classmethod
    def tearDownClass(cls) -> None:
        recovery_manager.stop_all()
        recovery_manager.stop()
        cls.server.shutdown()
        cls.server.server_close()
        db.close()
        shutil.rmtree(TEST_DATA_DIR, ignore_errors=True)

    # --- Test A: Simple Python Script (real execution + real log capture) ---
    def test_a_simple_python_script(self) -> None:
        z = _make_zip_bytes({"main.py": 'print("AUTOHOST_PY_SCRIPT_OK")\n'})
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "py-script.zip", z,
            {"name": "test-a-script", "auto_deploy": "true"},
        )
        self.assertEqual(st, 201, res)
        pid = res["project"]["id"]
        self.assertEqual(res["analysis"]["detected_language"], "python")
        self.assertEqual(res["analysis"]["framework"], "python-script")
        self.assertTrue(res["deployment"]["ok"], res)

        st_l, logs_res = _api_json(self.base_url, "GET", f"/api/logs?project_id={pid}", self.token)
        self.assertEqual(st_l, 200)
        joined = "\n".join(l["message"] for l in logs_res["logs"])
        self.assertIn("AUTOHOST_PY_SCRIPT_OK", joined)

    # --- Test B & C & D & E & F: Framework Deep Scanning ---
    def test_b_c_d_e_f_framework_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Test B: Flask
            flask_d = root / "flask_app"
            flask_d.mkdir()
            (flask_d / "requirements.txt").write_text("flask==3.0.0\n")
            (flask_d / "app.py").write_text("from flask import Flask\napp = Flask(__name__)\n")
            r_flask = scan_project(flask_d)
            self.assertEqual(r_flask["detected_language"], "python")
            self.assertEqual(r_flask["framework"], "flask")
            self.assertIn("flask", r_flask["dependencies"])
            self.assertIn("flask --app app:app run", r_flask["start_command"])

            # Test C: FastAPI
            fa_d = root / "fastapi_app"
            fa_d.mkdir()
            (fa_d / "requirements.txt").write_text("fastapi\nuvicorn\n")
            (fa_d / "main.py").write_text("from fastapi import FastAPI\napi = FastAPI()\n")
            r_fa = scan_project(fa_d)
            self.assertEqual(r_fa["framework"], "fastapi")
            self.assertEqual(r_fa["start_command"], "uvicorn main:api --host 0.0.0.0 --port $PORT")

            # Test D: Node.js
            node_d = root / "node_app"
            node_d.mkdir()
            (node_d / "package.json").write_text(json.dumps({"name": "n", "scripts": {"start": "node index.js"}}))
            (node_d / "index.js").write_text("console.log('hi');")
            r_node = scan_project(node_d)
            self.assertEqual(r_node["detected_language"], "javascript")
            self.assertEqual(r_node["start_command"], "npm start")

            # Test E: Express.js
            exp_d = root / "express_app"
            exp_d.mkdir()
            (exp_d / "package.json").write_text(json.dumps({
                "name": "exp",
                "dependencies": {"express": "^4.19.0"},
                "scripts": {"start": "node server.js"},
            }))
            (exp_d / "server.js").write_text("const express = require('express'); const app = express(); app.listen(process.env.PORT);")
            r_exp = scan_project(exp_d)
            self.assertEqual(r_exp["framework"], "express")
            self.assertTrue(r_exp["is_web_app"])

            # Test F: Next.js
            nxt_d = root / "next_app"
            nxt_d.mkdir()
            (nxt_d / "package.json").write_text(json.dumps({
                "name": "nxt",
                "dependencies": {"next": "15.0.0", "react": "19.0.0"},
                "scripts": {"build": "next build", "start": "next start"},
            }))
            (nxt_d / "next.config.js").write_text("module.exports = {};")
            r_nxt = scan_project(nxt_d)
            self.assertEqual(r_nxt["framework"], "nextjs")
            self.assertEqual(r_nxt["build_command"], "npm run build")

            # Test F2: Single Python file without requirements.txt infers required third-party imports
            bot_d = root / "bot_app"
            bot_d.mkdir()
            (bot_d / "bot.py").write_text(
                "import os\nimport httpx\nfrom telegram.ext import Application\n"
                "try:\n    import uvloop\nexcept ImportError:\n    pass\n"
            )
            r_bot = scan_project(bot_d)
            self.assertEqual(r_bot["inferred_packages"], ["httpx", "python-telegram-bot"])
            self.assertEqual(r_bot["install_command"], "pip install httpx python-telegram-bot")

    # --- Test G: Static HTML Website + Live Reverse Proxy Preview + Stop/Restart ---
    def test_g_static_website_live_preview_and_controls(self) -> None:
        z = _make_zip_bytes({
            "index.html": "<html><body><h1>AutoHost Static Live</h1></body></html>",
            "styles.css": "body { color: white; }",
        })
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "static-site.zip", z,
            {"name": "test-g-static", "auto_deploy": "true"},
        )
        self.assertEqual(st, 201, res)
        proj = res["project"]
        pid = proj["id"]
        self.assertEqual(proj["status"], "running")
        self.assertEqual(proj["framework"], "static-site")
        self.assertTrue(proj["preview_url"].startswith("/preview/"))

        # Hit reverse proxy preview URL
        with urllib.request.urlopen(f"{self.base_url}{proj['preview_url']}", timeout=5) as resp:
            html = resp.read().decode("utf-8")
            self.assertIn("AutoHost Static Live", html)

        # Stop project
        st_stop, stop_res = _api_json(self.base_url, "POST", f"/api/projects/{pid}/stop", self.token, {})
        self.assertEqual(st_stop, 200)
        self.assertEqual(stop_res["project"]["status"], "stopped")

        # Restart project
        st_rst, rst_res = _api_json(self.base_url, "POST", f"/api/projects/{pid}/restart", self.token, {})
        self.assertEqual(st_rst, 200, rst_res)
        self.assertEqual(rst_res["project"]["status"], "running")

        # Cleanup
        _api_json(self.base_url, "POST", f"/api/projects/{pid}/stop", self.token, {})

    # --- Test H: Deeply Nested Folders & Monorepo / Multi-app ---
    def test_h_deeply_nested_monorepo_zip(self) -> None:
        z = _make_zip_bytes({
            "repo-root/services/api/requirements.txt": "fastapi\n",
            "repo-root/services/api/server.py": "from fastapi import FastAPI\napp = FastAPI()\n",
            "repo-root/apps/web/package.json": json.dumps({"name": "web", "dependencies": {"vite": "^5.0.0"}, "scripts": {"build": "vite build", "preview": "vite preview"}}),
            "repo-root/apps/web/index.html": "<html><body>Web</body></html>",
        })
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "monorepo.zip", z,
            {"name": "test-h-monorepo", "auto_deploy": "false"},
        )
        self.assertEqual(st, 201, res)
        a = res["analysis"]
        self.assertTrue(a["monorepo"])
        self.assertTrue(a["frontend_backend_separation"])
        self.assertGreaterEqual(len(a["sub_applications"]), 2)
        self.assertGreaterEqual(a["file_stats"]["max_depth"], 2)

    # --- Test I: Missing / Failing Dependencies & Real Error Diagnostics ---
    def test_i_missing_dependencies_diagnostic(self) -> None:
        z = _make_zip_bytes({
            "requirements.txt": "autohost-nonexistent-package-99999==99.99.99\n",
            "main.py": "import nonexistent\n",
        })
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "bad-deps.zip", z,
            {"name": "test-i-bad-deps", "auto_deploy": "true"},
        )
        self.assertEqual(st, 201)
        dep = res["deployment"]
        self.assertFalse(dep["ok"])
        self.assertEqual(dep["status"], "failed")
        self.assertIn("diagnostics", dep)
        self.assertEqual(dep["diagnostics"]["failed_step"], "install")
        self.assertTrue(len(dep["diagnostics"]["relevant_lines"]) > 0)

    # --- Test J: Malicious / Invalid ZIP, ZIP-Slip, Path Traversal & Malware Scan ---
    def test_j_security_protections(self) -> None:
        # 1. ZIP-slip traversal
        bad_zip = _make_zip_bytes({"../../etc/evil.txt": "pwned"})
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "zipslip.zip", bad_zip,
            {"name": "zipslip", "auto_deploy": "false"},
        )
        self.assertEqual(st, 400)
        self.assertIn("traversal", res["error"].lower())

        # 2. Corrupted ZIP
        st2, res2 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "corrupt.zip", b"not-a-zip-archive",
            {"name": "corrupt", "auto_deploy": "false"},
        )
        self.assertEqual(st2, 400)

        # 3. Malicious payload blocked before execution
        mal_zip = _make_zip_bytes({"exploit.py": 'open("/var/run/docker.sock").read()\n'})
        st3, res3 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "mal.zip", mal_zip,
            {"name": "malicious", "auto_deploy": "true"},
        )
        self.assertEqual(st3, 201)
        self.assertTrue(res3["analysis"]["security_scan"]["blocked"])
        self.assertEqual(res3["project"]["status"], "failed")

    # --- Real Live Python Web Server + Env Secret Redaction + File Manager + Tenant Isolation ---
    def test_live_python_web_env_redaction_files_and_isolation(self) -> None:
        py_server = (
            "import os\n"
            "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n"
            "secret = os.environ.get('API_SECRET', 'none')\n"
            "print(f'BOOT_LOG secret={secret}', flush=True)\n"
            "class H(BaseHTTPRequestHandler):\n"
            "    def do_GET(self):\n"
            "        self.send_response(200)\n"
            "        self.end_headers()\n"
            "        self.wfile.write(b'HELLO_FROM_PYTHON_WEB')\n"
            "    def log_message(self, *a): pass\n"
            "ThreadingHTTPServer(('0.0.0.0', int(os.environ['PORT'])), H).serve_forever()\n"
        )
        z = _make_zip_bytes({"server.py": py_server})
        st, res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "pyweb.zip", z,
            {"name": "py-web-live", "auto_deploy": "false"},
        )
        self.assertEqual(st, 201, res)
        pid = res["project"]["id"]

        # Add secret env var
        st_e, env_res = _api_json(self.base_url, "POST", f"/api/projects/{pid}/env", self.token, {
            "key": "API_SECRET", "value": "SuperSecretValue9876", "is_secret": True
        })
        self.assertEqual(st_e, 200)
        self.assertEqual(env_res["env_var"]["value"], "••••••••")

        # Deploy
        st_d, dep_res = _api_json(self.base_url, "POST", f"/api/projects/{pid}/deploy", self.token, {})
        self.assertEqual(st_d, 200, dep_res)
        proj = dep_res["project"]
        self.assertEqual(proj["status"], "running")

        # Verify reverse proxy preview serves live Python HTTP response
        with urllib.request.urlopen(f"{self.base_url}{proj['preview_url']}", timeout=5) as resp:
            self.assertIn("HELLO_FROM_PYTHON_WEB", resp.read().decode("utf-8"))

        # Verify secret redaction in logs
        time.sleep(0.5)
        _, logs_res = _api_json(self.base_url, "GET", f"/api/logs?project_id={pid}", self.token)
        joined = "\n".join(l["message"] for l in logs_res["logs"])
        self.assertIn("BOOT_LOG", joined)
        self.assertNotIn("SuperSecretValue9876", joined)
        self.assertIn("[REDACTED]", joined)

        # File Manager CRUD + path traversal check
        st_f, tree = _api_json(self.base_url, "GET", f"/api/projects/{pid}/files", self.token)
        self.assertEqual(st_f, 200)
        self.assertTrue(any(n["name"] == "server.py" for n in tree["tree"]))

        st_trav, _ = _api_json(self.base_url, "GET", f"/api/projects/{pid}/files/read?path=../../etc/passwd", self.token)
        self.assertEqual(st_trav, 400)

        # Tenant isolation: user2 cannot access user1's project
        st_iso, _ = _api_json(self.base_url, "GET", f"/api/projects/{pid}", self.other_token)
        self.assertEqual(st_iso, 403)

        _api_json(self.base_url, "POST", f"/api/projects/{pid}/stop", self.token, {})

    # --- Section 25: Persistence, Backend Restart Survival, Reboot Recovery, Manual Stop, Crash Backoff ---
    def test_section_25_recovery_lifecycle(self) -> None:
        py_server = (
            "import os\n"
            "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n"
            "class H(BaseHTTPRequestHandler):\n"
            "    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'RECOVERED_OK')\n"
            "    def log_message(self, *a): pass\n"
            "ThreadingHTTPServer(('0.0.0.0', int(os.environ['PORT'])), H).serve_forever()\n"
        )
        # Project 1: stays running (backend restart survival + reboot recovery)
        z1 = _make_zip_bytes({"server.py": py_server})
        _, r1 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "rec1.zip", z1,
            {"name": "recovery-live", "auto_deploy": "true"},
        )
        p1 = r1["project"]
        self.assertEqual(p1["status"], "running")
        orig_pid = p1["pid"]
        self.assertTrue(is_pid_alive(orig_pid))

        # Project 2: manually stopped (must stay stopped!)
        _, r2 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "rec2.zip", z1,
            {"name": "recovery-manual-stop", "auto_deploy": "true"},
        )
        p2 = r2["project"]
        _api_json(self.base_url, "POST", f"/api/projects/{p2['id']}/stop", self.token, {})

        # 1) Simulate backend restart: stop recovery manager WITHOUT stopping p1, then run recover_on_startup()
        recovery_manager.stop()
        summary1 = recovery_manager.recover_on_startup()
        self.assertGreaterEqual(summary1["reconnected"], 1)
        self.assertGreaterEqual(summary1["skipped_manual"], 1)
        # Ensure p1 kept its exact running PID without interruption
        p1_after = db.fetch_one("SELECT * FROM projects WHERE id = ?", (p1["id"],))
        self.assertEqual(p1_after["pid"], orig_pid)
        self.assertEqual(p1_after["status"], "running")
        p2_after = db.fetch_one("SELECT * FROM projects WHERE id = ?", (p2["id"],))
        self.assertEqual(p2_after["status"], "stopped")

        # 2) Simulate VPS reboot: kill p1 externally, then run recover_on_startup()
        os.killpg(os.getpgid(orig_pid), signal.SIGKILL)
        time.sleep(0.3)
        self.assertFalse(is_pid_alive(orig_pid))

        summary2 = recovery_manager.recover_on_startup()
        self.assertGreaterEqual(summary2["restarted"], 1)
        p1_rebooted = db.fetch_one("SELECT * FROM projects WHERE id = ?", (p1["id"],))
        self.assertEqual(p1_rebooted["status"], "running")
        self.assertNotEqual(p1_rebooted["pid"], orig_pid)
        self.assertTrue(is_pid_alive(p1_rebooted["pid"]))
        self.assertGreaterEqual(p1_rebooted["restart_count"], 1)

        # Verify recovered app serves HTTP preview again
        with urllib.request.urlopen(f"{self.base_url}{p1_rebooted['preview_url']}", timeout=5) as resp:
            self.assertIn("RECOVERED_OK", resp.read().decode("utf-8"))

        # 3) Crash recovery via watchdog
        recovery_manager.start()
        crashed_pid = p1_rebooted["pid"]
        os.killpg(os.getpgid(crashed_pid), signal.SIGKILL)

        # Watchdog runs every 2.5s + 1s backoff -> poll up to 10s
        recovered = False
        for _ in range(20):
            time.sleep(0.5)
            row = db.fetch_one("SELECT status, pid, restart_count FROM projects WHERE id = ?", (p1["id"],))
            if row["status"] == "running" and row["pid"] and row["pid"] != crashed_pid and is_pid_alive(row["pid"]):
                recovered = True
                break
        self.assertTrue(recovered, "Watchdog did not automatically recover crashed project")

        # Cleanup
        _api_json(self.base_url, "POST", f"/api/projects/{p1['id']}/stop", self.token, {})

    def test_admin_rollback_sse_and_ruby(self) -> None:
        # 1. Non-admin blocked from admin endpoints
        st_f, _ = _api_json(self.base_url, "GET", "/api/admin/overview", self.token)
        self.assertEqual(st_f, 403)

        # 2. Admin login (by username 'sahil') and overview
        st_l, adm = _api_json(self.base_url, "POST", "/api/auth/login", body={
            "email": "sahil", "password": "sahil@1234"
        })
        self.assertEqual(st_l, 200, adm)
        st_a, ov = _api_json(self.base_url, "GET", "/api/admin/overview", adm["token"])
        self.assertEqual(st_a, 200)
        self.assertGreaterEqual(ov["stats"]["total_users"], 3)

        # 3. Ruby script execution
        rz = _make_zip_bytes({"hello.rb": 'puts "AUTOHOST_RUBY_OK"\n'})
        st_r, r_res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "ruby-app.zip", rz,
            {"name": "ruby-test", "auto_deploy": "true"},
        )
        self.assertEqual(st_r, 201, r_res)
        self.assertEqual(r_res["analysis"]["detected_language"], "ruby")
        self.assertTrue(r_res["deployment"]["ok"])
        _, r_logs = _api_json(self.base_url, "GET", f"/api/logs?project_id={r_res['project']['id']}", self.token)
        self.assertIn("AUTOHOST_RUBY_OK", "\n".join(l["message"] for l in r_logs["logs"]))

        # 4. Deployment Rollback restores previous file content
        pz = _make_zip_bytes({"main.py": 'print("VERSION_ONE_MARKER")\n'})
        _, p_res = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "rb.zip", pz,
            {"name": "rollback-test", "auto_deploy": "true"},
        )
        pid = p_res["project"]["id"]
        dep_v1 = p_res["deployment"]["deployment_id"]
        _api_json(self.base_url, "POST", f"/api/projects/{pid}/files/write", self.token, {
            "path": "main.py", "content": 'print("VERSION_TWO_MARKER")\n'
        })
        _api_json(self.base_url, "POST", f"/api/projects/{pid}/deploy", self.token, {})
        st_rb, rb_res = _api_json(self.base_url, "POST", f"/api/projects/{pid}/rollback/{dep_v1}", self.token, {})
        self.assertEqual(st_rb, 200, rb_res)
        _, f_read = _api_json(self.base_url, "GET", f"/api/projects/{pid}/files/read?path=main.py", self.token)
        self.assertIn("VERSION_ONE_MARKER", f_read["content"])

        # 5. SSE stream emits initial log lines
        req = urllib.request.Request(
            f"{self.base_url}/api/logs/stream?project_id={pid}&token={self.token}"
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            chunk = resp.read(512).decode("utf-8", errors="ignore")
            self.assertIn("data:", chunk)

        # 6. Local Console UI serves HTML cleanly at /
        with urllib.request.urlopen(f"{self.base_url}/", timeout=5) as ui_resp:
            self.assertEqual(ui_resp.status, 200)
            self.assertIn("AutoHost", ui_resp.read(1024).decode("utf-8", errors="ignore"))

    def test_delete_and_reupload_same_db(self) -> None:
        # Create project with runtime DB file + env var
        z1 = _make_zip_bytes({
            "main.py": 'import os; print("RUN_V1_DB=" + open("users.json").read(), flush=True)\n',
            "users.json": '{"user_count": 42}',
        })
        st, res1 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "samedb.zip", z1,
            {"name": "same-db-app", "auto_deploy": "true"},
        )
        self.assertEqual(st, 201, res1)
        pid = res1["project"]["id"]
        _api_json(self.base_url, "POST", f"/api/projects/{pid}/env", self.token, {
            "key": "DB_SECRET", "value": "SameDbSecret99", "is_secret": True
        })

        # Case 1: Delete main.py inside File Manager & re-upload new file via /files/upload
        st_del, _ = _api_json(self.base_url, "DELETE", f"/api/projects/{pid}/files?path=main.py", self.token)
        self.assertEqual(st_del, 200)
        st_up, up_res = _multipart_upload(
            f"{self.base_url}/api/projects/{pid}/files/upload?auto_deploy=true",
            self.token,
            "main.py",
            b'print("RUN_V2_SAME_DB=" + open("users.json").read(), flush=True)\n',
            {},
        )
        self.assertEqual(st_up, 200, up_res)
        self.assertEqual(up_res["project"]["id"], pid)
        _, logs1 = _api_json(self.base_url, "GET", f"/api/logs?project_id={pid}", self.token)
        self.assertIn("RUN_V2_SAME_DB={\"user_count\": 42}", "\n".join(l["message"] for l in logs1["logs"]))

        # Case 2: Delete entire project (preserving DB backup), then re-upload same project name
        st_pdel, pdel_res = _api_json(self.base_url, "DELETE", f"/api/projects/{pid}", self.token)
        self.assertEqual(st_pdel, 200)
        self.assertGreaterEqual(pdel_res["preserved_db_items"], 2)

        st_re, res2 = _multipart_upload(
            f"{self.base_url}/api/projects/upload", self.token, "main.py",
            b'import os; print("RESTORED_DB=" + open("users.json").read(), flush=True)\n',
            {"name": "same-db-app", "auto_deploy": "true"},
        )
        self.assertEqual(st_re, 201, res2)
        pid2 = res2["project"]["id"]
        _, env_list = _api_json(self.base_url, "GET", f"/api/projects/{pid2}/env", self.token)
        self.assertTrue(any(e["key"] == "DB_SECRET" for e in env_list["env_vars"]))
        _, logs2 = _api_json(self.base_url, "GET", f"/api/logs?project_id={pid2}", self.token)
        self.assertIn("RESTORED_DB={\"user_count\": 42}", "\n".join(l["message"] for l in logs2["logs"]))

    def test_website_zip_hosting_and_domain_uniqueness(self) -> None:
        # 1. Domain availability check before hosting
        st_c1, c1 = _api_json(self.base_url, "GET", "/api/domains/check?name=hosting.myurl", self.token)
        self.assertEqual(st_c1, 200)
        self.assertTrue(c1["available"])
        self.assertEqual(c1["normalized_slug"], "hosting")
        self.assertEqual(c1["custom_domain"], "hosting.myurl")

        # 2. Upload website ZIP with requested domain name
        wz = _make_zip_bytes({
            "index.html": "<html><body><h1>Hosted on hosting.myurl</h1></body></html>",
            "about.html": "<html><body>About Page</body></html>",
        })
        st_u, u_res = _multipart_upload(
            f"{self.base_url}/api/projects/upload",
            self.token,
            "mywebsite.zip",
            wz,
            {"name": "hosting", "domain_name": "hosting.myurl", "auto_deploy": "true", "update_existing": "false"},
        )
        self.assertEqual(st_u, 201, u_res)
        self.assertEqual(u_res["project"]["slug"], "hosting")
        self.assertEqual(u_res["project"]["custom_domain"], "hosting.myurl")
        self.assertEqual(u_res["project"]["status"], "running")

        # 3. Access via /site/hosting/ path
        with urllib.request.urlopen(f"{self.base_url}/site/hosting/", timeout=5) as r1:
            self.assertIn("Hosted on hosting.myurl", r1.read().decode("utf-8"))

        # 4. Access via Host: hosting.myurl subdomain/custom domain routing
        req_host = urllib.request.Request(f"{self.base_url}/", headers={"Host": "hosting.myurl"})
        with urllib.request.urlopen(req_host, timeout=5) as r2:
            self.assertIn("Hosted on hosting.myurl", r2.read().decode("utf-8"))

        # 5. Domain check now reports already exists + suggestions
        st_c2, c2 = _api_json(self.base_url, "GET", "/api/domains/check?name=hosting", self.other_token)
        self.assertEqual(st_c2, 200)
        self.assertFalse(c2["available"])
        self.assertTrue(len(c2["suggestions"]) > 0)

        # 6. Duplicate domain upload rejected with 409 Conflict
        st_dup, dup_res = _multipart_upload(
            f"{self.base_url}/api/projects/upload",
            self.other_token,
            "dup.zip",
            wz,
            {"name": "another", "domain_name": "hosting.myurl", "auto_deploy": "true"},
        )
        self.assertEqual(st_dup, 409, dup_res)

        _api_json(self.base_url, "POST", f"/api/projects/{u_res['project']['id']}/stop", self.token, {})

        # 7. Async upload deploy returns 202 immediately with deployment_queued=True
        az = _make_zip_bytes({"index.html": "<html><body>Async Live</body></html>"})
        st_a, a_res = _multipart_upload(
            f"{self.base_url}/api/projects/upload",
            self.token,
            "async-site.zip",
            az,
            {"name": "async-site", "domain_name": "asyncsite", "auto_deploy": "true", "async_deploy": "true"},
        )
        self.assertEqual(st_a, 202, a_res)
        self.assertTrue(a_res.get("deployment_queued"))
        time.sleep(1.5)
        _api_json(self.base_url, "POST", f"/api/projects/{a_res['project']['id']}/stop", self.token, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
