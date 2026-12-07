"use client";

import React, { use, useEffect, useState } from "react";
import { Globe } from "lucide-react";
import AppShell, { StatusBadge } from "@/components/AppShell";
import FileManager from "@/components/FileManager";
import LiveTerminal from "@/components/LiveTerminal";
import { API_BASE, apiFetch, getToken } from "@/lib/api";
import type { Deployment, Project } from "@/lib/types";

interface EnvItem {
  id: string;
  key: string;
  value: string;
  is_secret: boolean;
}

export default function ProjectDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [project, setProject] = useState<Project | null>(null);
  const [deployments, setDeployments] = useState<Deployment[]>([]);
  const [envVars, setEnvVars] = useState<EnvItem[]>([]);
  const [tab, setTab] = useState<"overview" | "terminal" | "files" | "env" | "preview" | "deployments" | "config">("overview");
  const [envKey, setEnvKey] = useState("");
  const [envVal, setEnvVal] = useState("");
  const [envSecret, setEnvSecret] = useState(true);
  const [cfg, setCfg] = useState<Partial<Project>>({});
  const [domainNote, setDomainNote] = useState("");
  const [cfgMsg, setCfgMsg] = useState("");
  const [editingTopDomain, setEditingTopDomain] = useState(false);
  const [topDomainInput, setTopDomainInput] = useState("");
  const [topDomainMsg, setTopDomainMsg] = useState("");

  useEffect(() => {
    if (typeof window === "undefined") return;
    const t = new URLSearchParams(window.location.search).get("tab");
    if (t && ["overview", "terminal", "files", "env", "preview", "deployments", "config"].includes(t)) {
      setTab(t as typeof tab);
    }
  }, []);

  const load = async () => {
    const res = await apiFetch<{ project: Project; deployments: Deployment[]; env_vars: EnvItem[] }>(`/api/projects/${id}`);
    setProject(res.project);
    setDeployments(res.deployments);
    setEnvVars(res.env_vars);
    setCfg(res.project);
    setTopDomainInput(res.project.custom_domain || "");
  };

  useEffect(() => {
    load();
  }, [id]);

  const act = async (action: string) => {
    await apiFetch(`/api/projects/${id}/${action}`, { method: "POST", json: {} }).catch(() => {});
    load();
  };

  const saveEnv = async () => {
    if (!envKey.trim()) return;
    await apiFetch(`/api/projects/${id}/env`, { method: "POST", json: { key: envKey, value: envVal, is_secret: envSecret } });
    setEnvKey("");
    setEnvVal("");
    load();
  };

  const delEnv = async (k: string) => {
    await apiFetch(`/api/projects/${id}/env/${encodeURIComponent(k)}`, { method: "DELETE" });
    load();
  };

  const checkDomainCfg = async () => {
    const raw = (cfg.custom_domain || "").trim();
    if (!raw) {
      setDomainNote("");
      return;
    }
    const res = await apiFetch<{ available: boolean; reason: string; custom_domain: string; normalized_slug: string }>(
      `/api/domains/check?name=${encodeURIComponent(raw)}&exclude_project_id=${encodeURIComponent(id)}`
    );
    setDomainNote(res.available ? `Available -> ${res.custom_domain} & /site/${res.normalized_slug}/` : res.reason);
  };

  const saveCfg = async () => {
    setCfgMsg("");
    try {
      await apiFetch(`/api/projects/${id}`, {
        method: "PATCH",
        json: {
          name: cfg.name,
          entry_point: cfg.entry_point,
          install_command: cfg.install_command,
          build_command: cfg.build_command,
          start_command: cfg.start_command,
          custom_domain: cfg.custom_domain,
          restart_policy: cfg.restart_policy,
          auto_restart: cfg.auto_restart,
        },
      });
      setCfgMsg("Configuration saved.");
      load();
    } catch (e) {
      setCfgMsg(e instanceof Error ? e.message : "Failed to save configuration");
    }
  };

  if (!project) return <AppShell title="Project Workspace"><div className="p-6 text-sm text-[#7b7b7b]">Loading project...</div></AppShell>;
  const a = project.analysis;
  const lastDiag = deployments[0]?.diagnostics?.likely_cause ? deployments[0].diagnostics : null;
  const siteUrl = project.site_url || `/site/${project.slug}/`;
  const liveHref = project.preview_url ? siteUrl : "";

  return (
    <AppShell title={project.name}>
      <div className="space-y-5">
        <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2.5">
              <h2 className="text-xl font-bold text-[#eeeeee]">{project.name}</h2>
              <StatusBadge status={project.status} />
              <span className="px-2.5 py-0.5 rounded-full text-xs bg-[#303030] border border-[#606060] text-[#b4b4b4]">
                {project.runtime} / {project.framework}
              </span>
            </div>
            <div className="text-xs text-[#7b7b7b]">
              Port: {project.port || "-"} · Policy: {project.restart_policy} · Restarts: {project.restart_count} · CPU: {project.cpu_percent}% · RAM: {project.memory_mb} MB
            </div>
            <div className="text-xs text-[#b4b4b4] flex flex-wrap items-center gap-x-4 gap-y-1.5 pt-1">
              <span>Domain: <code className="text-[#eeeeee]">{project.custom_domain || `${project.slug}.localhost`}</code></span>
              <button
                type="button"
                onClick={() => {
                  setEditingTopDomain(!editingTopDomain);
                  setTopDomainMsg("");
                }}
                className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[#303030] border border-[#b4b4b4]/50 hover:border-[#eeeeee] text-[11px] text-[#eeeeee] transition-colors"
              >
                <Globe className="w-3 h-3" />
                {editingTopDomain ? "Close" : "Add / Edit Domain"}
              </button>
              {project.status === "running" && liveHref && (
                <span>
                  Hosted URL:{" "}
                  <a href={liveHref} target="_blank" className="text-[#eeeeee] underline underline-offset-4 hover:text-white">
                    {liveHref}
                  </a>
                </span>
              )}
            </div>
            {editingTopDomain && (
              <div className="pt-2 flex flex-wrap items-center gap-2">
                <input
                  value={topDomainInput}
                  onChange={(e) => setTopDomainInput(e.target.value)}
                  placeholder="e.g. music.autohost.local or mybrand"
                  className="px-3 py-1.5 rounded-[10px] bg-[#303030] border border-[#606060] text-xs text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee] w-64"
                />
                <button
                  type="button"
                  onClick={async () => {
                    setTopDomainMsg("");
                    try {
                      await apiFetch(`/api/projects/${id}`, {
                        method: "PATCH",
                        json: { custom_domain: topDomainInput.trim() },
                      });
                      setTopDomainMsg("Domain saved & synced!");
                      setEditingTopDomain(false);
                      await load();
                    } catch (e) {
                      setTopDomainMsg(e instanceof Error ? e.message : "Failed to save domain");
                    }
                  }}
                  className="px-3 py-1.5 rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] text-xs font-medium"
                >
                  Save Domain
                </button>
                {topDomainMsg && <span className="text-xs text-[#b4b4b4]">{topDomainMsg}</span>}
              </div>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => act("scan")} className="px-3 py-1.5 rounded-full bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">Re-Scan</button>
            <button onClick={() => act("deploy")} className="px-3.5 py-1.5 rounded-full bg-[#eeeeee] text-xs font-semibold text-[#050505]">Deploy</button>
            <button onClick={() => act("rebuild")} className="px-3 py-1.5 rounded-full bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">Rebuild</button>
            <button onClick={() => act("restart")} className="px-3 py-1.5 rounded-full bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">Restart</button>
            <button onClick={() => act("stop")} className="px-3 py-1.5 rounded-full bg-[#303030] border border-[#606060] text-[#b4b4b4] text-xs">Stop</button>
            <a href={`${API_BASE}/api/projects/${id}/download?token=${encodeURIComponent(getToken())}`} className="px-3 py-1.5 rounded-full bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">
              Download ZIP
            </a>
            <button
              onClick={async () => {
                if (!confirm("Delete this project? (DB & env backup preserved for same-name re-upload)")) return;
                await apiFetch(`/api/projects/${id}`, { method: "DELETE" });
                window.location.href = "/projects";
              }}
              className="px-3 py-1.5 rounded-full bg-[#000000] border border-[#606060] text-[#b4b4b4] hover:text-[#eeeeee] text-xs"
            >
              Delete Project
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-[#303030] pb-3">
          {(["overview", "terminal", "files", "env", "preview", "deployments", "config"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold uppercase transition-colors ${
                tab === t
                  ? "bg-[#eeeeee] text-[#050505]"
                  : "bg-[#191919] border border-[#606060] text-[#b4b4b4] hover:text-[#eeeeee]"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {tab === "overview" && (
          <div className="space-y-4">
            {lastDiag && (
              <div className="rounded-[24px] border border-rose-500/40 bg-rose-500/10 p-4 text-sm space-y-1">
                <div className="font-semibold text-rose-300">Failure Diagnostics ({lastDiag.failed_step})</div>
                <div>Cause: {lastDiag.likely_cause}</div>
                <div className="text-amber-300">Suggested Fix: {lastDiag.suggested_fix}</div>
              </div>
            )}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 text-sm space-y-2">
                <h3 className="font-semibold text-[#eeeeee] mb-2">Deep Scanner Report</h3>
                <div className="text-[#b4b4b4]">Language: <span className="text-[#eeeeee]">{a?.detected_language || project.runtime}</span></div>
                <div className="text-[#b4b4b4]">Framework: <span className="text-[#eeeeee]">{a?.framework || project.framework}</span></div>
                <div className="text-[#b4b4b4]">Hosted Domain: <code className="text-[#eeeeee]">{project.custom_domain || `${project.slug}.localhost`}</code></div>
                <div className="text-[#b4b4b4]">Entry Point: <code className="text-[#eeeeee]">{project.entry_point || "-"}</code></div>
                <div className="text-[#b4b4b4]">Install Cmd: <code className="text-[#eeeeee]">{project.install_command || "-"}</code></div>
                <div className="text-[#b4b4b4]">Build Cmd: <code className="text-[#eeeeee]">{project.build_command || "-"}</code></div>
                <div className="text-[#b4b4b4]">Start Cmd: <code className="text-[#eeeeee]">{project.start_command || "-"}</code></div>
                <div className="text-[#b4b4b4]">Dependencies: <span className="text-[#eeeeee]">{(a?.dependencies || []).join(", ") || "None"}</span></div>
              </div>
              <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 text-sm space-y-2">
                <h3 className="font-semibold text-[#eeeeee] mb-2">Potential Issues &amp; Security</h3>
                {(a?.missing_requirements || []).map((m, i) => (
                  <div key={i} className="p-2.5 rounded-[10px] bg-rose-500/15 text-rose-300 text-xs">{m}</div>
                ))}
                {(a?.potential_issues || []).map((m, i) => (
                  <div key={i} className="p-2.5 rounded-[10px] bg-amber-500/15 text-amber-300 text-xs">{m}</div>
                ))}
                {!(a?.missing_requirements?.length) && !(a?.potential_issues?.length) && (
                  <div className="text-emerald-400 text-xs">No blocking issues detected.</div>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "terminal" && <LiveTerminal projectId={id} />}
        {tab === "files" && <FileManager projectId={id} />}

        {tab === "env" && (
          <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 space-y-4">
            <div className="flex flex-wrap gap-2">
              <input value={envKey} onChange={(e) => setEnvKey(e.target.value)} placeholder="KEY" className="px-3 py-1.5 rounded-[10px] bg-[#303030] border border-[#606060] text-sm text-[#eeeeee]" />
              <input value={envVal} onChange={(e) => setEnvVal(e.target.value)} placeholder="value" className="px-3 py-1.5 rounded-[10px] bg-[#303030] border border-[#606060] text-sm text-[#eeeeee]" />
              <label className="flex items-center gap-1.5 text-xs text-[#b4b4b4]">
                <input type="checkbox" checked={envSecret} onChange={(e) => setEnvSecret(e.target.checked)} /> Secret
              </label>
              <button onClick={saveEnv} className="px-4 py-1.5 rounded-full bg-[#eeeeee] text-xs font-semibold text-[#050505]">Save</button>
            </div>
            <div className="space-y-2">
              {envVars.map((ev) => (
                <div key={ev.id} className="flex items-center justify-between p-2.5 rounded-[10px] bg-[#303030] text-xs text-[#eeeeee]">
                  <span><code>{ev.key}</code> = <code>{ev.value}</code></span>
                  <button onClick={() => delEnv(ev.key)} className="text-rose-400">Delete</button>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "preview" && (
          <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 space-y-3">
            {project.status === "running" && liveHref ? (
              <>
                <div className="flex flex-wrap justify-between items-center gap-2 text-xs">
                  <div className="space-y-0.5">
                    <div>
                      Site Path:{" "}
                      <a href={siteUrl} target="_blank" className="text-[#eeeeee] underline">
                        {siteUrl}
                      </a>
                    </div>
                    <div className="text-[#7b7b7b]">
                      Domain: <code className="text-[#b4b4b4]">{project.custom_domain || `${project.slug}.localhost`}</code> · Local Subdomain:{" "}
                      <code className="text-[#b4b4b4]">{project.slug}.localhost</code>
                    </div>
                  </div>
                  <a href={siteUrl} target="_blank" className="px-3.5 py-1.5 rounded-full bg-[#eeeeee] text-[#050505] font-medium">
                    Open in New Tab
                  </a>
                </div>
                <iframe src={siteUrl} className="w-full h-[520px] rounded-[16px] bg-white border border-[#606060]" />
              </>
            ) : (
              <div className="text-sm text-[#7b7b7b]">Preview is available once a web application is running.</div>
            )}
          </div>
        )}

        {tab === "deployments" && (
          <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs text-[#7b7b7b] border-b border-[#303030]"><th className="py-2">Version</th><th>Trigger</th><th>Status</th><th>Duration</th><th>Rollback</th></tr></thead>
              <tbody>
                {deployments.map((d) => (
                  <tr key={d.id} className="border-b border-[#303030]">
                    <td className="py-2 text-[#eeeeee]">v{d.version}</td>
                    <td className="text-[#b4b4b4]">{d.trigger_type}</td>
                    <td><StatusBadge status={d.status} /></td>
                    <td className="text-[#b4b4b4]">{d.duration_ms} ms</td>
                    <td>{d.snapshot_dir ? <button onClick={() => act(`rollback/${d.id}`)} className="px-2.5 py-1 rounded-full bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">Rollback</button> : "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "config" && (
          <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div>
                <label className="text-xs text-[#7b7b7b]">Name</label>
                <input value={cfg.name || ""} onChange={(e) => setCfg({ ...cfg, name: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-[#eeeeee]" />
              </div>
              <div>
                <label className="text-xs text-[#7b7b7b]">Custom Domain / Subdomain</label>
                <div className="flex gap-2 mt-1">
                  <input value={cfg.custom_domain || ""} onChange={(e) => setCfg({ ...cfg, custom_domain: e.target.value })} placeholder="hosting.myurl" className="flex-1 px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-[#eeeeee]" />
                  <button type="button" onClick={checkDomainCfg} className="px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]">Check</button>
                </div>
                {domainNote && <div className="text-[11px] text-[#b4b4b4] mt-1">{domainNote}</div>}
              </div>
              <div>
                <label className="text-xs text-[#7b7b7b]">Entry Point</label>
                <input value={cfg.entry_point || ""} onChange={(e) => setCfg({ ...cfg, entry_point: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-[#eeeeee]" />
              </div>
              <div>
                <label className="text-xs text-[#7b7b7b]">Start Command</label>
                <input value={cfg.start_command || ""} onChange={(e) => setCfg({ ...cfg, start_command: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-[#eeeeee]" />
              </div>
              <div>
                <label className="text-xs text-[#7b7b7b]">Restart Policy</label>
                <select
                  value={cfg.restart_policy || "unless-stopped"}
                  onChange={(e) => setCfg({ ...cfg, restart_policy: e.target.value as Project["restart_policy"] })}
                  className="w-full mt-1 px-3 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-[#eeeeee]"
                >
                  <option value="unless-stopped">Unless stopped manually</option>
                  <option value="always">Always restart</option>
                  <option value="on-failure">Restart on failure</option>
                  <option value="never">Never restart</option>
                </select>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button onClick={saveCfg} className="px-4 py-2 rounded-full bg-[#eeeeee] text-xs font-semibold text-[#050505]">Save Configuration</button>
              {cfgMsg && <span className="text-xs text-[#b4b4b4]">{cfgMsg}</span>}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
