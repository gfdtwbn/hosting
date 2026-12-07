"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell, { StatusBadge } from "@/components/AppShell";
import { apiFetch, formatBytes } from "@/lib/api";
import type { Deployment, Project } from "@/lib/types";

interface OverviewResponse {
  stats: {
    total_projects: number;
    running_projects: number;
    stopped_projects: number;
    failed_deployments: number;
    total_deployments: number;
    total_storage_bytes: number;
  };
  recent_deployments: Deployment[];
  projects: Project[];
  recovery: { state: string; reconnected: number; restarted: number; skipped_manual: number; last_scan_at: string | null };
  runtime_engine: string;
}

export default function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);

  useEffect(() => {
    apiFetch<OverviewResponse>("/api/dashboard/overview").then(setData).catch(() => {});
  }, []);

  return (
    <AppShell title="Overview">
      {!data ? (
        <div className="rounded-2xl border border-slate-800 bg-[#111622] p-6 text-sm text-slate-400">Loading dashboard metrics...</div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Total Projects</div>
              <div className="text-2xl font-bold mt-1">{data.stats.total_projects}</div>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Running</div>
              <div className="text-2xl font-bold mt-1 text-emerald-400">{data.stats.running_projects}</div>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Stopped</div>
              <div className="text-2xl font-bold mt-1">{data.stats.stopped_projects}</div>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Failed Deploys</div>
              <div className="text-2xl font-bold mt-1 text-rose-400">{data.stats.failed_deployments}</div>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Storage</div>
              <div className="text-2xl font-bold mt-1">{formatBytes(data.stats.total_storage_bytes)}</div>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4">
              <div className="text-xs uppercase text-slate-400">Deployments</div>
              <div className="text-2xl font-bold mt-1">{data.stats.total_deployments}</div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="font-semibold text-sm">Project Recovery Manager ({data.runtime_engine} engine)</div>
              <div className="text-xs text-slate-400">
                Reconnected: {data.recovery.reconnected} · Restarted: {data.recovery.restarted} · Manual stopped preserved: {data.recovery.skipped_manual}
              </div>
            </div>
            <StatusBadge status="running" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-5">
              <div className="flex justify-between items-center mb-3">
                <h2 className="font-semibold">Recent Projects</h2>
                <Link href="/projects" className="text-xs text-indigo-400 hover:underline">View all</Link>
              </div>
              <div className="space-y-2">
                {data.projects.map((p) => (
                  <Link
                    key={p.id}
                    href={`/projects/${p.id}`}
                    className="flex items-center justify-between p-3 rounded-xl bg-[#171e2e]/70 hover:bg-[#171e2e] border border-slate-800/80"
                  >
                    <div>
                      <div className="font-medium text-sm">{p.name}</div>
                      <div className="text-xs text-slate-400">{p.runtime} / {p.framework}</div>
                    </div>
                    <StatusBadge status={p.status} />
                  </Link>
                ))}
                {!data.projects.length && <p className="text-xs text-slate-500">No projects yet. Upload your first project.</p>}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#111622]/90 p-5">
              <div className="flex justify-between items-center mb-3">
                <h2 className="font-semibold">Recent Deployments</h2>
                <Link href="/deployments" className="text-xs text-indigo-400 hover:underline">View all</Link>
              </div>
              <div className="space-y-2">
                {data.recent_deployments.map((d) => (
                  <div key={d.id} className="flex items-center justify-between p-3 rounded-xl bg-[#171e2e]/70 border border-slate-800/80">
                    <div>
                      <div className="font-medium text-sm">{d.project_name} · v{d.version}</div>
                      <div className="text-xs text-slate-400">{d.trigger_type} · {d.duration_ms} ms</div>
                    </div>
                    <StatusBadge status={d.status} />
                  </div>
                ))}
                {!data.recent_deployments.length && <p className="text-xs text-slate-500">No deployments yet.</p>}
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
