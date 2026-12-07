"use client";

import React, { useEffect, useRef, useState } from "react";
import { Download, Pause, Play, Trash2, Copy } from "lucide-react";
import { API_BASE, apiFetch, getToken } from "@/lib/api";
import type { LogEntry } from "@/lib/types";

export default function LiveTerminal({ projectId }: { projectId: string }) {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [level, setLevel] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");
  const [paused, setPaused] = useState(false);
  const [connected, setConnected] = useState(false);
  const termRef = useRef<HTMLDivElement>(null);
  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    const tok = encodeURIComponent(getToken());
    const es = new EventSource(`${API_BASE}/api/logs/stream?project_id=${encodeURIComponent(projectId)}&token=${tok}`);
    es.onopen = () => setConnected(true);
    es.onmessage = (ev) => {
      if (pausedRef.current) return;
      try {
        const entry = JSON.parse(ev.data) as LogEntry;
        setLogs((prev) => [...prev.slice(-800), entry]);
      } catch {}
    };
    es.onerror = () => setConnected(false);
    return () => es.close();
  }, [projectId]);

  useEffect(() => {
    if (!paused && termRef.current) {
      termRef.current.scrollTop = termRef.current.scrollHeight;
    }
  }, [logs, paused]);

  const filtered = logs.filter((l) => {
    if (level !== "ALL" && l.level !== level) return false;
    if (search && !l.message.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  const clearLogs = async () => {
    await apiFetch(`/api/projects/${projectId}/logs`, { method: "DELETE" });
    setLogs([]);
  };

  const copyAll = () => {
    const text = filtered.map((l) => `[${l.created_at}] [${l.level}] [${l.source}] ${l.message}`).join("\n");
    navigator.clipboard.writeText(text);
  };

  const colorMap: Record<string, string> = {
    INFO: "text-sky-300",
    WARNING: "text-amber-300",
    ERROR: "text-rose-400",
    DEBUG: "text-slate-400",
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0b0e14] p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className={`px-2.5 py-0.5 rounded-full text-xs border ${connected ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" : "bg-amber-500/15 text-amber-300 border-amber-500/30"}`}>
            {connected ? "Live Stream Connected" : "Connecting..."}
          </span>
          <select value={level} onChange={(e) => setLevel(e.target.value)} className="px-2.5 py-1 rounded-lg bg-[#171e2e] border border-slate-700 text-xs">
            <option value="ALL">ALL</option>
            <option value="INFO">INFO</option>
            <option value="WARNING">WARNING</option>
            <option value="ERROR">ERROR</option>
            <option value="DEBUG">DEBUG</option>
          </select>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter logs..."
            className="px-2.5 py-1 rounded-lg bg-[#171e2e] border border-slate-700 text-xs w-48"
          />
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setPaused(!paused)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 text-xs">
            {paused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
            {paused ? "Resume" : "Pause"}
          </button>
          <button onClick={copyAll} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 text-xs">
            <Copy className="w-3.5 h-3.5" /> Copy
          </button>
          <a
            href={`${API_BASE}/api/projects/${projectId}/logs/download?token=${encodeURIComponent(getToken())}`}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 text-xs"
          >
            <Download className="w-3.5 h-3.5" /> Download
          </a>
          <button onClick={clearLogs} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-300 text-xs">
            <Trash2 className="w-3.5 h-3.5" /> Clear
          </button>
        </div>
      </div>

      <div ref={termRef} className="h-[420px] overflow-y-auto rounded-xl bg-[#05070b] border border-slate-800/80 p-3 font-mono text-xs leading-relaxed">
        {filtered.map((l, idx) => (
          <div key={`${l.id}-${idx}`} className={colorMap[l.level] || "text-slate-200"}>
            <span className="text-slate-500">[{l.created_at.slice(11, 19)}]</span>{" "}
            <span className="font-semibold">[{l.level}]</span>{" "}
            <span className="text-indigo-400">[{l.source}]</span> {l.message}
          </div>
        ))}
        {!filtered.length && <div className="text-slate-500">Waiting for logs...</div>}
      </div>
    </div>
  );
}
