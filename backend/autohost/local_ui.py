"""Built-in full-featured SaaS Console UI served in zero-dependency local mode."""

LOCAL_CONSOLE_HTML = r"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AutoHost — Upload. Detect. Install. Run. Deploy.</title>
<style>
  :root {
    --bg: #000000;
    --bg-card: #191919;
    --bg-panel: #191919;
    --bg-elevated: #303030;
    --border: rgba(180, 180, 180, 0.24);
    --text: #eeeeee;
    --text-muted: #7b7b7b;
    --accent: #eeeeee;
    --accent-2: #b4b4b4;
    --green: #eeeeee;
    --yellow: #b4b4b4;
    --red: #b4b4b4;
    --radius: 24px;
  }
  html.light {
    --bg: #f4f6fb;
    --bg-card: rgba(255, 255, 255, 0.92);
    --bg-panel: #ffffff;
    --bg-elevated: #f1f5f9;
    --border: rgba(15, 23, 42, 0.12);
    --text: #0f172a;
    --text-muted: #475569;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
  }
  .app-shell { display: flex; min-height: 100vh; }
  .sidebar {
    width: 248px;
    background: var(--bg-panel);
    border-right: 1px solid var(--border);
    padding: 20px 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    position: sticky;
    top: 0;
    height: 100vh;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 10px 18px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 10px;
  }
  .brand-logo {
    width: 34px; height: 34px; border-radius: 10px;
    background: #eeeeee;
    border: 1px solid var(--border);
    display: grid; place-items: center; font-weight: 700; color: #050505;
  }
  .brand h1 { font-size: 17px; font-weight: 600; letter-spacing: -0.02em; }
  .brand small { display: block; font-size: 11px; color: var(--text-muted); }
  .nav-btn {
    display: flex; align-items: center; gap: 10px;
    width: 100%; text-align: left; padding: 10px 12px;
    border-radius: 10px; border: 1px solid transparent; background: transparent;
    color: var(--text-muted); font-size: 13.5px; font-weight: 500;
    cursor: pointer; transition: all .18s ease;
  }
  .nav-btn:hover { background: var(--bg-elevated); color: var(--text); }
  .nav-btn.active {
    background: #303030;
    color: #eeeeee;
    border: 1px solid #b4b4b4;
  }
  .main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .topbar {
    height: 62px; border-bottom: 1px solid var(--border);
    background: #000000;
    padding: 0 24px; display: flex; align-items: center; justify-content: space-between;
    position: sticky; top: 0; z-index: 20;
  }
  .content { padding: 24px; max-width: 1400px; width: 100%; margin: 0 auto; animation: fadeIn .25s ease; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
  .grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 22px; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 18px; }
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    transition: border-color .2s;
  }
  .card:hover { border-color: #b4b4b4; }
  .stat-label { font-size: 12px; color: var(--text-muted); text-transform: uppercase; letter-spacing: .05em; }
  .stat-val { font-size: 28px; font-weight: 600; margin-top: 6px; letter-spacing: -0.02em; }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 8px 14px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--bg-elevated); color: var(--text); font-size: 13px; font-weight: 500;
    cursor: pointer; transition: all .15s ease; text-decoration: none;
  }
  .btn:hover { border-color: #b4b4b4; color: #eeeeee; }
  .btn-primary { background: #eeeeee; border-color: #eeeeee; color: #050505; border-radius: 9999px; font-weight: 600; }
  .btn-primary:hover { background: #ffffff; color: #050505; }
  .btn-success { background: #303030; border-color: #b4b4b4; color: #eeeeee; }
  .btn-danger { background: #191919; border-color: #606060; color: #b4b4b4; }
  .btn-danger:hover { border-color: #eeeeee; color: #eeeeee; }
  .btn-sm { padding: 5px 10px; font-size: 12px; border-radius: 8px; }
  .badge {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 3px 9px; border-radius: 9999px; font-size: 11.5px; font-weight: 500;
    border: 1px solid var(--border); background: var(--bg-elevated); color: var(--text);
  }
  .badge-running { background: #303030; color: #eeeeee; border-color: #b4b4b4; }
  .badge-stopped { background: #191919; color: var(--text-muted); border-color: #606060; }
  .badge-failed, .badge-crashed { background: #191919; color: #eeeeee; border-color: #b4b4b4; }
  .badge-installing, .badge-building, .badge-recovering, .badge-scanning {
    background: #303030; color: #bfbfbf; border-color: #7b7b7b;
  }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
  .dot.pulse { animation: pulse 1.4s infinite; }
  @keyframes pulse { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: .45; transform: scale(1.3); } }
  input, select, textarea {
    width: 100%; padding: 9px 12px; border-radius: 10px;
    border: 1px solid var(--border); background: var(--bg-elevated);
    color: var(--text); font-size: 13.5px; outline: none;
  }
  input:focus, select:focus, textarea:focus { border-color: #eeeeee; }
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th, td { text-align: left; padding: 11px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--text-muted); font-weight: 600; font-size: 12px; text-transform: uppercase; }
  .dropzone {
    border: 1px dashed #b4b4b4; border-radius: 24px;
    padding: 38px 24px; text-align: center; cursor: pointer;
    background: #191919; transition: all .2s;
  }
  .dropzone.drag { background: #303030; border-color: #eeeeee; }
  .progress-wrap { height: 8px; background: var(--bg-elevated); border-radius: 9999px; overflow: hidden; margin: 10px 0; }
  .progress-bar { height: 100%; width: 0%; background: #eeeeee; transition: width .15s; }
  .terminal {
    background: #000000; color: #eeeeee; border: 1px solid var(--border);
    border-radius: 16px; padding: 14px; font-family: "JetBrains Mono", "Fira Code", monospace;
    font-size: 12.3px; line-height: 1.55; height: 390px; overflow-y: auto;
  }
  .log-INFO { color: #eeeeee; }
  .log-WARNING { color: #bfbfbf; }
  .log-ERROR { color: #b4b4b4; }
  .log-DEBUG { color: #7b7b7b; }
  .tabs { display: flex; gap: 6px; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 18px; flex-wrap: wrap; }
  .toast-box { position: fixed; bottom: 20px; right: 20px; display: flex; flex-direction: column; gap: 8px; z-index: 99; }
  .toast { padding: 11px 16px; border-radius: 10px; background: var(--bg-panel); border: 1px solid #b4b4b4; font-size: 13px; }
  .file-tree-item { padding: 5px 8px; border-radius: 6px; cursor: pointer; font-size: 13px; display: flex; justify-content: space-between; }
  .file-tree-item:hover { background: var(--bg-elevated); }
  .auth-wrap { min-height: 100vh; display: grid; place-items: center; padding: 24px; background: #000000; }
  .auth-card { width: 100%; max-width: 420px; }
  .hidden { display: none !important; }
  .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
  .between { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
  .mt-2 { margin-top: 8px; } .mt-3 { margin-top: 14px; } .mb-2 { margin-bottom: 8px; } .mb-3 { margin-bottom: 16px; }
</style>
</head>
<body>
<div id="authView" class="auth-wrap hidden">
  <div class="card auth-card">
    <div class="brand" style="border:none;padding:0;margin-bottom:16px">
      <div class="brand-logo">A</div>
      <div><h1>AutoHost</h1><small>Upload. Detect. Install. Run. Deploy.</small></div>
    </div>
    <p class="mb-2" style="font-size:12px;color:var(--text-muted)">Admin &amp; issued accounts only. Public sign-up is disabled.</p>
    <form id="authForm" onsubmit="submitAuth(event)">
      <div class="mb-2">
        <label class="stat-label">User ID or Email</label>
        <input id="authEmail" type="text" required placeholder="sahil or sahil@autohost.local" />
      </div>
      <div class="mb-3">
        <label class="stat-label">Password</label>
        <input id="authPassword" type="password" required placeholder="••••••••" />
      </div>
      <button class="btn btn-primary" style="width:100%" type="submit" id="authSubmitBtn">Sign In</button>
    </form>
  </div>
</div>

<div id="appView" class="app-shell hidden">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-logo">A</div>
      <div><h1>AutoHost</h1><small>Universal Auto Hosting</small></div>
    </div>
    <button class="nav-btn active" data-view="overview" onclick="nav('overview')">Overview</button>
    <button class="nav-btn" data-view="projects" onclick="nav('projects')">My Projects</button>
    <button class="nav-btn" data-view="hosting" onclick="nav('hosting')">Website Hosting</button>
    <button class="nav-btn" data-view="upload" onclick="nav('upload')">Upload Project</button>
    <button class="nav-btn" data-view="deployments" onclick="nav('deployments')">Deployments</button>
    <button class="nav-btn" data-view="logs" onclick="nav('logs')">Logs</button>
    <button class="nav-btn" data-view="analytics" onclick="nav('analytics')">Analytics</button>
    <button class="nav-btn" data-view="settings" onclick="nav('settings')">Settings</button>
    <button class="nav-btn" data-view="docs" onclick="nav('docs')">Documentation</button>
    <button class="nav-btn hidden" id="navAdminBtn" data-view="admin" onclick="nav('admin')">Admin Panel</button>
    <div style="margin-top:auto;padding-top:12px;border-top:1px solid var(--border)">
      <div id="userChip" style="font-size:12.5px;margin-bottom:8px;color:var(--text-muted)"></div>
      <div class="row">
        <button class="btn btn-sm" onclick="toggleTheme()">Theme</button>
        <button class="btn btn-sm btn-danger" onclick="logout()">Logout</button>
      </div>
    </div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div class="row">
        <strong id="pageTitle">Overview</strong>
        <span id="engineBadge" class="badge"></span>
      </div>
      <div class="row">
        <button class="btn btn-sm btn-success" onclick="bulkRecovery('start-all')">Start All</button>
        <button class="btn btn-sm" onclick="bulkRecovery('restart-all')">Restart All</button>
        <button class="btn btn-sm btn-danger" onclick="bulkRecovery('stop-all')">Stop All</button>
        <button class="btn btn-sm btn-primary" onclick="nav('upload')">+ Upload Project</button>
      </div>
    </header>
    <div id="viewContainer" class="content"></div>
  </main>
</div>

<div id="toastBox" class="toast-box"></div>

<script>
const state = {
  token: localStorage.getItem('autohost_token') || '',
  user: null,
  view: 'overview',
  authMode: 'login',
  selectedProjectId: null,
  projectTab: 'overview',
  logPaused: false,
  logSource: null,
  activeUploadXhr: null,
  lastUploadFiles: null,
};

function toast(msg, isErr=false) {
  const box = document.getElementById('toastBox');
  const el = document.createElement('div');
  el.className = 'toast';
  el.style.borderColor = isErr ? 'rgba(239,68,68,.5)' : 'rgba(99,102,241,.45)';
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

async function api(path, opts={}) {
  const headers = Object.assign({}, opts.headers || {});
  if (state.token) headers['Authorization'] = 'Bearer ' + state.token;
  if (opts.json !== undefined) {
    headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(opts.json);
    delete opts.json;
  }
  const res = await fetch(path, Object.assign({}, opts, { headers }));
  if (res.status === 401 && !path.startsWith('/api/auth/')) {
    logout(true);
    throw new Error('Session expired');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}

function toggleTheme() {
  document.documentElement.classList.toggle('light');
}

async function submitAuth(e) {
  e.preventDefault();
  const email = document.getElementById('authEmail').value;
  const password = document.getElementById('authPassword').value;
  try {
    const data = await api('/api/auth/login', { method: 'POST', json: { email, password } });
    state.token = data.token;
    state.user = data.user;
    localStorage.setItem('autohost_token', state.token);
    enterApp();
  } catch (err) { toast(err.message, true); }
}

async function logout(silent=false) {
  if (!silent && state.token) {
    try { await api('/api/auth/logout', { method: 'POST' }); } catch {}
  }
  state.token = '';
  state.user = null;
  localStorage.removeItem('autohost_token');
  if (state.logSource) { state.logSource.close(); state.logSource = null; }
  document.getElementById('appView').classList.add('hidden');
  document.getElementById('authView').classList.remove('hidden');
}

async function boot() {
  if (!state.token) {
    document.getElementById('authView').classList.remove('hidden');
    return;
  }
  try {
    const me = await api('/api/auth/me');
    state.user = me.user;
    enterApp();
  } catch {
    logout(true);
  }
}

function enterApp() {
  document.getElementById('authView').classList.add('hidden');
  document.getElementById('appView').classList.remove('hidden');
  document.getElementById('userChip').innerHTML = `<strong>${esc(state.user.username)}</strong><br>${esc(state.user.email)}`;
  document.getElementById('navAdminBtn').classList.toggle('hidden', state.user.role !== 'admin');
  nav('overview');
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function fmtBytes(b) {
  b = Number(b || 0);
  if (b < 1024) return b + ' B';
  if (b < 1024*1024) return (b/1024).toFixed(1) + ' KB';
  return (b/(1024*1024)).toFixed(2) + ' MB';
}

function statusBadge(status) {
  const pulse = ['running','installing','building','recovering','scanning'].includes(status) ? 'pulse' : '';
  return `<span class="badge badge-${esc(status)}"><span class="dot ${pulse}"></span>${esc(status)}</span>`;
}

function nav(view, projectId=null) {
  if (state.logSource) { state.logSource.close(); state.logSource = null; }
  state.view = view;
  if (projectId) state.selectedProjectId = projectId;
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.view === view));
  const titles = {
    overview: 'Dashboard Overview', projects: 'My Projects', hosting: 'Website Hosting & Domains',
    project: 'Project Workspace', upload: 'Upload Project', deployments: 'Deployments',
    logs: 'Global Logs', analytics: 'Analytics', settings: 'Settings', docs: 'Documentation', admin: 'Admin Panel'
  };
  document.getElementById('pageTitle').textContent = titles[view] || 'AutoHost';
  renderView();
}

async function renderView() {
  const c = document.getElementById('viewContainer');
  c.innerHTML = '<div class="card">Loading...</div>';
  try {
    if (state.view === 'overview') await renderOverview(c);
    else if (state.view === 'projects') await renderProjects(c);
    else if (state.view === 'hosting') await renderWebsiteHosting(c);
    else if (state.view === 'upload') await renderUpload(c);
    else if (state.view === 'project') await renderProjectDetail(c, state.selectedProjectId);
    else if (state.view === 'deployments') await renderDeployments(c);
    else if (state.view === 'logs') await renderGlobalLogs(c);
    else if (state.view === 'analytics') await renderAnalytics(c);
    else if (state.view === 'settings') await renderSettings(c);
    else if (state.view === 'docs') renderDocs(c);
    else if (state.view === 'admin') await renderAdmin(c);
  } catch (err) {
    c.innerHTML = `<div class="card" style="border-color:var(--red)">Error: ${esc(err.message)}</div>`;
  }
}

async function renderOverview(c) {
  const d = await api('/api/dashboard/overview');
  document.getElementById('engineBadge').textContent = `Engine: ${d.runtime_engine} | Recovery: ${d.recovery.state}`;
  const s = d.stats;
  c.innerHTML = `
    <div class="grid-4">
      <div class="card"><div class="stat-label">Total Projects</div><div class="stat-val">${s.total_projects}</div></div>
      <div class="card"><div class="stat-label">Running</div><div class="stat-val" style="color:var(--green)">${s.running_projects}</div></div>
      <div class="card"><div class="stat-label">Stopped</div><div class="stat-val">${s.stopped_projects}</div></div>
      <div class="card"><div class="stat-label">Failed Deployments</div><div class="stat-val" style="color:var(--red)">${s.failed_deployments}</div></div>
      <div class="card"><div class="stat-label">Total Storage</div><div class="stat-val">${fmtBytes(s.total_storage_bytes)}</div></div>
      <div class="card"><div class="stat-label">Total Deployments</div><div class="stat-val">${s.total_deployments}</div></div>
    </div>
    <div class="card mb-3 between">
      <div>
        <strong>Project Recovery Manager</strong>
        <div style="font-size:12.5px;color:var(--text-muted)">
          Reconnected: ${d.recovery.reconnected} &middot; Restarted: ${d.recovery.restarted} &middot; Skipped manual: ${d.recovery.skipped_manual} &middot; Last scan: ${esc(d.recovery.last_scan_at || 'N/A')}
        </div>
      </div>
      <span class="badge badge-running">Auto-Recovery Active</span>
    </div>
    <div class="grid-2">
      <div class="card">
        <div class="between mb-2"><strong>Projects</strong><button class="btn btn-sm" onclick="nav('projects')">View All</button></div>
        <table><thead><tr><th>Name</th><th>Runtime</th><th>Status</th><th>Action</th></tr></thead><tbody>
          ${d.projects.map(p => `<tr>
            <td><a href="#" onclick="nav('project','${p.id}');return false" style="color:var(--accent-2);font-weight:600">${esc(p.name)}</a></td>
            <td>${esc(p.runtime)} / ${esc(p.framework)}</td>
            <td>${statusBadge(p.status)}</td>
            <td><button class="btn btn-sm" onclick="nav('project','${p.id}')">Open</button></td>
          </tr>`).join('') || '<tr><td colspan="4">No projects yet. Upload your first project!</td></tr>'}
        </tbody></table>
      </div>
      <div class="card">
        <div class="between mb-2"><strong>Recent Deployments</strong><button class="btn btn-sm" onclick="nav('deployments')">View All</button></div>
        <table><thead><tr><th>Project</th><th>Ver</th><th>Trigger</th><th>Status</th></tr></thead><tbody>
          ${d.recent_deployments.map(dep => `<tr>
            <td>${esc(dep.project_name)}</td>
            <td>v${dep.version}</td>
            <td>${esc(dep.trigger_type)}</td>
            <td>${statusBadge(dep.status)}</td>
          </tr>`).join('') || '<tr><td colspan="4">No deployments yet.</td></tr>'}
        </tbody></table>
      </div>
    </div>`;
}

async function renderProjects(c) {
  const d = await api('/api/projects');
  c.innerHTML = `<div class="card">
    <div class="between mb-3"><h3>My Projects (${d.projects.length})</h3><button class="btn btn-primary btn-sm" onclick="nav('upload')">+ New Upload</button></div>
    <table><thead><tr><th>Project</th><th>Runtime / Framework</th><th>Port</th><th>CPU / RAM</th><th>Status</th><th>Restarts</th><th>Actions</th></tr></thead><tbody>
      ${d.projects.map(p => `<tr>
        <td><a href="#" onclick="nav('project','${p.id}');return false" style="color:var(--accent-2);font-weight:600">${esc(p.name)}</a><br><small style="color:var(--text-muted)">${esc(p.slug)}</small></td>
        <td>${esc(p.runtime)} / ${esc(p.framework)}</td>
        <td>${p.port || '-'}</td>
        <td>${p.cpu_percent || 0}% / ${p.memory_mb || 0} MB</td>
        <td>${statusBadge(p.status)}</td>
        <td>${p.restart_count || 0}</td>
        <td class="row">
          <button class="btn btn-sm btn-primary" onclick="nav('project','${p.id}')">Open</button>
          ${p.status === 'running'
            ? `<button class="btn btn-sm" onclick="projAction('${p.id}','restart')">Restart</button><button class="btn btn-sm btn-danger" onclick="projAction('${p.id}','stop')">Stop</button>`
            : `<button class="btn btn-sm btn-success" onclick="projAction('${p.id}','deploy')">Deploy</button>`}
          ${p.preview_url && p.status === 'running' ? `<a class="btn btn-sm" href="${esc(p.preview_url)}" target="_blank">Preview</a>` : ''}
          <button class="btn btn-sm btn-danger" onclick="deleteProject('${p.id}')">Delete</button>
        </td>
      </tr>`).join('') || '<tr><td colspan="7">No projects found.</td></tr>'}
    </tbody></table></div>`;
}

async function projAction(id, act) {
  try {
    toast(`Running ${act}...`);
    await api(`/api/projects/${id}/${act}`, { method: 'POST', json: {} });
    toast(`${act} completed`);
    renderView();
  } catch (err) { toast(err.message, true); renderView(); }
}

async function deleteProject(id, purge=false) {
  const msg = purge
    ? 'Permanently delete this project AND purge its saved DB/env backup?'
    : 'Delete this project? (Runtime DB & env backup will be preserved if you re-upload with the same name.)';
  if (!confirm(msg)) return;
  try {
    await api(`/api/projects/${id}${purge ? '?purge=true' : ''}`, { method: 'DELETE' });
    toast('Project deleted');
    nav('projects');
  } catch (err) { toast(err.message, true); }
}

async function deleteUploadHistory(upId) {
  try {
    await api(`/api/uploads/history/${upId}`, { method: 'DELETE' });
    toast('Upload history item removed');
    renderView();
  } catch (err) { toast(err.message, true); }
}

async function bulkRecovery(action) {
  try {
    toast(`Running ${action}...`);
    await api(`/api/recovery/${action}`, { method: 'POST', json: {} });
    toast(`Completed ${action}`);
    renderView();
  } catch (err) { toast(err.message, true); }
}

async function renderUpload(c) {
  const [hist, projs] = await Promise.all([api('/api/uploads/history'), api('/api/projects')]);
  c.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h3 class="mb-2">Upload Code, Folder, or Archive</h3>
        <p style="font-size:13px;color:var(--text-muted);margin-bottom:14px">
          Supports .py, .js, .ts, .html, .php, .go, .java, .rb, .sh, .json, .zip, .tar, .tar.gz and complete project folders.
        </p>
        <div class="mb-2"><label class="stat-label">Project Name (optional)</label><input id="upName" placeholder="my-awesome-app" /></div>
        <div class="mb-2">
          <label class="stat-label">Website Domain / Site Name (optional, e.g. hosting or hosting.myurl)</label>
          <div class="row">
            <input id="upDomainName" placeholder="hosting.myurl or mysite" oninput="debouncedDomainCheck('upDomainName','upDomainStatus')" style="flex:1" />
            <button type="button" class="btn btn-sm" onclick="checkDomainInput('upDomainName','upDomainStatus')">Check Name</button>
          </div>
          <div id="upDomainStatus" style="font-size:12px;margin-top:5px"></div>
        </div>
        <div class="mb-2">
          <label class="stat-label">Target Project (Same DB / Update Existing)</label>
          <select id="upTargetProj">
            <option value="">Auto-match by name (or create new)</option>
            ${projs.projects.map(p => `<option value="${esc(p.id)}">${esc(p.name)} (${esc(p.status)} · keeps same DB & env)</option>`).join('')}
          </select>
        </div>
        <div class="row mb-3">
          <label style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
            <input type="checkbox" id="upAutoDeploy" checked style="width:auto" /> Auto-analyze & deploy immediately
          </label>
          <label style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
            <input type="checkbox" id="upUpdateSameDb" checked style="width:auto" /> Reuse same DB & env if same name exists
          </label>
        </div>
        <div style="margin-bottom:14px;padding:12px;border-radius:12px;border:1px solid var(--border);background:var(--bg)">
          <label class="stat-label">Import &amp; Run from GitHub URL</label>
          <div class="row" style="margin-top:6px">
            <input id="upGithubUrl" placeholder="https://github.com/owner/repo" style="flex:2" />
            <input id="upGithubBranch" placeholder="branch (optional)" style="flex:1" />
            <button type="button" class="btn btn-primary btn-sm" onclick="importGithubNow()">Clone &amp; Run</button>
          </div>
        </div>
        <div id="dropzone" class="dropzone">
          <div style="font-size:16px;font-weight:600">Drag & Drop ZIP, Files, or Project Folder Here</div>
          <div style="font-size:12.5px;color:var(--text-muted);margin-top:6px">Automatic deep scan, dependency installation & container isolation</div>
          <div class="row mt-3" style="justify-content:center">
            <button type="button" class="btn btn-primary btn-sm" onclick="document.getElementById('fileInput').click()">Browse Files / ZIP</button>
            <button type="button" class="btn btn-sm" onclick="document.getElementById('folderInput').click()">Upload Folder</button>
          </div>
          <input type="file" id="fileInput" multiple class="hidden" onchange="handleFilesSelected(this.files)" />
          <input type="file" id="folderInput" webkitdirectory directory multiple class="hidden" onchange="handleFilesSelected(this.files)" />
        </div>
        <div id="uploadProgWrap" class="hidden mt-3">
          <div class="between" style="font-size:12.5px">
            <span id="upStatusText">Uploading...</span>
            <span id="upSpeedText">0 MB/s</span>
          </div>
          <div class="progress-wrap"><div id="upBar" class="progress-bar"></div></div>
          <div class="row">
            <button class="btn btn-sm btn-danger" onclick="cancelUpload()">Cancel</button>
            <button class="btn btn-sm" onclick="retryUpload()">Retry</button>
          </div>
        </div>
      </div>
      <div class="card">
        <h3 class="mb-2">Upload History</h3>
        <table><thead><tr><th>File</th><th>Size</th><th>Status</th><th>When</th><th></th></tr></thead><tbody>
          ${hist.uploads.map(u => `<tr>
            <td>${esc(u.filename)}</td>
            <td>${fmtBytes(u.size_bytes)}</td>
            <td>${statusBadge(u.status === 'completed' ? 'running' : 'failed')}</td>
            <td style="font-size:12px">${esc(u.created_at.slice(0,19).replace('T',' '))}</td>
            <td><button class="btn btn-sm btn-danger" onclick="deleteUploadHistory('${u.id}')">Delete</button></td>
          </tr>`).join('') || '<tr><td colspan="5">No uploads yet.</td></tr>'}
        </tbody></table>
      </div>
    </div>`;

  const dz = document.getElementById('dropzone');
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
  dz.addEventListener('drop', e => {
    e.preventDefault(); dz.classList.remove('drag');
    if (e.dataTransfer.files.length) handleFilesSelected(e.dataTransfer.files);
  });
}

function handleFilesSelected(fileList) {
  if (!fileList || !fileList.length) return;
  state.lastUploadFiles = fileList;
  uploadFilesNow(fileList);
}

function uploadFilesNow(fileList) {
  const fd = new FormData();
  const name = document.getElementById('upName')?.value || '';
  const domainName = document.getElementById('upDomainName')?.value || '';
  const targetProj = document.getElementById('upTargetProj')?.value || '';
  const autoDeploy = document.getElementById('upAutoDeploy')?.checked ? 'true' : 'false';
  const updateSameDb = document.getElementById('upUpdateSameDb')?.checked ? 'true' : 'false';
  fd.append('name', name);
  fd.append('domain_name', domainName);
  fd.append('target_project_id', targetProj);
  fd.append('auto_deploy', autoDeploy);
  fd.append('async_deploy', 'true');
  fd.append('update_existing', updateSameDb);
  for (const f of fileList) {
    fd.append('files', f, f.name);
    fd.append('rel_paths', f.webkitRelativePath || f.name);
  }
  const wrap = document.getElementById('uploadProgWrap');
  const bar = document.getElementById('upBar');
  const statusEl = document.getElementById('upStatusText');
  const speedEl = document.getElementById('upSpeedText');
  wrap.classList.remove('hidden');

  const xhr = new XMLHttpRequest();
  state.activeUploadXhr = xhr;
  const t0 = performance.now();
  xhr.open('POST', '/api/projects/upload');
  xhr.setRequestHeader('Authorization', 'Bearer ' + state.token);
  xhr.upload.onprogress = e => {
    if (e.lengthComputable) {
      const pct = Math.round((e.loaded / e.total) * 100);
      const sec = Math.max((performance.now() - t0) / 1000, 0.05);
      const mbps = (e.loaded / (1024*1024)) / sec;
      bar.style.width = pct + '%';
      statusEl.textContent = `Uploading ${fmtBytes(e.loaded)} / ${fmtBytes(e.total)} (${pct}%)`;
      speedEl.textContent = `${mbps.toFixed(2)} MB/s`;
    }
  };
  xhr.onload = () => {
    try {
      const data = JSON.parse(xhr.responseText);
      if (xhr.status >= 200 && xhr.status < 300) {
        toast(data.deployment_queued ? 'Uploaded! Streaming live install & build logs...' : 'Project uploaded & analyzed!');
        if (data.deployment_queued) state.projectTab = 'terminal';
        nav('project', data.project.id);
      } else {
        statusEl.textContent = 'Error: ' + (data.error || xhr.status);
        toast(data.error || 'Upload failed', true);
      }
    } catch { toast('Invalid server response', true); }
  };
  xhr.onerror = () => { statusEl.textContent = 'Network error'; toast('Upload failed', true); };
  xhr.onabort = () => { statusEl.textContent = 'Upload cancelled'; };
  xhr.send(fd);
}
function cancelUpload() { if (state.activeUploadXhr) state.activeUploadXhr.abort(); }
function retryUpload() { if (state.lastUploadFiles) uploadFilesNow(state.lastUploadFiles); }

async function importGithubNow() {
  const github_url = (document.getElementById('upGithubUrl')?.value || '').trim();
  if (!github_url) { toast('Paste a GitHub URL first', true); return; }
  const branch = (document.getElementById('upGithubBranch')?.value || '').trim();
  const name = document.getElementById('upName')?.value || '';
  const domain_name = document.getElementById('upDomainName')?.value || '';
  const target_project_id = document.getElementById('upTargetProj')?.value || '';
  const auto_deploy = !!document.getElementById('upAutoDeploy')?.checked;
  const update_existing = !!document.getElementById('upUpdateSameDb')?.checked;
  toast('Cloning GitHub repo...');
  try {
    const data = await api('/api/projects/import-github', {
      method: 'POST',
      json: { github_url, branch, name, domain_name, target_project_id, auto_deploy, async_deploy: true, update_existing }
    });
    toast(data.deployment_queued ? 'Cloned! Streaming install & build logs...' : 'GitHub repo imported!');
    if (data.deployment_queued) state.projectTab = 'terminal';
    nav('project', data.project.id);
  } catch (err) { toast(err.message, true); }
}

async function renderProjectDetail(c, pid) {
  const data = await api(`/api/projects/${pid}`);
  const p = data.project;
  const a = p.analysis || {};
  const deps = data.deployments || [];
  const envs = data.env_vars || [];
  const tab = state.projectTab;

  c.innerHTML = `
    <div class="card mb-3 between">
      <div>
        <div class="row"><h2>${esc(p.name)}</h2>${statusBadge(p.status)}<span class="badge">${esc(p.runtime)} / ${esc(p.framework)}</span></div>
        <div style="font-size:12.5px;color:var(--text-muted);margin-top:4px">
          ID: <code>${esc(p.id)}</code> &middot; Port: <code>${p.port || '-'}</code> &middot; Policy: <code>${esc(p.restart_policy)}</code> &middot; Restarts: ${p.restart_count || 0}
        </div>
      </div>
      <div class="row">
        <button class="btn btn-sm" onclick="projAction('${p.id}','scan')">Re-Scan</button>
        <button class="btn btn-sm btn-success" onclick="projAction('${p.id}','deploy')">Deploy</button>
        <button class="btn btn-sm" onclick="projAction('${p.id}','rebuild')">Rebuild</button>
        <button class="btn btn-sm" onclick="projAction('${p.id}','restart')">Restart</button>
        <button class="btn btn-sm btn-danger" onclick="projAction('${p.id}','stop')">Stop</button>
        <a class="btn btn-sm" href="/api/projects/${p.id}/download?token=${encodeURIComponent(state.token)}">Download ZIP</a>
        <button class="btn btn-sm btn-danger" onclick="deleteProject('${p.id}')">Delete Project</button>
      </div>
    </div>
    <div class="tabs">
      ${['overview','terminal','files','env','preview','deployments','config'].map(t =>
        `<button class="btn btn-sm ${tab===t?'btn-primary':''}" onclick="state.projectTab='${t}';renderView()">${t.toUpperCase()}</button>`
      ).join('')}
    </div>
    <div id="projTabBody"></div>`;

  const body = document.getElementById('projTabBody');
  if (tab === 'overview') renderProjOverviewTab(body, p, a, deps);
  else if (tab === 'terminal') renderProjTerminalTab(body, p);
  else if (tab === 'files') await renderProjFilesTab(body, p);
  else if (tab === 'env') renderProjEnvTab(body, p, envs);
  else if (tab === 'preview') renderProjPreviewTab(body, p);
  else if (tab === 'deployments') renderProjDeploymentsTab(body, p, deps);
  else if (tab === 'config') renderProjConfigTab(body, p, a);
}

function renderProjOverviewTab(el, p, a, deps) {
  const lastDep = deps[0];
  const diag = lastDep?.diagnostics && lastDep.diagnostics.likely_cause ? lastDep.diagnostics : null;
  el.innerHTML = `
    ${diag ? `<div class="card mb-3" style="border-color:rgba(239,68,68,.5)">
      <h4 style="color:#f87171">Failure Diagnostics (${esc(diag.failed_step)})</h4>
      <p class="mt-2"><strong>Cause:</strong> ${esc(diag.likely_cause)}</p>
      <p class="mt-2"><strong>Suggested Fix:</strong> ${esc(diag.suggested_fix)}</p>
    </div>` : ''}
    <div class="grid-2">
      <div class="card">
        <h3 class="mb-2">Deep Scanner Report</h3>
        <table>
          <tr><th>Detected Language</th><td>${esc(a.detected_language || p.runtime)}</td></tr>
          <tr><th>Framework</th><td>${esc(a.framework || p.framework)}</td></tr>
          <tr><th>Runtime Version</th><td>${esc(a.runtime_version || '-')}</td></tr>
          <tr><th>Entry Point</th><td><code>${esc(p.entry_point || a.entry_point || '-')}</code></td></tr>
          <tr><th>Install Command</th><td><code>${esc(p.install_command || '-')}</code></td></tr>
          <tr><th>Build Command</th><td><code>${esc(p.build_command || '-')}</code></td></tr>
          <tr><th>Start Command</th><td><code>${esc(p.start_command || '-')}</code></td></tr>
          <tr><th>Dependency Files</th><td>${(a.dependency_files||[]).map(f=>`<code>${esc(f)}</code>`).join(', ') || 'None'}</td></tr>
          <tr><th>Dependencies</th><td>${(a.dependencies||[]).join(', ') || 'None'}</td></tr>
          <tr><th>Monorepo / Multi-app</th><td>${a.monorepo ? 'Yes (' + (a.sub_applications||[]).length + ' apps)' : 'No'}</td></tr>
          <tr><th>Databases Detected</th><td>${(a.database_config||[]).join(', ') || 'None'}</td></tr>
        </table>
      </div>
      <div class="card">
        <h3 class="mb-2">Issues & Requirements</h3>
        ${(a.missing_requirements||[]).map(m => `<div class="badge badge-failed mb-2">${esc(m)}</div><br>`).join('')}
        ${(a.potential_issues||[]).map(m => `<div class="badge badge-installing mb-2">${esc(m)}</div><br>`).join('')}
        ${!(a.missing_requirements||[]).length && !(a.potential_issues||[]).length ? '<p style="color:var(--green)">No blocking issues detected.</p>' : ''}
        <h4 class="mt-3 mb-2">Security Scan</h4>
        <p style="font-size:13px;color:var(--text-muted)">Scanned ${a.security_scan?.scanned_files || 0} files &middot; Blocked: ${a.security_scan?.blocked ? 'YES' : 'No'}</p>
      </div>
    </div>`;
}

function renderProjTerminalTab(el, p) {
  el.innerHTML = `
    <div class="card">
      <div class="between mb-2">
        <div class="row">
          <span id="termStatus" class="badge badge-running">Streaming SSE</span>
          <select id="termLevel" style="width:auto" onchange="reloadTermLogs('${p.id}')">
            <option value="ALL">ALL Levels</option><option value="INFO">INFO</option>
            <option value="WARNING">WARNING</option><option value="ERROR">ERROR</option>
          </select>
          <input id="termSearch" placeholder="Search logs..." style="width:200px" oninput="reloadTermLogs('${p.id}')" />
        </div>
        <div class="row">
          <button class="btn btn-sm" onclick="state.logPaused=!state.logPaused;this.textContent=state.logPaused?'Resume':'Pause'">Pause</button>
          <button class="btn btn-sm" onclick="copyTermLogs()">Copy</button>
          <a class="btn btn-sm" href="/api/projects/${p.id}/logs/download?token=${encodeURIComponent(state.token)}">Download</a>
          <button class="btn btn-sm btn-danger" onclick="clearTermLogs('${p.id}')">Clear</button>
        </div>
      </div>
      <div id="termBox" class="terminal"></div>
    </div>`;
  const box = document.getElementById('termBox');
  const es = new EventSource(`/api/logs/stream?project_id=${encodeURIComponent(p.id)}&token=${encodeURIComponent(state.token)}`);
  state.logSource = es;
  es.onmessage = ev => {
    if (state.logPaused) return;
    const item = JSON.parse(ev.data);
    const lvlFilter = document.getElementById('termLevel')?.value || 'ALL';
    const q = (document.getElementById('termSearch')?.value || '').toLowerCase();
    if (lvlFilter !== 'ALL' && item.level !== lvlFilter) return;
    if (q && !item.message.toLowerCase().includes(q)) return;
    const line = document.createElement('div');
    line.className = 'log-' + item.level;
    line.textContent = `[${item.created_at.slice(11,19)}] [${item.level}] [${item.source}] ${item.message}`;
    box.appendChild(line);
    box.scrollTop = box.scrollHeight;
  };
  es.onerror = () => {
    const st = document.getElementById('termStatus');
    if (st) st.textContent = 'Reconnecting...';
  };
}

async function reloadTermLogs(pid) {
  const box = document.getElementById('termBox');
  if (!box) return;
  const lvl = document.getElementById('termLevel').value;
  const q = document.getElementById('termSearch').value;
  const res = await api(`/api/logs?project_id=${pid}&level=${lvl}&search=${encodeURIComponent(q)}&limit=300`);
  box.innerHTML = res.logs.map(item =>
    `<div class="log-${item.level}">[${esc(item.created_at.slice(11,19))}] [${esc(item.level)}] [${esc(item.source)}] ${esc(item.message)}</div>`
  ).join('');
  box.scrollTop = box.scrollHeight;
}
function copyTermLogs() {
  const txt = document.getElementById('termBox')?.innerText || '';
  navigator.clipboard.writeText(txt);
  toast('Logs copied to clipboard');
}
async function clearTermLogs(pid) {
  await api(`/api/projects/${pid}/logs`, { method: 'DELETE' });
  document.getElementById('termBox').innerHTML = '';
  toast('Logs cleared');
}

async function renderProjFilesTab(el, p) {
  const data = await api(`/api/projects/${p.id}/files`);
  function renderTree(nodes, depth=0) {
    return nodes.map(n => {
      if (n.type === 'directory') {
        return `<div>
          <div class="file-tree-item" style="padding-left:${depth*14+8}px">
            <strong>📁 ${esc(n.name)}</strong>
            <button class="btn btn-sm btn-danger" style="padding:1px 6px;font-size:11px" onclick="event.stopPropagation();deleteTreeItem('${p.id}','${esc(n.path)}')" title="Delete folder">🗑</button>
          </div>
          ${renderTree(n.children || [], depth+1)}
        </div>`;
      }
      return `<div class="file-tree-item" style="padding-left:${depth*14+8}px" onclick="openFile('${p.id}','${esc(n.path)}')">
        <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">📄 ${esc(n.name)}</span>
        <span class="row" style="gap:6px;flex-wrap:nowrap">
          <small style="color:var(--text-muted)">${fmtBytes(n.size)}</small>
          <button class="btn btn-sm btn-danger" style="padding:1px 6px;font-size:11px" onclick="event.stopPropagation();deleteTreeItem('${p.id}','${esc(n.path)}')" title="Delete file">🗑</button>
        </span>
      </div>`;
    }).join('');
  }
  el.innerHTML = `
    <div class="grid-2" style="grid-template-columns: 340px 1fr">
      <div class="card">
        <div class="between mb-2"><strong>Files</strong>
          <div class="row" style="gap:5px">
            <button class="btn btn-sm btn-primary" onclick="document.getElementById('fmUploadInput').click()">+Upload</button>
            <button class="btn btn-sm" onclick="newFile('${p.id}')">+File</button>
            <button class="btn btn-sm" onclick="newFolder('${p.id}')">+Dir</button>
          </div>
        </div>
        <input type="file" id="fmUploadInput" multiple class="hidden" onchange="uploadExtraFiles('${p.id}', this.files)" />
        <label style="display:flex;align-items:center;gap:6px;font-size:11.5px;color:var(--text-muted);margin-bottom:8px">
          <input type="checkbox" id="fmAutoDeploy" checked style="width:auto" /> Auto-redeploy after upload (same DB)
        </label>
        <div style="max-height:430px;overflow:auto">${renderTree(data.tree) || '<div style="font-size:12px;color:var(--text-muted)">Empty project directory. Click +Upload to add files.</div>'}</div>
      </div>
      <div class="card">
        <div class="between mb-2">
          <strong id="edPath">Select a file to edit</strong>
          <div class="row">
            <button class="btn btn-sm btn-primary" onclick="saveFile('${p.id}')">Save File</button>
            <button class="btn btn-sm btn-danger" onclick="delFile('${p.id}')">Delete</button>
          </div>
        </div>
        <textarea id="edContent" rows="18" style="font-family:monospace;font-size:12.5px"></textarea>
      </div>
    </div>`;
}

async function openFile(pid, path) {
  try {
    const f = await api(`/api/projects/${pid}/files/read?path=${encodeURIComponent(path)}`);
    document.getElementById('edPath').textContent = f.path;
    document.getElementById('edContent').value = f.content;
  } catch (err) { toast(err.message, true); }
}
async function saveFile(pid) {
  const path = document.getElementById('edPath').textContent;
  if (!path || path === 'Select a file to edit') return;
  await api(`/api/projects/${pid}/files/write`, { method: 'POST', json: { path, content: document.getElementById('edContent').value } });
  toast('File saved');
}
async function newFile(pid) {
  const path = prompt('New file relative path (e.g. src/helper.py):');
  if (!path) return;
  await api(`/api/projects/${pid}/files/write`, { method: 'POST', json: { path, content: '' } });
  renderView();
}
async function newFolder(pid) {
  const path = prompt('New folder path:');
  if (!path) return;
  await api(`/api/projects/${pid}/files/mkdir`, { method: 'POST', json: { path } });
  renderView();
}
async function delFile(pid) {
  const path = document.getElementById('edPath').textContent;
  if (!path || path === 'Select a file to edit' || !confirm('Delete ' + path + '?')) return;
  await api(`/api/projects/${pid}/files?path=${encodeURIComponent(path)}`, { method: 'DELETE' });
  toast('Deleted ' + path);
  renderView();
}
async function deleteTreeItem(pid, path) {
  if (!confirm('Delete ' + path + '? (Your project DB & env variables stay intact)')) return;
  try {
    await api(`/api/projects/${pid}/files?path=${encodeURIComponent(path)}`, { method: 'DELETE' });
    toast('Deleted ' + path);
    renderView();
  } catch (err) { toast(err.message, true); }
}
async function uploadExtraFiles(pid, fileList) {
  if (!fileList || !fileList.length) return;
  const fd = new FormData();
  for (const f of fileList) {
    fd.append('files', f, f.name);
    fd.append('rel_paths', f.name);
  }
  const autoDeploy = document.getElementById('fmAutoDeploy')?.checked ? 'true' : 'false';
  toast('Uploading file(s) to same project & DB...');
  try {
    const res = await fetch(`/api/projects/${pid}/files/upload?auto_deploy=${autoDeploy}`, {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + state.token },
      body: fd
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Upload failed');
    toast(autoDeploy === 'true' ? 'Uploaded & redeployed on same DB!' : 'Uploaded & re-scanned!');
    renderView();
  } catch (err) { toast(err.message, true); }
}

function renderProjEnvTab(el, p, envs) {
  el.innerHTML = `<div class="card">
    <h3 class="mb-2">Environment Variables</h3>
    <div class="row mb-3">
      <input id="envKey" placeholder="API_KEY" style="max-width:220px" />
      <input id="envVal" placeholder="value" style="max-width:280px" />
      <label style="display:flex;align-items:center;gap:6px;font-size:13px"><input type="checkbox" id="envSecret" checked style="width:auto" /> Secret</label>
      <button class="btn btn-primary btn-sm" onclick="addEnv('${p.id}')">Save Variable</button>
    </div>
    <table><thead><tr><th>Key</th><th>Value</th><th>Secret</th><th>Action</th></tr></thead><tbody>
      ${envs.map(e => `<tr>
        <td><code>${esc(e.key)}</code></td>
        <td><code>${esc(e.value)}</code></td>
        <td>${e.is_secret ? 'Encrypted' : 'Plain'}</td>
        <td><button class="btn btn-sm btn-danger" onclick="delEnv('${p.id}','${esc(e.key)}')">Delete</button></td>
      </tr>`).join('') || '<tr><td colspan="4">No environment variables configured.</td></tr>'}
    </tbody></table></div>`;
}
async function addEnv(pid) {
  try {
    await api(`/api/projects/${pid}/env`, { method: 'POST', json: {
      key: document.getElementById('envKey').value,
      value: document.getElementById('envVal').value,
      is_secret: document.getElementById('envSecret').checked
    }});
    toast('Variable saved');
    renderView();
  } catch (err) { toast(err.message, true); }
}
async function delEnv(pid, key) {
  await api(`/api/projects/${pid}/env/${encodeURIComponent(key)}`, { method: 'DELETE' });
  toast('Variable deleted');
  renderView();
}

function renderProjPreviewTab(el, p) {
  if (!p.preview_url || p.status !== 'running') {
    el.innerHTML = `<div class="card">Preview unavailable while project status is <strong>${esc(p.status)}</strong>. Deploy/Start a web application first.</div>`;
    return;
  }
  const siteUrl = p.site_url || (`/site/${p.slug}/`);
  const localSubUrl = `${location.protocol}//${p.slug}.localhost${location.port ? ':' + location.port : ''}/`;
  el.innerHTML = `<div class="card">
    <div class="between mb-2">
      <div style="font-size:13px">
        <div>Hosted Site URL: <a href="${esc(siteUrl)}" target="_blank" style="color:var(--accent-2);font-weight:600">${esc(location.origin + siteUrl)}</a></div>
        <div style="font-size:12px;color:var(--text-muted)">Subdomain / Custom Domain: <code>${esc(p.custom_domain || localSubUrl)}</code> &middot; Local Subdomain: <a href="${esc(localSubUrl)}" target="_blank" style="color:var(--accent-2)">${esc(localSubUrl)}</a></div>
      </div>
      <div class="row">
        <button class="btn btn-sm" onclick="document.getElementById('prevFrame').src=document.getElementById('prevFrame').src">Refresh</button>
        <a class="btn btn-sm btn-primary" href="${esc(siteUrl)}" target="_blank">Open Website</a>
      </div>
    </div>
    <iframe id="prevFrame" src="${esc(siteUrl)}" style="width:100%;height:520px;border:1px solid var(--border);border-radius:10px;background:#fff"></iframe>
  </div>`;
}

let _domainCheckTimer = null;
function debouncedDomainCheck(inputId, statusId) {
  clearTimeout(_domainCheckTimer);
  _domainCheckTimer = setTimeout(() => checkDomainInput(inputId, statusId), 280);
}

async function checkDomainInput(inputId, statusId) {
  const inp = document.getElementById(inputId);
  const stEl = document.getElementById(statusId);
  if (!inp || !stEl) return;
  const val = inp.value.trim();
  if (!val) { stEl.innerHTML = ''; return; }
  try {
    const res = await api(`/api/domains/check?name=${encodeURIComponent(val)}`);
    if (res.available) {
      const subPreview = `${location.protocol}//${res.normalized_slug}.localhost${location.port ? ':' + location.port : ''}/`;
      const pathPreview = `${location.origin}/site/${res.normalized_slug}/`;
      stEl.innerHTML = `<span style="color:var(--green)">✓ Available! Will host at <code>${esc(res.custom_domain)}</code> &amp; <a href="#" onclick="return false" style="color:var(--accent-2)">${esc(pathPreview)}</a> (local: <code>${esc(subPreview)}</code>)</span>`;
    } else {
      const suggHtml = (res.suggestions || []).map(s =>
        `<button type="button" class="btn btn-sm" style="padding:2px 8px;font-size:11px" onclick="document.getElementById('${inputId}').value='${esc(s)}';checkDomainInput('${inputId}','${statusId}')">${esc(s)}</button>`
      ).join(' ');
      stEl.innerHTML = `<span style="color:var(--red)">✕ ${esc(res.reason)}</span> ${suggHtml ? '<div class="row mt-2"><small>Try:</small> ' + suggHtml + '</div>' : ''}`;
    }
  } catch (err) {
    stEl.innerHTML = `<span style="color:var(--red)">${esc(err.message)}</span>`;
  }
}

async function renderWebsiteHosting(c) {
  const d = await api('/api/projects');
  const sites = d.projects.filter(p => p.runtime === 'html' || p.framework === 'static-site' || p.preview_url || p.custom_domain);
  c.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h3 class="mb-2">Host Website from ZIP</h3>
        <p style="font-size:13px;color:var(--text-muted);margin-bottom:14px">
          Upload your website ZIP (HTML/CSS/JS, Vite/React dist, or Web App), pick a domain name (e.g. <code>hosting.myurl</code> or <code>mybrand</code>), and AutoHost checks availability &amp; hosts it automatically.
        </p>
        <div class="mb-2">
          <label class="stat-label">Domain / Site Name *</label>
          <div class="row">
            <input id="whDomain" placeholder="e.g. hosting.myurl or mybrand" oninput="debouncedDomainCheck('whDomain','whDomainStatus')" style="flex:1" />
            <button type="button" class="btn btn-sm" onclick="checkDomainInput('whDomain','whDomainStatus')">Check Availability</button>
          </div>
          <div id="whDomainStatus" style="font-size:12px;margin-top:6px"></div>
        </div>
        <div class="mb-2">
          <label class="stat-label">Website ZIP or HTML Files</label>
          <input type="file" id="whFiles" multiple accept=".zip,.tar,.tar.gz,.tgz,.html,.css,.js,.json,.png,.jpg,.svg" />
        </div>
        <button class="btn btn-primary mt-2" onclick="hostWebsiteZipNow()">Upload &amp; Host Website</button>
        <div id="whProg" class="mt-2" style="font-size:12.5px;color:var(--text-muted)"></div>
      </div>

      <div class="card">
        <h3 class="mb-2">Hosted Websites (${sites.length})</h3>
        <table><thead><tr><th>Site / Domain</th><th>Status</th><th>Live URLs</th><th>Actions</th></tr></thead><tbody>
          ${sites.map(p => {
            const siteUrl = p.site_url || (`/site/${p.slug}/`);
            const localSub = `${location.protocol}//${p.slug}.localhost${location.port ? ':' + location.port : ''}/`;
            return `<tr>
              <td><strong>${esc(p.slug)}</strong><br><small style="color:var(--text-muted)">${esc(p.custom_domain || p.name)}</small></td>
              <td>${statusBadge(p.status)}</td>
              <td style="font-size:12px">
                ${p.status === 'running'
                  ? `<a href="${esc(siteUrl)}" target="_blank" style="color:var(--accent-2);font-weight:600">${esc(siteUrl)}</a><br><a href="${esc(localSub)}" target="_blank" style="color:var(--text-muted)">${esc(localSub)}</a>`
                  : '<span style="color:var(--text-muted)">Stopped</span>'}
              </td>
              <td class="row">
                <button class="btn btn-sm" onclick="nav('project','${p.id}')">Manage</button>
                ${p.status === 'running'
                  ? `<button class="btn btn-sm btn-danger" onclick="projAction('${p.id}','stop')">Stop</button>`
                  : `<button class="btn btn-sm btn-success" onclick="projAction('${p.id}','deploy')">Start</button>`}
                <button class="btn btn-sm btn-danger" onclick="deleteProject('${p.id}')">Delete</button>
              </td>
            </tr>`;
          }).join('') || '<tr><td colspan="4">No hosted websites yet. Upload a website ZIP on the left!</td></tr>'}
        </tbody></table>
      </div>
    </div>`;
}

async function hostWebsiteZipNow() {
  const domainInp = document.getElementById('whDomain');
  const fileInp = document.getElementById('whFiles');
  const prog = document.getElementById('whProg');
  const dom = (domainInp?.value || '').trim();
  if (!dom) { toast('Please enter a domain / website name first', true); return; }
  if (!fileInp?.files?.length) { toast('Please select a website ZIP or HTML file', true); return; }

  // Verify availability before uploading
  const chk = await api(`/api/domains/check?name=${encodeURIComponent(dom)}`);
  if (!chk.available) {
    await checkDomainInput('whDomain', 'whDomainStatus');
    toast(chk.reason, true);
    return;
  }

  const fd = new FormData();
  fd.append('name', chk.normalized_slug);
  fd.append('domain_name', dom);
  fd.append('auto_deploy', 'true');
  fd.append('async_deploy', 'true');
  fd.append('update_existing', 'false');
  for (const f of fileInp.files) {
    fd.append('files', f, f.name);
    fd.append('rel_paths', f.name);
  }
  prog.textContent = 'Uploading, scanning, and starting website server...';
  try {
    const res = await fetch('/api/projects/upload', {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + state.token },
      body: fd
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Hosting failed');
    toast(`Deploying to /site/${data.project.slug}/ — opening live logs...`);
    state.projectTab = 'terminal';
    nav('project', data.project.id);
  } catch (err) {
    prog.textContent = 'Error: ' + err.message;
    toast(err.message, true);
  }
}

function renderProjDeploymentsTab(el, p, deps) {
  el.innerHTML = `<div class="card">
    <h3 class="mb-2">Deployment History</h3>
    <table><thead><tr><th>Version</th><th>Trigger</th><th>Status</th><th>Duration</th><th>Exit</th><th>Actions</th></tr></thead><tbody>
      ${deps.map(d => `<tr>
        <td>v${d.version}</td>
        <td>${esc(d.trigger_type)}</td>
        <td>${statusBadge(d.status)}</td>
        <td>${d.duration_ms || 0} ms</td>
        <td>${d.exit_code ?? '-'}</td>
        <td>${d.snapshot_dir ? `<button class="btn btn-sm" onclick="rollbackDep('${p.id}','${d.id}')">Rollback</button>` : '-'}</td>
      </tr>`).join('') || '<tr><td colspan="6">No deployments yet.</td></tr>'}
    </tbody></table></div>`;
}
async function rollbackDep(pid, depId) {
  try {
    toast('Rolling back...');
    await api(`/api/projects/${pid}/rollback/${depId}`, { method: 'POST', json: {} });
    toast('Rollback succeeded');
    renderView();
  } catch (err) { toast(err.message, true); }
}

function renderProjConfigTab(el, p, a) {
  const opts = a.entry_point_options || [];
  el.innerHTML = `<div class="card">
    <h3 class="mb-2">Runtime & Recovery Configuration</h3>
    <div class="grid-2">
      <div>
        <label class="stat-label">Project Name</label><input id="cfgName" value="${esc(p.name)}" class="mb-2" />
        <label class="stat-label">Entry Point</label>
        ${opts.length > 1 ? `<select id="cfgEntrySelect" class="mb-2" onchange="document.getElementById('cfgEntry').value=this.value;document.getElementById('cfgStart').value=this.selectedOptions[0].dataset.cmd||''">
          ${opts.map(o => `<option value="${esc(o.file)}" data-cmd="${esc(o.start_command)}" ${o.file===p.entry_point?'selected':''}>${esc(o.file)} (${esc(o.framework)})</option>`).join('')}
        </select>` : ''}
        <input id="cfgEntry" value="${esc(p.entry_point)}" class="mb-2" />
        <label class="stat-label">Start Command</label><input id="cfgStart" value="${esc(p.start_command)}" class="mb-2" />
        <label class="stat-label">Build Command</label><input id="cfgBuild" value="${esc(p.build_command)}" class="mb-2" />
      </div>
      <div>
        <label class="stat-label">Install Command</label><input id="cfgInstall" value="${esc(p.install_command)}" class="mb-2" />
        <label class="stat-label">Custom Domain</label><input id="cfgDomain" value="${esc(p.custom_domain)}" placeholder="app.yourdomain.com" class="mb-2" />
        <label class="stat-label">Restart Policy</label>
        <select id="cfgPolicy" class="mb-2">
          <option value="unless-stopped" ${p.restart_policy==='unless-stopped'?'selected':''}>Unless stopped manually (Default)</option>
          <option value="always" ${p.restart_policy==='always'?'selected':''}>Always restart</option>
          <option value="on-failure" ${p.restart_policy==='on-failure'?'selected':''}>Restart on failure</option>
          <option value="never" ${p.restart_policy==='never'?'selected':''}>Never restart</option>
        </select>
        <label style="display:flex;align-items:center;gap:8px;font-size:13px;margin-top:8px">
          <input type="checkbox" id="cfgAutoRestart" ${p.auto_restart?'checked':''} style="width:auto" /> Auto-Restart on Crash
        </label>
      </div>
    </div>
    <button class="btn btn-primary mt-3" onclick="saveProjConfig('${p.id}')">Save Configuration</button>
  </div>`;
}
async function saveProjConfig(pid) {
  await api(`/api/projects/${pid}`, { method: 'PATCH', json: {
    name: document.getElementById('cfgName').value,
    entry_point: document.getElementById('cfgEntry').value,
    start_command: document.getElementById('cfgStart').value,
    build_command: document.getElementById('cfgBuild').value,
    install_command: document.getElementById('cfgInstall').value,
    custom_domain: document.getElementById('cfgDomain').value,
    restart_policy: document.getElementById('cfgPolicy').value,
    auto_restart: document.getElementById('cfgAutoRestart').checked,
  }});
  toast('Configuration updated');
  renderView();
}

async function renderDeployments(c) {
  const d = await api('/api/deployments');
  c.innerHTML = `<div class="card"><h3 class="mb-2">All Deployments</h3>
    <table><thead><tr><th>Project</th><th>Ver</th><th>Runtime</th><th>Trigger</th><th>Status</th><th>Duration</th><th>Created</th></tr></thead><tbody>
      ${d.deployments.map(dep => `<tr>
        <td><a href="#" onclick="nav('project','${dep.project_id}');return false" style="color:var(--accent-2)">${esc(dep.project_name)}</a></td>
        <td>v${dep.version}</td><td>${esc(dep.runtime)}</td><td>${esc(dep.trigger_type)}</td>
        <td>${statusBadge(dep.status)}</td><td>${dep.duration_ms||0} ms</td><td>${esc(dep.created_at.slice(0,19).replace('T',' '))}</td>
      </tr>`).join('')}
    </tbody></table></div>`;
}

async function renderGlobalLogs(c) {
  const d = await api('/api/logs?limit=200');
  c.innerHTML = `<div class="card"><h3 class="mb-2">Platform Logs</h3>
    <div class="terminal">${d.logs.map(l => `<div class="log-${l.level}">[${esc(l.created_at.slice(11,19))}] [${esc(l.project_id)}] [${esc(l.level)}] ${esc(l.message)}</div>`).join('')}</div></div>`;
}

async function renderAnalytics(c) {
  const d = await api('/api/analytics');
  c.innerHTML = `<div class="grid-2">
    <div class="card"><h3 class="mb-2">Runtime Breakdown</h3>
      ${Object.entries(d.runtime_breakdown).map(([k,v]) => `<div class="between mb-2"><span>${esc(k)}</span><strong>${v}</strong></div>`).join('') || 'No projects yet.'}
    </div>
    <div class="card"><h3 class="mb-2">Active Project Resources</h3>
      <table><thead><tr><th>Project</th><th>CPU %</th><th>RAM MB</th><th>Restarts</th></tr></thead><tbody>
        ${d.projects.map(p => `<tr><td>${esc(p.name)}</td><td>${p.cpu_percent||0}%</td><td>${p.memory_mb||0}</td><td>${p.restart_count||0}</td></tr>`).join('')}
      </tbody></table>
    </div>
  </div>`;
}

async function renderSettings(c) {
  const h = await api('/api/health');
  c.innerHTML = `<div class="card">
    <h3 class="mb-2">Platform & Account Settings</h3>
    <p>Account: <strong>${esc(state.user.email)}</strong> (${esc(state.user.role)})</p>
    <p class="mt-2">Database Backend: <code>${esc(h.database)}</code> &middot; Execution Engine: <code>${esc(h.runtime_engine)}</code></p>
    <h4 class="mt-3 mb-2">Detected Host Runtimes</h4>
    <div class="row">${Object.entries(h.available_runtimes).map(([k,v]) => `<span class="badge ${v?'badge-running':'badge-stopped'}">${esc(k)}: ${v?'available':'missing'}</span>`).join('')}</div>
  </div>`;
}

function renderDocs(c) {
  c.innerHTML = `<div class="card">
    <h2 class="mb-2">AutoHost Documentation</h2>
    <p class="mb-3">AutoHost automatically scans uploaded files, creates isolated environments, installs dependencies, binds ports, configures reverse-proxy previews, and persists running apps across crashes and server restarts.</p>
    <h4>Supported Uploads</h4>
    <p class="mb-2">Python (FastAPI, Flask, Django, Scripts), Node.js (Next.js, React, Vite, Express), Static HTML, PHP, Go, Ruby, Java, and ZIP/TAR/TAR.GZ archives.</p>
    <h4>Automatic Recovery Policies</h4>
    <p><code>unless-stopped</code> (default), <code>always</code>, <code>on-failure</code>, and <code>never</code>. Manually stopped projects always remain stopped.</p>
  </div>`;
}

async function renderAdmin(c) {
  const [ov, users, projs] = await Promise.all([
    api('/api/admin/overview'), api('/api/admin/users'), api('/api/admin/projects')
  ]);
  const s = ov.stats; const h = ov.server_health;
  c.innerHTML = `
    <div class="grid-4">
      <div class="card"><div class="stat-label">Total Users</div><div class="stat-val">${s.total_users}</div></div>
      <div class="card"><div class="stat-label">Total Projects</div><div class="stat-val">${s.total_projects}</div></div>
      <div class="card"><div class="stat-label">Running</div><div class="stat-val" style="color:var(--green)">${s.running_containers}</div></div>
      <div class="card"><div class="stat-label">Load / Disk Free</div><div class="stat-val">${h.load_1m} / ${h.disk_free_gb} GB</div></div>
    </div>
    <div class="card mb-3 between">
      <div><strong>Global Recovery Control</strong><br><small style="color:var(--text-muted)">Trigger recovery scan across all user projects</small></div>
      <button class="btn btn-primary btn-sm" onclick="api('/api/admin/recovery/trigger',{method:'POST',json:{}}).then(()=>{toast('Recovery scan complete');renderView()})">Run Recovery Scan</button>
    </div>
    <div class="card mb-3">
      <h3 class="mb-2">Create New User ID &amp; Password</h3>
      <form onsubmit="adminCreateUser(event)" style="display:flex;gap:8px;flex-wrap:wrap;align-items:flex-end">
        <div><label class="stat-label">User ID</label><input id="admNewUser" required placeholder="rohan" /></div>
        <div><label class="stat-label">Email (optional)</label><input id="admNewEmail" type="email" placeholder="rohan@autohost.local" /></div>
        <div><label class="stat-label">Password</label><input id="admNewPass" required minlength="4" placeholder="pass1234" /></div>
        <div><label class="stat-label">Role</label><select id="admNewRole"><option value="user">user</option><option value="admin">admin</option></select></div>
        <button class="btn btn-primary btn-sm" type="submit">Create ID</button>
      </form>
    </div>
    <div class="grid-2">
      <div class="card"><h3 class="mb-2">Users</h3>
        <table><thead><tr><th>User ID</th><th>Email</th><th>Role</th><th>Status</th></tr></thead><tbody>
          ${users.users.map(u => `<tr><td>${esc(u.username)}</td><td>${esc(u.email)}</td><td>${esc(u.role)}</td><td>${u.is_active?'Active':'Disabled'}</td></tr>`).join('')}
        </tbody></table>
      </div>
      <div class="card"><h3 class="mb-2">All Projects</h3>
        <table><thead><tr><th>Name</th><th>Owner</th><th>Status</th><th>Actions</th></tr></thead><tbody>
          ${projs.projects.map(p => `<tr>
            <td>${esc(p.name)}</td><td>${esc(p.owner_email)}</td><td>${statusBadge(p.status)}</td>
            <td class="row">
              <button class="btn btn-sm" onclick="nav('project','${p.id}')">Open</button>
              <button class="btn btn-sm btn-danger" onclick="deleteProject('${p.id}')">Delete</button>
            </td>
          </tr>`).join('')}
        </tbody></table>
      </div>
    </div>`;
}

async function adminCreateUser(e) {
  e.preventDefault();
  try {
    await api('/api/admin/users', {
      method: 'POST',
      json: {
        username: document.getElementById('admNewUser').value,
        email: document.getElementById('admNewEmail').value,
        password: document.getElementById('admNewPass').value,
        role: document.getElementById('admNewRole').value,
      }
    });
    toast('New login ID created');
    renderView();
  } catch (err) { toast(err.message, true); }
}

boot();
</script>
</body>
</html>
"""
