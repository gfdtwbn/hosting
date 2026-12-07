"use client";

import React from "react";
import AppShell from "@/components/AppShell";

export default function DocsPage() {
  return (
    <AppShell title="Documentation">
      <div className="rounded-2xl border border-slate-800 bg-[#111622] p-6 space-y-4 text-sm leading-relaxed">
        <h2 className="text-lg font-bold">AutoHost Platform Guide</h2>
        <p className="text-slate-300">
          AutoHost inspects uploaded archives and files recursively, identifies languages, frameworks, dependency manifests,
          and entry points, installs dependencies inside isolated environments, runs apps with CPU/RAM/PID limits, and routes
          web previews through a reverse proxy.
        </p>
        <h3 className="font-semibold text-base">Supported Runtimes</h3>
        <ul className="list-disc pl-5 text-slate-300 space-y-1">
          <li>Python (Scripts, FastAPI, Flask, Django, Streamlit)</li>
          <li>JavaScript / TypeScript (Node.js, Express, Next.js, React, Vite)</li>
          <li>Static HTML/CSS/JS websites</li>
          <li>PHP, Go, Ruby, Java (with Docker or local toolchain)</li>
        </ul>
        <h3 className="font-semibold text-base">Automatic Recovery Policies</h3>
        <p className="text-slate-300">
          Every project persists its desired state, start command, port, and encrypted environment variables in PostgreSQL.
          The Project Recovery Manager reconnects to running containers across backend restarts and automatically restarts
          eligible projects after server reboots or unexpected crashes using exponential backoff.
        </p>
      </div>
    </AppShell>
  );
}
