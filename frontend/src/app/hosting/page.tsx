"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import AppShell, { StatusBadge } from "@/components/AppShell";
import { API_BASE, apiFetch, getToken } from "@/lib/api";
import type { Project } from "@/lib/types";

interface DomainCheckResult {
  available: boolean;
  normalized_slug: string;
  custom_domain: string;
  reason: string;
  suggestions: string[];
}

export default function WebsiteHostingPage() {
  const router = useRouter();
  const [domainName, setDomainName] = useState("");
  const [checkRes, setCheckRes] = useState<DomainCheckResult | null>(null);
  const [sites, setSites] = useState<Project[]>([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [hostedSlug, setHostedSlug] = useState("");
  const [hostedId, setHostedId] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const loadSites = async () => {
    const res = await apiFetch<{ projects: Project[] }>("/api/projects");
    setSites(res.projects.filter((p) => p.runtime === "html" || p.framework === "static-site" || p.preview_url || p.custom_domain));
  };

  useEffect(() => {
    loadSites().catch(() => {});
  }, []);

  const checkDomain = async (val: string) => {
    if (!val.trim()) {
      setCheckRes(null);
      return;
    }
    const res = await apiFetch<DomainCheckResult>(`/api/domains/check?name=${encodeURIComponent(val)}`);
    setCheckRes(res);
  };

  const hostWebsite = async () => {
    const files = fileRef.current?.files;
    if (!domainName.trim()) {
      setStatusMsg("Please enter a domain / site name");
      return;
    }
    if (!files?.length) {
      setStatusMsg("Please select a website ZIP or HTML files");
      return;
    }
    const chk = await apiFetch<DomainCheckResult>(`/api/domains/check?name=${encodeURIComponent(domainName)}`);
    setCheckRes(chk);
    if (!chk.available) {
      setStatusMsg(chk.reason);
      return;
    }

    const fd = new FormData();
    fd.append("name", chk.normalized_slug);
    fd.append("domain_name", domainName);
    fd.append("auto_deploy", "true");
    fd.append("async_deploy", "true");
    fd.append("update_existing", "false");
    Array.from(files).forEach((f) => {
      fd.append("files", f, f.name);
      fd.append("rel_paths", f.name);
    });

    setStatusMsg("Uploading & deploying website...");
    const res = await fetch(`${API_BASE}/api/projects/upload`, {
      method: "POST",
      headers: { Authorization: `Bearer ${getToken()}` },
      body: fd,
    });
    const data = await res.json();
    if (!res.ok) {
      setStatusMsg(data.error || "Upload failed");
      return;
    }
    setHostedSlug(data.project.slug);
    setHostedId(data.project.id);
    setStatusMsg(`Deploying! Live at /site/${data.project.slug}/ and ${data.project.custom_domain}`);
    loadSites();
  };

  const deleteSite = async (pid: string) => {
    if (!confirm("Delete this hosted site?")) return;
    await apiFetch(`/api/projects/${pid}`, { method: "DELETE" });
    loadSites();
  };

  return (
    <AppShell title="Website Hosting & Domains">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-6 space-y-4">
          <h2 className="text-base font-semibold text-[#eeeeee]">Host Website from ZIP</h2>
          <p className="text-xs text-[#7b7b7b]">
            Upload HTML/CSS/JS, Vite/React builds, or web apps. Pick any custom domain like{" "}
            <code className="text-[#eeeeee]">hosting.myurl</code> and AutoHost checks availability &amp; serves it automatically.
          </p>
          <div>
            <label className="block text-[11px] uppercase tracking-wider text-[#7b7b7b] mb-1.5">Domain / Site Name</label>
            <div className="flex gap-2">
              <input
                value={domainName}
                onChange={(e) => {
                  setDomainName(e.target.value);
                  checkDomain(e.target.value).catch(() => {});
                }}
                placeholder="hosting.myurl or mybrand"
                className="flex-1 px-3.5 py-2.5 rounded-[10px] bg-[#303030] border border-[#606060] text-sm text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
              />
              <button
                type="button"
                onClick={() => checkDomain(domainName)}
                className="px-3.5 py-2 rounded-[10px] bg-[#303030] border border-[#606060] text-xs text-[#eeeeee] hover:border-[#eeeeee]"
              >
                Check
              </button>
            </div>
            {checkRes && (
              <div className="text-xs mt-2 space-y-1.5">
                <div className={checkRes.available ? "text-emerald-400" : "text-rose-400"}>
                  {checkRes.available
                    ? `Available! Will host as ${checkRes.custom_domain}, /site/${checkRes.normalized_slug}/ & ${checkRes.normalized_slug}.localhost`
                    : `${checkRes.reason}`}
                </div>
                {!checkRes.available && checkRes.suggestions?.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 text-[#b4b4b4]">
                    <span>Available alternatives:</span>
                    {checkRes.suggestions.map((s) => (
                      <button
                        key={s}
                        type="button"
                        onClick={() => {
                          setDomainName(s);
                          checkDomain(s).catch(() => {});
                        }}
                        className="px-2.5 py-0.5 rounded-full bg-[#303030] border border-[#b4b4b4]/40 text-[#eeeeee]"
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
          <div>
            <label className="block text-[11px] uppercase tracking-wider text-[#7b7b7b] mb-1.5">Website ZIP / HTML Files</label>
            <input
              ref={fileRef}
              type="file"
              multiple
              accept=".zip,.tar,.tar.gz,.tgz,.html,.css,.js,.json,.png,.jpg,.svg"
              className="text-xs text-[#b4b4b4] file:mr-3 file:py-2 file:px-3.5 file:rounded-full file:border-0 file:bg-[#303030] file:text-[#eeeeee] hover:file:bg-[#3f3f3f]"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={hostWebsite}
              className="px-5 py-2 rounded-full bg-[#eeeeee] hover:bg-[#ffffff] text-xs font-semibold text-[#050505]"
            >
              Upload &amp; Host Website
            </button>
            {hostedId && (
              <button
                type="button"
                onClick={() => router.push(`/projects/${hostedId}`)}
                className="px-4 py-2 rounded-full bg-[#303030] border border-[#b4b4b4]/40 text-xs text-[#eeeeee]"
              >
                View Live Logs &amp; Preview
              </button>
            )}
            {hostedSlug && (
              <a
                href={`/site/${hostedSlug}/`}
                target="_blank"
                className="px-4 py-2 rounded-full bg-[#303030] border border-[#b4b4b4]/40 text-xs text-[#eeeeee]"
              >
                Open /site/{hostedSlug}/
              </a>
            )}
          </div>
          {statusMsg && <div className="text-xs text-[#b4b4b4]">{statusMsg}</div>}
        </div>

        <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-6">
          <h2 className="text-base font-semibold text-[#eeeeee] mb-3">Hosted Websites ({sites.length})</h2>
          <div className="space-y-2.5">
            {sites.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-[16px] bg-[#303030] border border-[#606060] text-xs">
                <div>
                  <div className="font-semibold text-sm text-[#eeeeee]">{s.slug}</div>
                  <div className="text-[#b4b4b4]">{s.custom_domain || `${s.slug}.localhost`}</div>
                  {s.status === "running" && (
                    <div className="text-[11px] text-[#7b7b7b] mt-0.5">
                      Path: <code>/site/{s.slug}/</code> · Subdomain: <code>{s.slug}.localhost</code>
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={s.status} />
                  {s.status === "running" && (
                    <a
                      href={`/site/${s.slug}/`}
                      target="_blank"
                      className="px-3 py-1 rounded-full bg-[#eeeeee] text-[#050505] font-medium"
                    >
                      Open
                    </a>
                  )}
                  <Link href={`/projects/${s.id}`} className="px-3 py-1 rounded-full bg-[#191919] border border-[#606060] text-[#eeeeee]">
                    Manage
                  </Link>
                  <button
                    onClick={() => deleteSite(s.id)}
                    className="px-2.5 py-1 rounded-full bg-[#191919] border border-[#606060] text-[#b4b4b4] hover:text-[#eeeeee]"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
            {sites.length === 0 && (
              <div className="text-xs text-[#7b7b7b] py-4">No hosted websites yet. Upload a ZIP on the left!</div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
