"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function AnalyticsPage() {
  const [data, setData] = useState<{ projects: Project[]; runtime_breakdown: Record<string, number> } | null>(null);
  useEffect(() => {
    apiFetch<{ projects: Project[]; runtime_breakdown: Record<string, number> }>("/api/analytics").then(setData);
  }, []);
  return (
    <AppShell title="Analytics">
      {!data ? (
        <div className="text-sm text-slate-400">Loading analytics...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="rounded-2xl border border-slate-800 bg-[#111622] p-5 space-y-2">
            <h3 className="font-semibold mb-2">Runtime Distribution</h3>
            {Object.entries(data.runtime_breakdown).map(([rt, cnt]) => (
              <div key={rt} className="flex justify-between text-sm">
                <span>{rt}</span>
                <span className="font-bold">{cnt}</span>
              </div>
            ))}
          </div>
          <div className="rounded-2xl border border-slate-800 bg-[#111622] p-5 space-y-2">
            <h3 className="font-semibold mb-2">Resource Consumption</h3>
            {data.projects.map((p) => (
              <div key={p.id} className="flex justify-between text-xs border-b border-slate-800/60 py-1.5">
                <span>{p.name}</span>
                <span>{p.cpu_percent || 0}% CPU · {p.memory_mb || 0} MB RAM · {p.restart_count || 0} restarts</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </AppShell>
  );
}
