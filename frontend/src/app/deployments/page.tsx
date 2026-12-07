"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import AppShell, { StatusBadge } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import type { Deployment } from "@/lib/types";

export default function DeploymentsPage() {
  const [deps, setDeps] = useState<Deployment[]>([]);
  useEffect(() => {
    apiFetch<{ deployments: Deployment[] }>("/api/deployments").then((d) => setDeps(d.deployments));
  }, []);
  return (
    <AppShell title="Deployments">
      <div className="rounded-2xl border border-slate-800 bg-[#111622] p-5">
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-slate-400 border-b border-slate-800"><th className="py-2">Project</th><th>Ver</th><th>Runtime</th><th>Trigger</th><th>Status</th><th>Duration</th></tr></thead>
          <tbody>
            {deps.map((d) => (
              <tr key={d.id} className="border-b border-slate-800/60">
                <td className="py-2"><Link href={`/projects/${d.project_id}`} className="text-cyan-400 hover:underline">{d.project_name}</Link></td>
                <td>v{d.version}</td>
                <td>{d.runtime}</td>
                <td>{d.trigger_type}</td>
                <td><StatusBadge status={d.status} /></td>
                <td>{d.duration_ms} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
