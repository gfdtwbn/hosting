"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell, { StatusBadge } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);

  const load = () => {
    apiFetch<{ projects: Project[] }>("/api/projects").then((d) => setProjects(d.projects));
  };

  useEffect(() => {
    load();
  }, []);

  const act = async (id: string, action: string) => {
    await apiFetch(`/api/projects/${id}/${action}`, { method: "POST", json: {} }).catch(() => {});
    load();
  };

  const del = async (id: string) => {
    if (!confirm("Delete project permanently?")) return;
    await apiFetch(`/api/projects/${id}`, { method: "DELETE" });
    load();
  };

  return (
    <AppShell title="My Projects">
      <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-400 border-b border-slate-800">
              <th className="py-3">Project</th>
              <th>Runtime / Framework</th>
              <th>Port</th>
              <th>CPU / RAM</th>
              <th>Restarts</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {projects.map((p) => (
              <tr key={p.id} className="border-b border-slate-800/60">
                <td className="py-3">
                  <Link href={`/projects/${p.id}`} className="font-semibold text-cyan-400 hover:underline">
                    {p.name}
                  </Link>
                  <div className="text-xs text-slate-500">{p.slug}</div>
                </td>
                <td>{p.runtime} / {p.framework}</td>
                <td>{p.port || "-"}</td>
                <td>{p.cpu_percent || 0}% / {p.memory_mb || 0} MB</td>
                <td>{p.restart_count || 0}</td>
                <td><StatusBadge status={p.status} /></td>
                <td className="flex gap-1.5 py-3">
                  <Link href={`/projects/${p.id}`} className="px-2.5 py-1 rounded-lg bg-slate-800 text-xs">Open</Link>
                  {p.status === "running" ? (
                    <>
                      <button onClick={() => act(p.id, "restart")} className="px-2.5 py-1 rounded-lg bg-slate-800 text-xs">Restart</button>
                      <button onClick={() => act(p.id, "stop")} className="px-2.5 py-1 rounded-lg bg-rose-500/20 text-rose-300 text-xs">Stop</button>
                    </>
                  ) : (
                    <button onClick={() => act(p.id, "deploy")} className="px-2.5 py-1 rounded-lg bg-emerald-500/20 text-emerald-300 text-xs">Deploy</button>
                  )}
                  <button onClick={() => del(p.id)} className="px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-400 text-xs">Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
