"""Deep recursive file scanner for AutoHost.

Inspects all directories and nested subdirectories to detect languages, frameworks,
monorepos, multiple applications, dependency manifests, entry points, build/start
commands, environment variables, database configs, and missing requirements.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .config import settings
from .security import scan_suspicious_content

_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", ".next", ".nuxt", ".cache"}

_PY_MANIFESTS = {"requirements.txt", "pyproject.toml", "pipfile", "setup.py", "setup.cfg", "runtime.txt"}
_JS_MANIFESTS = {
    "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
    "bun.lock", "bun.lockb", "tsconfig.json",
}
_DOCKER_FILES = {"dockerfile", "docker-compose.yml", "compose.yaml"}

_ENV_PY_RE = re.compile(r"""os\.(?:getenv|environ\.get)\(\s*['"]([A-Z0-9_]+)['"]""")
_ENV_PY_BRACKET_RE = re.compile(r"""os\.environ\[\s*['"]([A-Z0-9_]+)['"]\s*\]""")
_ENV_JS_RE = re.compile(r"""process\.env\.([A-Z0-9_]+)""")
_FASTAPI_RE = re.compile(r"""(\w+)\s*=\s*FastAPI\s*\(""")
_FLASK_RE = re.compile(r"""(\w+)\s*=\s*Flask\s*\(""")
_PORT_RE = re.compile(r"""(?:PORT|port)\s*[:=]\s*(\d{2,5})""")


def _which_available() -> Dict[str, Optional[str]]:
    return {
        "python3": shutil.which("python3") or shutil.which("python"),
        "node": shutil.which("node"),
        "npm": shutil.which("npm"),
        "pnpm": shutil.which("pnpm"),
        "yarn": shutil.which("yarn"),
        "bun": shutil.which("bun"),
        "php": shutil.which("php"),
        "go": shutil.which("go"),
        "ruby": shutil.which("ruby"),
        "java": _real_java(),
        "docker": shutil.which("docker"),
    }


def _real_java() -> Optional[str]:
    j = shutil.which("java")
    if not j:
        return None
    # On macOS /usr/bin/java may be a stub when no JDK is installed
    import subprocess
    try:
        res = subprocess.run([j, "-version"], capture_output=True, text=True, timeout=3)
        if res.returncode == 0:
            return j
    except Exception:
        pass
    return None


def _read_text_safe(path: Path, max_bytes: int = 512 * 1024) -> str:
    try:
        if path.stat().st_size > max_bytes:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _parse_requirements_txt(path: Path) -> List[str]:
    deps: List[str] = []
    for line in _read_text_safe(path).splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("-r") or s.startswith("--"):
            continue
        pkg = re.split(r"[=<>!~;\[\s]", s, maxsplit=1)[0].strip()
        if pkg:
            deps.append(pkg.lower())
    return deps


def _parse_pyproject(path: Path) -> Tuple[List[str], str]:
    text = _read_text_safe(path)
    deps: List[str] = []
    py_ver = ""
    ver_m = re.search(r"""requires-python\s*=\s*['"]([^'"]+)['"]""", text)
    if ver_m:
        py_ver = ver_m.group(1)
    # Extract quoted dependency specs in dependencies = [ ... ]
    dep_block = re.search(r"""dependencies\s*=\s*\[(.*?)\]""", text, re.S)
    if dep_block:
        for item in re.findall(r"""['"]([^'"]+)['"]""", dep_block.group(1)):
            pkg = re.split(r"[=<>!~;\[\s]", item.strip(), maxsplit=1)[0].strip()
            if pkg:
                deps.append(pkg.lower())
    return deps, py_ver


def _parse_pipfile(path: Path) -> List[str]:
    text = _read_text_safe(path)
    deps: List[str] = []
    in_pkg = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("["):
            in_pkg = s.lower() == "[packages]"
            continue
        if in_pkg and "=" in s and not s.startswith("#"):
            deps.append(s.split("=", 1)[0].strip().strip('"').strip("'").lower())
    return deps


def _analyze_python_dir(project_dir: Path, app_dir: Path, files_in_dir: List[Path]) -> Optional[Dict[str, Any]]:
    rel_subdir = "" if app_dir == project_dir else str(app_dir.relative_to(project_dir))
    py_files = [p for p in files_in_dir if p.suffix.lower() == ".py"]
    names_lower = {p.name.lower(): p for p in files_in_dir}
    has_manifest = any(m in names_lower for m in _PY_MANIFESTS)
    if not py_files and not has_manifest:
        return None

    deps: List[str] = []
    dep_files: List[str] = []
    runtime_version = "3.11"
    issues: List[str] = []

    if "runtime.txt" in names_lower:
        rt = _read_text_safe(names_lower["runtime.txt"]).strip()
        dep_files.append(_rel(project_dir, names_lower["runtime.txt"]))
        m = re.search(r"python-?(\d+\.\d+(?:\.\d+)?)", rt, re.I)
        if m:
            runtime_version = m.group(1)

    if "requirements.txt" in names_lower:
        req_p = names_lower["requirements.txt"]
        dep_files.append(_rel(project_dir, req_p))
        deps.extend(_parse_requirements_txt(req_p))

    if "pyproject.toml" in names_lower:
        pp_p = names_lower["pyproject.toml"]
        dep_files.append(_rel(project_dir, pp_p))
        pp_deps, pp_ver = _parse_pyproject(pp_p)
        deps.extend(pp_deps)
        if pp_ver:
            runtime_version = pp_ver

    if "pipfile" in names_lower:
        pf_p = names_lower["pipfile"]
        dep_files.append(_rel(project_dir, pf_p))
        deps.extend(_parse_pipfile(pf_p))

    for mf in ("setup.py", "setup.cfg"):
        if mf in names_lower:
            dep_files.append(_rel(project_dir, names_lower[mf]))

    deps = sorted(set(deps))

    # Inspect Python files for framework & entry points
    entry_candidates: List[Dict[str, Any]] = []
    framework = "python-script"
    is_web_app = False
    detected_port = 8000

    for pyf in sorted(py_files, key=lambda p: (0 if p.name in ("main.py", "app.py", "server.py", "manage.py", "wsgi.py", "asgi.py") else 1, p.name)):
        txt = _read_text_safe(pyf)
        rel_f = _rel(app_dir, pyf)
        mod_name = rel_f[:-3].replace("/", ".").replace("\\", ".")

        if pyf.name == "manage.py" and ("django" in txt.lower() or "django" in deps):
            framework = "django"
            is_web_app = True
            entry_candidates.append({
                "file": rel_f,
                "framework": "django",
                "start_command": "python manage.py runserver 0.0.0.0:$PORT",
                "is_web_app": True,
                "priority": 100,
            })
            continue

        fa_m = _FASTAPI_RE.search(txt)
        if fa_m or "fastapi" in txt:
            var = fa_m.group(1) if fa_m else "app"
            framework = "fastapi"
            is_web_app = True
            entry_candidates.append({
                "file": rel_f,
                "framework": "fastapi",
                "start_command": f"uvicorn {mod_name}:{var} --host 0.0.0.0 --port $PORT",
                "is_web_app": True,
                "priority": 95,
            })
            continue

        fl_m = _FLASK_RE.search(txt)
        if fl_m or "from flask import" in txt or "import flask" in txt:
            var = fl_m.group(1) if fl_m else "app"
            framework = "flask"
            is_web_app = True
            # If the script defines __main__ with app.run, both python file and flask run work,
            # but flask --app with --port=$PORT ensures AutoHost PORT binding!
            if "if __name__" in txt and "PORT" in txt:
                cmd = f"python {rel_f}"
            else:
                cmd = f"flask --app {mod_name}:{var} run --host=0.0.0.0 --port=$PORT"
            entry_candidates.append({
                "file": rel_f,
                "framework": "flask",
                "start_command": cmd,
                "is_web_app": True,
                "priority": 90,
            })
            continue

        if any(w in txt for w in ("http.server", "HTTPServer", "ThreadingHTTPServer", "aiohttp", "tornado", "streamlit", "gradio")):
            is_web_app = True
            fw = "streamlit" if "streamlit" in txt else ("aiohttp" if "aiohttp" in txt else "python-web")
            cmd = f"streamlit run {rel_f} --server.port $PORT --server.address 0.0.0.0" if fw == "streamlit" else f"python {rel_f}"
            entry_candidates.append({
                "file": rel_f,
                "framework": fw,
                "start_command": cmd,
                "is_web_app": True,
                "priority": 80,
            })
            continue

        prio = 50 if pyf.name in ("main.py", "app.py", "run.py", "server.py", "index.py") else 20
        if 'if __name__' in txt:
            prio += 15
        entry_candidates.append({
            "file": rel_f,
            "framework": "python-script",
            "start_command": f"python {rel_f}",
            "is_web_app": False,
            "priority": prio,
        })

    entry_candidates.sort(key=lambda c: c["priority"], reverse=True)
    primary = entry_candidates[0] if entry_candidates else None

    if primary:
        framework = primary["framework"]
        is_web_app = primary["is_web_app"]

    # Detect third-party imports (especially when no requirements.txt / manifest exists)
    inferred_pkgs = _detect_python_third_party_packages(py_files, app_dir)

    install_cmds = []
    if "requirements.txt" in names_lower:
        install_cmds.append("pip install -r requirements.txt")
    elif "pyproject.toml" in names_lower:
        install_cmds.append("pip install .")
    elif "pipfile" in names_lower:
        install_cmds.append("pipenv install --system || pip install pipenv")
    elif inferred_pkgs:
        deps = sorted(set(deps) | set(inferred_pkgs))
        install_cmds.append("pip install " + " ".join(inferred_pkgs))

    if framework == "fastapi" and "uvicorn" not in deps:
        if install_cmds:
            install_cmds.append("pip install uvicorn")
        else:
            issues.append("FastAPI detected; uvicorn will be required to serve ASGI app.")

    return {
        "language": "python",
        "framework": framework,
        "runtime_version": runtime_version,
        "package_manager": "pip",
        "working_subdir": rel_subdir,
        "entry_point": primary["file"] if primary else "",
        "entry_point_options": entry_candidates,
        "is_web_app": is_web_app,
        "dependency_files": dep_files,
        "dependencies": deps,
        "inferred_packages": inferred_pkgs if not has_manifest else [],
        "install_command": " && ".join(install_cmds),
        "build_command": "",
        "start_command": primary["start_command"] if primary else "",
        "detected_port": detected_port if is_web_app else None,
        "issues": issues,
    }


_IMPORT_TO_PYPI: Dict[str, str] = {
    "telegram": "python-telegram-bot",
    "bs4": "beautifulsoup4",
    "yaml": "pyyaml",
    "dotenv": "python-dotenv",
    "pil": "pillow",
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "crypto": "pycryptodome",
    "cryptodome": "pycryptodomex",
    "telebot": "pyTelegramBotAPI",
    "discord": "discord.py",
    "jwt": "pyjwt",
    "dateutil": "python-dateutil",
    "magic": "python-magic",
    "psycopg2": "psycopg2-binary",
    "serial": "pyserial",
    "fitz": "PyMuPDF",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "httpx": "httpx",
}


def _stdlib_module_names() -> Set[str]:
    names: Set[str] = set(sys.builtin_module_names)
    if hasattr(sys, "stdlib_module_names"):
        names.update(sys.stdlib_module_names)  # Python 3.10+
    stdlib_dir = Path(os.__file__).resolve().parent
    try:
        for entry in stdlib_dir.iterdir():
            if entry.name in ("site-packages", "dist-packages", "__pycache__", "test"):
                continue
            if entry.is_file() and entry.suffix == ".py":
                names.add(entry.stem)
            elif entry.is_dir() and (entry / "__init__.py").is_file():
                names.add(entry.name)
    except OSError:
        pass
    return names


def _walk_required_imports(node: ast.AST, found: Set[str]) -> None:
    """Collect top-level imports while skipping optional imports guarded by try/except."""
    if isinstance(node, ast.Try) and node.handlers:
        # Still inspect orelse/finalbody, but treat node.body imports as optional
        for sub in node.orelse + node.finalbody:
            _walk_required_imports(sub, found)
        return
    if isinstance(node, ast.Import):
        for alias in node.names:
            found.add(alias.name.split(".")[0])
        return
    if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
        found.add(node.module.split(".")[0])
        return
    for child in ast.iter_child_nodes(node):
        _walk_required_imports(child, found)


def _detect_python_third_party_packages(py_files: List[Path], app_dir: Path) -> List[str]:
    stdlib = _stdlib_module_names()
    local_mods = {p.stem for p in py_files}
    try:
        for child in app_dir.iterdir():
            if child.is_dir() and (child / "__init__.py").is_file():
                local_mods.add(child.name)
            elif child.is_file() and child.suffix == ".py":
                local_mods.add(child.stem)
    except OSError:
        pass

    raw_imports: Set[str] = set()
    for pf in py_files[:50]:
        txt = _read_text_safe(pf)
        if not txt:
            continue
        try:
            tree = ast.parse(txt)
            _walk_required_imports(tree, raw_imports)
        except SyntaxError:
            pass

    pkgs: List[str] = []
    for mod in sorted(raw_imports):
        if mod in stdlib or mod in local_mods or mod.startswith("_"):
            continue
        mapped = _IMPORT_TO_PYPI.get(mod.lower(), mod.lower())
        if mapped not in pkgs:
            pkgs.append(mapped)
    return pkgs


def _analyze_node_dir(project_dir: Path, app_dir: Path, files_in_dir: List[Path]) -> Optional[Dict[str, Any]]:
    rel_subdir = "" if app_dir == project_dir else str(app_dir.relative_to(project_dir))
    names_lower = {p.name.lower(): p for p in files_in_dir}
    js_files = [p for p in files_in_dir if p.suffix.lower() in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx")]
    if "package.json" not in names_lower and not js_files:
        return None

    pkg_data: Dict[str, Any] = {}
    dep_files: List[str] = []
    issues: List[str] = []

    if "package.json" in names_lower:
        pkg_path = names_lower["package.json"]
        dep_files.append(_rel(project_dir, pkg_path))
        try:
            pkg_data = json.loads(_read_text_safe(pkg_path) or "{}")
        except json.JSONDecodeError as exc:
            issues.append(f"Invalid JSON in package.json: {exc}")

    # Package manager detection
    pm = "npm"
    if "pnpm-lock.yaml" in names_lower:
        pm = "pnpm"
        dep_files.append(_rel(project_dir, names_lower["pnpm-lock.yaml"]))
    elif "yarn.lock" in names_lower:
        pm = "yarn"
        dep_files.append(_rel(project_dir, names_lower["yarn.lock"]))
    elif "bun.lock" in names_lower or "bun.lockb" in names_lower:
        pm = "bun"
        lf = names_lower.get("bun.lock") or names_lower.get("bun.lockb")
        if lf:
            dep_files.append(_rel(project_dir, lf))
    elif "package-lock.json" in names_lower:
        dep_files.append(_rel(project_dir, names_lower["package-lock.json"]))

    all_deps = {}
    all_deps.update(pkg_data.get("dependencies") or {})
    all_deps.update(pkg_data.get("devDependencies") or {})
    dep_names = sorted(all_deps.keys())
    scripts = pkg_data.get("scripts") or {}

    # Detect framework
    framework = "nodejs"
    is_web_app = False
    detected_port = 3000

    if "next" in all_deps or any(n.startswith("next.config.") for n in names_lower):
        framework = "nextjs"
        is_web_app = True
    elif "vite" in all_deps or any(n.startswith("vite.config.") for n in names_lower):
        framework = "vite"
        is_web_app = True
        detected_port = 4173
    elif "@nestjs/core" in all_deps or "nest-cli.json" in names_lower:
        framework = "nestjs"
        is_web_app = True
    elif "react-scripts" in all_deps or ("react" in all_deps and "build" in scripts):
        framework = "react"
        is_web_app = True
    elif "express" in all_deps:
        framework = "express"
        is_web_app = True
    elif any(k in all_deps for k in ("fastify", "koa", "hono", "@hapi/hapi")):
        framework = "node-web"
        is_web_app = True

    install_cmd = {
        "npm": "npm install --no-audit --no-fund",
        "pnpm": "pnpm install",
        "yarn": "yarn install",
        "bun": "bun install",
    }.get(pm, "npm install") if "package.json" in names_lower else ""

    build_cmd = ""
    if "build" in scripts:
        build_cmd = f"{pm} run build" if pm != "npm" else "npm run build"

    entry_candidates: List[Dict[str, Any]] = []
    if framework == "nextjs":
        if "start" in scripts:
            entry_candidates.append({
                "file": "package.json#scripts.start",
                "framework": "nextjs",
                "start_command": f"{pm} run start -- -p $PORT -H 0.0.0.0" if pm != "npm" else "npx next start -p $PORT -H 0.0.0.0",
                "is_web_app": True,
                "priority": 100,
            })
    elif framework == "vite":
        if "preview" in scripts:
            entry_candidates.append({
                "file": "package.json#scripts.preview",
                "framework": "vite",
                "start_command": f"{pm} run preview -- --host 0.0.0.0 --port $PORT",
                "is_web_app": True,
                "priority": 95,
            })
        elif "dev" in scripts:
            entry_candidates.append({
                "file": "package.json#scripts.dev",
                "framework": "vite",
                "start_command": f"{pm} run dev -- --host 0.0.0.0 --port $PORT",
                "is_web_app": True,
                "priority": 85,
            })
    elif "start" in scripts:
        entry_candidates.append({
            "file": "package.json#scripts.start",
            "framework": framework,
            "start_command": f"{pm} start" if pm in ("npm", "yarn") else f"{pm} run start",
            "is_web_app": is_web_app or True,
            "priority": 95,
        })

    main_field = pkg_data.get("main")
    if isinstance(main_field, str) and (app_dir / main_field).is_file():
        entry_candidates.append({
            "file": main_field,
            "framework": framework,
            "start_command": f"node {main_field}",
            "is_web_app": is_web_app,
            "priority": 80,
        })

    for jf in sorted(js_files, key=lambda p: (0 if p.name in ("server.js", "app.js", "index.js", "main.js", "server.ts", "index.ts") else 1, p.name)):
        rel_f = _rel(app_dir, jf)
        txt = _read_text_safe(jf)
        web_hint = any(k in txt for k in ("http.createServer", "express(", "fastify(", "app.listen(", "createServer("))
        if web_hint:
            is_web_app = True
            if framework == "nodejs" and "express" in txt:
                framework = "express"
        runner = "npx ts-node" if jf.suffix.lower() == ".ts" else "node"
        prio = 70 if jf.name in ("server.js", "app.js", "index.js", "main.js") else 30
        if web_hint:
            prio += 10
        entry_candidates.append({
            "file": rel_f,
            "framework": framework,
            "start_command": f"{runner} {rel_f}",
            "is_web_app": web_hint or is_web_app,
            "priority": prio,
        })

    entry_candidates.sort(key=lambda c: c["priority"], reverse=True)
    primary = entry_candidates[0] if entry_candidates else None
    node_ver = str((pkg_data.get("engines") or {}).get("node") or "20")

    return {
        "language": "typescript" if any(p.suffix == ".ts" for p in js_files) or "tsconfig.json" in names_lower else "javascript",
        "framework": framework,
        "runtime_version": node_ver,
        "package_manager": pm,
        "working_subdir": rel_subdir,
        "entry_point": primary["file"] if primary else "",
        "entry_point_options": entry_candidates,
        "is_web_app": is_web_app or (primary["is_web_app"] if primary else False),
        "dependency_files": dep_files,
        "dependencies": dep_names,
        "install_command": install_cmd,
        "build_command": build_cmd,
        "start_command": primary["start_command"] if primary else "",
        "detected_port": detected_port if is_web_app else None,
        "issues": issues,
    }


def _analyze_other_dir(project_dir: Path, app_dir: Path, files_in_dir: List[Path]) -> Optional[Dict[str, Any]]:
    rel_subdir = "" if app_dir == project_dir else str(app_dir.relative_to(project_dir))
    names_lower = {p.name.lower(): p for p in files_in_dir}
    exts = {p.suffix.lower() for p in files_in_dir}

    if ".php" in exts or "composer.json" in names_lower:
        entry = "index.php" if "index.php" in names_lower else next((p.name for p in files_in_dir if p.suffix.lower() == ".php"), "")
        return {
            "language": "php",
            "framework": "php",
            "runtime_version": "8.2",
            "package_manager": "composer" if "composer.json" in names_lower else "none",
            "working_subdir": rel_subdir,
            "entry_point": entry,
            "entry_point_options": [{"file": entry, "framework": "php", "start_command": "php -S 0.0.0.0:$PORT", "is_web_app": True, "priority": 80}] if entry else [],
            "is_web_app": True,
            "dependency_files": [_rel(project_dir, names_lower["composer.json"])] if "composer.json" in names_lower else [],
            "dependencies": [],
            "install_command": "composer install --no-interaction" if "composer.json" in names_lower else "",
            "build_command": "",
            "start_command": "php -S 0.0.0.0:$PORT",
            "detected_port": 8080,
            "issues": [],
        }

    if ".go" in exts or "go.mod" in names_lower:
        entry = "main.go" if "main.go" in names_lower else next((p.name for p in files_in_dir if p.suffix.lower() == ".go"), "")
        return {
            "language": "go",
            "framework": "go",
            "runtime_version": "1.22",
            "package_manager": "go",
            "working_subdir": rel_subdir,
            "entry_point": entry,
            "entry_point_options": [{"file": entry, "framework": "go", "start_command": "./app_bin", "is_web_app": True, "priority": 80}],
            "is_web_app": True,
            "dependency_files": [_rel(project_dir, names_lower["go.mod"])] if "go.mod" in names_lower else [],
            "dependencies": [],
            "install_command": "go mod download" if "go.mod" in names_lower else "",
            "build_command": f"go build -o app_bin {entry or '.'}",
            "start_command": "./app_bin",
            "detected_port": 8080,
            "issues": [],
        }

    if ".java" in exts or "pom.xml" in names_lower or "build.gradle" in names_lower:
        entry = next((p.name for p in files_in_dir if p.suffix.lower() == ".java"), "")
        dep_f = [n for n in ("pom.xml", "build.gradle") if n in names_lower]
        return {
            "language": "java",
            "framework": "java",
            "runtime_version": "17",
            "package_manager": "maven" if "pom.xml" in names_lower else ("gradle" if "build.gradle" in names_lower else "javac"),
            "working_subdir": rel_subdir,
            "entry_point": entry or (dep_f[0] if dep_f else ""),
            "entry_point_options": [],
            "is_web_app": bool(dep_f),
            "dependency_files": [_rel(project_dir, names_lower[n]) for n in dep_f],
            "dependencies": [],
            "install_command": "",
            "build_command": "mvn package -DskipTests" if "pom.xml" in names_lower else (f"javac {entry}" if entry else ""),
            "start_command": f"java {Path(entry).stem}" if entry and not dep_f else "",
            "detected_port": 8080 if dep_f else None,
            "issues": [],
        }

    if ".rb" in exts or "gemfile" in names_lower:
        entry = next((p.name for p in files_in_dir if p.suffix.lower() == ".rb"), "")
        return {
            "language": "ruby",
            "framework": "rack" if "config.ru" in names_lower else "ruby",
            "runtime_version": "3.x",
            "package_manager": "bundler" if "gemfile" in names_lower else "none",
            "working_subdir": rel_subdir,
            "entry_point": entry or ("config.ru" if "config.ru" in names_lower else ""),
            "entry_point_options": [{"file": entry, "framework": "ruby", "start_command": f"ruby {entry}", "is_web_app": False, "priority": 70}] if entry else [],
            "is_web_app": "config.ru" in names_lower,
            "dependency_files": [_rel(project_dir, names_lower["gemfile"])] if "gemfile" in names_lower else [],
            "dependencies": [],
            "install_command": "bundle install" if "gemfile" in names_lower else "",
            "build_command": "",
            "start_command": "rackup -o 0.0.0.0 -p $PORT" if "config.ru" in names_lower else (f"ruby {entry}" if entry else ""),
            "detected_port": 9292 if "config.ru" in names_lower else None,
            "issues": [],
        }

    if ".html" in exts or "index.html" in names_lower:
        entry = "index.html" if "index.html" in names_lower else next((p.name for p in files_in_dir if p.suffix.lower() == ".html"), "")
        return {
            "language": "html",
            "framework": "static-site",
            "runtime_version": "static",
            "package_manager": "none",
            "working_subdir": rel_subdir,
            "entry_point": entry,
            "entry_point_options": [{"file": entry, "framework": "static-site", "start_command": "python3 -m http.server $PORT --bind 0.0.0.0", "is_web_app": True, "priority": 60}],
            "is_web_app": True,
            "dependency_files": [],
            "dependencies": [],
            "install_command": "",
            "build_command": "",
            "start_command": "python3 -m http.server $PORT --bind 0.0.0.0",
            "detected_port": 8080,
            "issues": [],
        }

    if ".sh" in exts:
        entry = next((p.name for p in files_in_dir if p.suffix.lower() == ".sh"), "")
        return {
            "language": "shell",
            "framework": "bash",
            "runtime_version": "sh",
            "package_manager": "none",
            "working_subdir": rel_subdir,
            "entry_point": entry,
            "entry_point_options": [{"file": entry, "framework": "bash", "start_command": f"sh {entry}", "is_web_app": False, "priority": 40}],
            "is_web_app": False,
            "dependency_files": [],
            "dependencies": [],
            "install_command": "",
            "build_command": "",
            "start_command": f"sh {entry}",
            "detected_port": None,
            "issues": [],
        }

    return None


def _rel(base: Path, target: Path) -> str:
    try:
        return str(target.relative_to(base))
    except ValueError:
        return target.name


def scan_project(project_dir: Path) -> Dict[str, Any]:
    """Perform a deep recursive scan of project_dir and generate full analysis report."""
    project_dir = project_dir.resolve()
    all_files: List[Path] = []
    dir_map: Dict[Path, List[Path]] = {}
    ext_counts: Dict[str, int] = {}
    total_bytes = 0
    max_depth = 0

    for root, dirs, files in os.walk(project_dir):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        cur_dir = Path(root)
        depth = len(cur_dir.relative_to(project_dir).parts)
        if depth > max_depth:
            max_depth = depth
        items: List[Path] = []
        for fn in sorted(files):
            fp = cur_dir / fn
            items.append(fp)
            all_files.append(fp)
            ext = fp.suffix.lower() or "(no-ext)"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
            try:
                total_bytes += fp.stat().st_size
            except OSError:
                pass
        if items:
            dir_map[cur_dir] = items

    # Collect Dockerfiles, env requirements, and DB references across all dirs
    docker_files: List[str] = []
    env_required: Set[str] = set()
    env_example_files: List[str] = []
    db_detected: Set[str] = set()

    for fp in all_files:
        low = fp.name.lower()
        if low in _DOCKER_FILES:
            docker_files.append(_rel(project_dir, fp))
        if low in (".env", ".env.example", ".env.template", ".env.sample"):
            env_example_files.append(_rel(project_dir, fp))
            for line in _read_text_safe(fp).splitlines():
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k = s.split("=", 1)[0].strip()
                    if k:
                        env_required.add(k)

        if fp.suffix.lower() in (".py", ".js", ".ts", ".mjs", ".cjs", ".json", ".toml", ".yml", ".yaml"):
            txt = _read_text_safe(fp)
            for m in _ENV_PY_RE.findall(txt):
                env_required.add(m)
            for m in _ENV_PY_BRACKET_RE.findall(txt):
                env_required.add(m)
            for m in _ENV_JS_RE.findall(txt):
                env_required.add(m)
            low_txt = txt.lower()
            for db_kw, db_label in (
                ("psycopg", "PostgreSQL"), ("asyncpg", "PostgreSQL"), ("pg", "PostgreSQL"),
                ("sqlalchemy", "SQLAlchemy"), ("sqlite3", "SQLite"), ("pymongo", "MongoDB"),
                ("mongoose", "MongoDB"), ("prisma", "Prisma"), ("mysql", "MySQL"),
                ("redis", "Redis"), ("database_url", "DATABASE_URL"),
            ):
                if db_kw in low_txt:
                    db_detected.add(db_label)

    env_required.discard("PATH")
    env_required.discard("HOME")
    env_required.discard("NODE_ENV")

    # Detect applications in root and nested directories
    sub_apps: List[Dict[str, Any]] = []
    for d, flist in sorted(dir_map.items(), key=lambda kv: len(kv[0].parts)):
        py_res = _analyze_python_dir(project_dir, d, flist)
        if py_res:
            sub_apps.append(py_res)
        js_res = _analyze_node_dir(project_dir, d, flist)
        if js_res:
            sub_apps.append(js_res)
        if not py_res and not js_res:
            other_res = _analyze_other_dir(project_dir, d, flist)
            if other_res:
                sub_apps.append(other_res)

    # Deduplicate/merge if root has no files but nested directory contains the actual app
    # Rank primary app: prefer root or shallowest web app with manifest
    def _app_score(a: Dict[str, Any]) -> Tuple[int, int, int]:
        has_manifest = 1 if a["dependency_files"] else 0
        is_web = 1 if a["is_web_app"] else 0
        depth = 0 if not a["working_subdir"] else len(Path(a["working_subdir"]).parts)
        return (is_web + has_manifest, -depth, 1 if a["entry_point"] else 0)

    sub_apps.sort(key=_app_score, reverse=True)
    primary = sub_apps[0] if sub_apps else None

    # Monorepo / multi-app / frontend+backend separation detection
    root_pkg = project_dir / "package.json"
    is_monorepo = False
    if root_pkg.is_file():
        try:
            if "workspaces" in json.loads(_read_text_safe(root_pkg) or "{}"):
                is_monorepo = True
        except Exception:
            pass
    if (project_dir / "pnpm-workspace.yaml").is_file() or (project_dir / "turbo.json").is_file():
        is_monorepo = True
    if len(sub_apps) > 1:
        is_monorepo = True

    langs_present = {a["language"] for a in sub_apps}
    frameworks_present = {a["framework"] for a in sub_apps}
    fe_fw = {"nextjs", "react", "vite", "static-site"}
    be_fw = {"fastapi", "flask", "django", "express", "nestjs", "node-web", "go", "php"}
    frontend_backend_sep = bool(frameworks_present & fe_fw) and bool(frameworks_present & be_fw)

    # Check runtime availability and missing requirements
    avail = _which_available()
    missing_reqs: List[str] = []
    potential_issues: List[str] = []

    if primary:
        potential_issues.extend(primary.get("issues", []))
        lang = primary["language"]
        pm = primary.get("package_manager", "")
        if lang == "python" and not avail["python3"]:
            missing_reqs.append("Python 3 runtime is not installed on this host.")
        elif lang in ("javascript", "typescript"):
            if not avail["node"]:
                missing_reqs.append("Node.js runtime is missing in the local environment (required to run JS/TS locally without Docker).")
            if pm in ("pnpm", "yarn", "bun") and not avail.get(pm):
                missing_reqs.append(f"Package manager '{pm}' is not installed locally.")
        elif lang == "go" and not avail["go"]:
            missing_reqs.append("Go toolchain ('go') is not installed on this host.")
        elif lang == "php" and not avail["php"]:
            missing_reqs.append("PHP CLI ('php') is not installed on this host.")
        elif lang == "java" and not avail["java"]:
            missing_reqs.append("Java JDK ('java'/'javac') is not installed on this host.")
        elif lang == "ruby" and not avail["ruby"]:
            missing_reqs.append("Ruby runtime ('ruby') is not installed on this host.")
    else:
        potential_issues.append("No recognized runnable entry point or project manifest detected.")
        missing_reqs.append("Unsupported or empty project structure.")

    if docker_files and not avail["docker"]:
        potential_issues.append(
            "Dockerfile/compose detected, but Docker daemon is not available in current environment; using fallback runtime detection."
        )

    security_scan = scan_suspicious_content(project_dir)
    if security_scan["blocked"]:
        potential_issues.append("CRITICAL security risk detected during static scan; execution is blocked until resolved.")

    return {
        "detected_language": primary["language"] if primary else "unknown",
        "framework": primary["framework"] if primary else "unknown",
        "runtime_version": primary["runtime_version"] if primary else "",
        "package_manager": primary["package_manager"] if primary else "",
        "working_subdir": primary["working_subdir"] if primary else "",
        "entry_point": primary["entry_point"] if primary else "",
        "entry_point_options": primary["entry_point_options"] if primary else [],
        "is_web_app": primary["is_web_app"] if primary else False,
        "dependency_files": primary["dependency_files"] if primary else [],
        "dependencies": primary["dependencies"] if primary else [],
        "inferred_packages": primary.get("inferred_packages", []) if primary else [],
        "install_command": primary["install_command"] if primary else "",
        "build_command": primary["build_command"] if primary else "",
        "start_command": primary["start_command"] if primary else "",
        "detected_port": primary["detected_port"] if primary else None,
        "env_requirements": sorted(env_required),
        "env_files": env_example_files,
        "database_config": sorted(db_detected),
        "docker_files": docker_files,
        "monorepo": is_monorepo,
        "frontend_backend_separation": frontend_backend_sep,
        "sub_applications": sub_apps,
        "potential_issues": potential_issues,
        "missing_requirements": missing_reqs,
        "available_local_runtimes": {k: bool(v) for k, v in avail.items()},
        "security_scan": security_scan,
        "file_stats": {
            "total_files": len(all_files),
            "total_bytes": total_bytes,
            "max_depth": max_depth,
            "extensions": ext_counts,
        },
    }
