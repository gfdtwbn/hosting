"use client";

import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import type { LogEntry } from "@/lib/types";

export default function LogsPage() {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  useEffect(() => {
    apiFetch<{ logs: LogEntry[] }>("/api/logs?limit=250").then((d) => setLogs(d.logs));
  }, []);
  return (
    <AppShell title="Global Logs">
      <div className="rounded-2xl border border-slate-800 bg-[#05070b] p-4 font-mono text-xs h-[540px] overflow-y-auto space-y-0.5">
        {logs.map((l) => (
          <div key={l.id} className={l.level === "ERROR" ? "text-rose-400" : l.level === "WARNING" ? "text-amber-300" : "text-sky-300"}>
            [{l.created_at.slice(11, 19)}] [{l.project_id}] [{l.level}] {l.message}
          </div>
        ))}
      </div>
    </AppShell>
  );
}
