"use client";

import React, { useEffect, useState } from "react";
import AppShell, { StatusBadge } from "@/components/AppShell";
import UploadDropzone from "@/components/UploadDropzone";
import { apiFetch, formatBytes } from "@/lib/api";

interface UploadRow {
  id: string;
  filename: string;
  size_bytes: number;
  status: string;
  created_at: string;
}

export default function UploadPage() {
  const [history, setHistory] = useState<UploadRow[]>([]);

  const loadHistory = () => {
    apiFetch<{ uploads: UploadRow[] }>("/api/uploads/history")
      .then((d) => setHistory(d.uploads))
      .catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const deleteHistory = async (id: string) => {
    await apiFetch(`/api/uploads/history/${id}`, { method: "DELETE" }).catch(() => {});
    loadHistory();
  };

  return (
    <AppShell title="Upload & Auto-Detect">
      <div className="space-y-6">
        <UploadDropzone />
        <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-6">
          <h3 className="font-semibold text-[#eeeeee] mb-3">Upload History</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[#7b7b7b] border-b border-[#303030]">
                <th className="py-2">Filename</th>
                <th>Size</th>
                <th>Status</th>
                <th>Date</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {history.map((u) => (
                <tr key={u.id} className="border-b border-[#303030]">
                  <td className="py-2.5 text-[#eeeeee]">{u.filename}</td>
                  <td className="text-[#b4b4b4]">{formatBytes(u.size_bytes)}</td>
                  <td>
                    <StatusBadge status={u.status === "completed" ? "running" : "failed"} />
                  </td>
                  <td className="text-xs text-[#7b7b7b]">{u.created_at.slice(0, 19).replace("T", " ")}</td>
                  <td className="text-right">
                    <button
                      onClick={() => deleteHistory(u.id)}
                      className="px-2.5 py-1 rounded-lg bg-[#303030] border border-[#606060] text-xs text-[#eeeeee] hover:border-[#eeeeee]"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
              {history.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-xs text-[#7b7b7b]">
                    No upload records yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
