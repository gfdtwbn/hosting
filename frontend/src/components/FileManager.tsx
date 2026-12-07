"use client";

import React, { useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { FilePlus, FolderPlus, Save, Search, Trash2, UploadCloud } from "lucide-react";
import { API_BASE, apiFetch, formatBytes, getToken } from "@/lib/api";
import type { FileTreeNode } from "@/lib/types";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), { ssr: false });

function langFromPath(path: string): string {
  if (path.endsWith(".py")) return "python";
  if (path.endsWith(".ts") || path.endsWith(".tsx")) return "typescript";
  if (path.endsWith(".js") || path.endsWith(".jsx") || path.endsWith(".mjs")) return "javascript";
  if (path.endsWith(".json")) return "json";
  if (path.endsWith(".html")) return "html";
  if (path.endsWith(".css")) return "css";
  if (path.endsWith(".md")) return "markdown";
  if (path.endsWith(".yml") || path.endsWith(".yaml")) return "yaml";
  return "plaintext";
}

export default function FileManager({ projectId }: { projectId: string }) {
  const [tree, setTree] = useState<FileTreeNode[]>([]);
  const [selectedPath, setSelectedPath] = useState("");
  const [content, setContent] = useState("");
  const [fileMeta, setFileMeta] = useState<{ size: number; mime: string } | null>(null);
  const [searchQ, setSearchQ] = useState("");
  const [msg, setMsg] = useState("");
  const [autoRedeploy, setAutoRedeploy] = useState(true);
  const uploadInputRef = useRef<HTMLInputElement>(null);

  const loadTree = async () => {
    const res = await apiFetch<{ tree: FileTreeNode[] }>(`/api/projects/${projectId}/files`);
    setTree(res.tree);
  };

  useEffect(() => {
    loadTree();
  }, [projectId]);

  const openFile = async (path: string) => {
    try {
      const res = await apiFetch<{ path: string; content: string; size: number; mime: string }>(
        `/api/projects/${projectId}/files/read?path=${encodeURIComponent(path)}`
      );
      setSelectedPath(res.path);
      setContent(res.content);
      setFileMeta({ size: res.size, mime: res.mime });
      setMsg("");
    } catch (e: unknown) {
      setMsg((e as Error).message);
    }
  };

  const saveFile = async () => {
    if (!selectedPath) return;
    await apiFetch(`/api/projects/${projectId}/files/write`, {
      method: "POST",
      json: { path: selectedPath, content },
    });
    setMsg("Saved");
    loadTree();
  };

  const createFile = async () => {
    const p = prompt("Enter new file path (e.g. src/app.py):");
    if (!p) return;
    await apiFetch(`/api/projects/${projectId}/files/write`, { method: "POST", json: { path: p, content: "" } });
    await loadTree();
    openFile(p);
  };

  const createFolder = async () => {
    const p = prompt("Enter folder path:");
    if (!p) return;
    await apiFetch(`/api/projects/${projectId}/files/mkdir`, { method: "POST", json: { path: p } });
    loadTree();
  };

  const removePath = async (targetPath: string) => {
    if (!targetPath || !confirm(`Delete ${targetPath}? (Project DB & env stay intact)`)) return;
    await apiFetch(`/api/projects/${projectId}/files?path=${encodeURIComponent(targetPath)}`, { method: "DELETE" });
    if (selectedPath === targetPath) {
      setSelectedPath("");
      setContent("");
    }
    loadTree();
  };

  const uploadExtra = async (files: FileList) => {
    if (!files.length) return;
    const fd = new FormData();
    Array.from(files).forEach((f) => {
      fd.append("files", f, f.name);
      fd.append("rel_paths", f.name);
    });
    const res = await fetch(`${API_BASE}/api/projects/${projectId}/files/upload?auto_deploy=${autoRedeploy}`, {
      method: "POST",
      headers: { Authorization: `Bearer ${getToken()}` },
      body: fd,
    });
    if (res.ok) {
      setMsg(autoRedeploy ? "Uploaded & redeployed on same DB" : "Uploaded & re-scanned");
      loadTree();
    }
  };

  const renderNodes = (nodes: FileTreeNode[], depth = 0): React.ReactNode =>
    nodes.map((n) => {
      if (n.type === "directory") {
        return (
          <div key={n.path}>
            <div className="flex items-center justify-between px-2 py-1 text-xs font-semibold text-slate-300" style={{ paddingLeft: depth * 12 + 8 }}>
              <span>📁 {n.name}</span>
              <button onClick={() => removePath(n.path)} className="text-rose-400 hover:text-rose-300 px-1" title="Delete folder">
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
            {n.children && renderNodes(n.children, depth + 1)}
          </div>
        );
      }
      if (searchQ && !n.path.toLowerCase().includes(searchQ.toLowerCase())) return null;
      return (
        <div
          key={n.path}
          onClick={() => openFile(n.path)}
          className={`w-full cursor-pointer flex items-center justify-between px-2 py-1 rounded-lg text-xs hover:bg-slate-800 ${
            selectedPath === n.path ? "bg-indigo-500/20 text-indigo-300" : "text-slate-300"
          }`}
          style={{ paddingLeft: depth * 12 + 8 }}
        >
          <span className="truncate">📄 {n.name}</span>
          <span className="flex items-center gap-1.5">
            <span className="text-[10px] text-slate-500">{formatBytes(n.size)}</span>
            <button
              onClick={(e) => {
                e.stopPropagation();
                removePath(n.path);
              }}
              className="text-rose-400 hover:text-rose-300"
              title="Delete file"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          </span>
        </div>
      );
    });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div className="lg:col-span-4 rounded-2xl border border-slate-800 bg-[#111622] p-3 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase text-slate-400">Files</span>
          <div className="flex gap-1">
            <button onClick={() => uploadInputRef.current?.click()} className="p-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white" title="Upload / Replace File">
              <UploadCloud className="w-3.5 h-3.5" />
            </button>
            <button onClick={createFile} className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700" title="New File">
              <FilePlus className="w-3.5 h-3.5" />
            </button>
            <button onClick={createFolder} className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700" title="New Folder">
              <FolderPlus className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
        <input ref={uploadInputRef} type="file" multiple className="hidden" onChange={(e) => e.target.files && uploadExtra(e.target.files)} />
        <label className="flex items-center gap-1.5 text-[11px] text-slate-400">
          <input type="checkbox" checked={autoRedeploy} onChange={(e) => setAutoRedeploy(e.target.checked)} />
          Auto-redeploy on upload (same DB)
        </label>
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-500" />
          <input
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
            placeholder="Filter files..."
            className="w-full pl-8 pr-2 py-1.5 rounded-lg bg-[#171e2e] border border-slate-700 text-xs"
          />
        </div>
        <div className="max-h-[420px] overflow-y-auto space-y-0.5">{renderNodes(tree)}</div>
      </div>

      <div className="lg:col-span-8 rounded-2xl border border-slate-800 bg-[#111622] p-3 space-y-2">
        <div className="flex items-center justify-between">
          <div className="text-xs font-mono text-slate-300">
            {selectedPath || "Select a file"}
            {fileMeta && <span className="ml-2 text-slate-500">({formatBytes(fileMeta.size)} · {fileMeta.mime})</span>}
            {msg && <span className="ml-2 text-emerald-400">{msg}</span>}
          </div>
          <div className="flex gap-2">
            <button onClick={saveFile} disabled={!selectedPath} className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-indigo-600 disabled:opacity-40 text-xs text-white">
              <Save className="w-3.5 h-3.5" /> Save
            </button>
            <button onClick={() => removePath(selectedPath)} disabled={!selectedPath} className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-rose-500/20 disabled:opacity-40 text-xs text-rose-300">
              <Trash2 className="w-3.5 h-3.5" /> Delete
            </button>
          </div>
        </div>
        <div className="h-[440px] rounded-xl overflow-hidden border border-slate-800">
          <MonacoEditor
            height="100%"
            theme="vs-dark"
            language={langFromPath(selectedPath)}
            value={content}
            onChange={(val) => setContent(val || "")}
            options={{ minimap: { enabled: false }, fontSize: 13 }}
          />
        </div>
      </div>
    </div>
  );
}
