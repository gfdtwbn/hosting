"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const [health, setHealth] = useState<{ database: string; runtime_engine: string; available_runtimes: Record<string, boolean> } | null>(null);
  useEffect(() => {
    apiFetch<{ database: string; runtime_engine: string; available_runtimes: Record<string, boolean> }>("/api/health").then(setHealth);
  }, []);
  return (
    <AppShell title="Settings">
      <div className="rounded-2xl border border-slate-800 bg-[#111622] p-6 space-y-4 text-sm">
        <h2 className="text-base font-semibold">Platform Runtime & Isolation</h2>
        {health && (
          <>
            <div>Database: <code>{health.database}</code></div>
            <div>Execution Engine: <code>{health.runtime_engine}</code></div>
            <div className="flex flex-wrap gap-2 pt-2">
              {Object.entries(health.available_runtimes).map(([k, v]) => (
                <span key={k} className={`px-2.5 py-1 rounded-full text-xs border ${v ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" : "bg-slate-800 text-slate-400 border-slate-700"}`}>
                  {k}: {v ? "available" : "missing"}
                </span>
              ))}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
