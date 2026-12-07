"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle2, FolderUp, GitBranch, Globe, Play, RotateCcw, Sparkles, UploadCloud, XCircle } from "lucide-react";
import { API_BASE, apiFetch, formatBytes, getToken } from "@/lib/api";

interface DomainCheckResult {
  available: boolean;
  normalized_slug: string;
  custom_domain: string;
  reason: string;
  suggestions: string[];
}

export default function UploadDropzone() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const folderRef = useRef<HTMLInputElement>(null);
  const xhrRef = useRef<XMLHttpRequest | null>(null);
  const lastFilesRef = useRef<FileList | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [sourceTab, setSourceTab] = useState<"files" | "github">("files");
  const [dragging, setDragging] = useState(false);
  const [name, setName] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [githubBranch, setGithubBranch] = useState("");
  const [domainName, setDomainName] = useState("");
  const [domainCheck, setDomainCheck] = useState<DomainCheckResult | null>(null);
  const [checkingDomain, setCheckingDomain] = useState(false);
  const [autoDeploy, setAutoDeploy] = useState(true);
  const [updateExisting, setUpdateExisting] = useState(true);
  const [progress, setProgress] = useState(0);
  const [speed, setSpeed] = useState("0 MB/s");
  const [status, setStatus] = useState("");
  const [uploading, setUploading] = useState(false);
  const [cloning, setCloning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const gh = params.get("github");
    if (gh) {
      setSourceTab("github");
      setGithubUrl(gh);
    }
  }, []);

  const runDomainCheck = async (val: string) => {
    const trimmed = val.trim();
    if (!trimmed) {
      setDomainCheck(null);
      return null;
    }
    setCheckingDomain(true);
    try {
      const res = await apiFetch<DomainCheckResult>(`/api/domains/check?name=${encodeURIComponent(trimmed)}`);
      setDomainCheck(res);
      return res;
    } catch {
      setDomainCheck(null);
      return null;
    } finally {
      setCheckingDomain(false);
    }
  };

  useEffect(() => {
    if (!autoDeploy || !domainName.trim()) {
      setDomainCheck(null);
      return;
    }
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      runDomainCheck(domainName).catch(() => {});
    }, 280);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [domainName, autoDeploy]);

  const startUpload = async (files: FileList) => {
    if (!files.length) return;
    lastFilesRef.current = files;
    setError("");

    const trimmedDom = autoDeploy ? domainName.trim() : "";
    if (trimmedDom) {
      const chk = await runDomainCheck(trimmedDom);
      if (chk && !chk.available && !updateExisting) {
        setError(chk.reason || "Selected domain name is already in use.");
        return;
      }
    }

    setUploading(true);
    setProgress(0);

    const fd = new FormData();
    fd.append("name", name.trim());
    if (trimmedDom) {
      fd.append("domain_name", trimmedDom);
    }
    fd.append("auto_deploy", autoDeploy ? "true" : "false");
    fd.append("async_deploy", "true");
    fd.append("update_existing", updateExisting ? "true" : "false");
    Array.from(files).forEach((f) => {
      fd.append("files", f, f.name);
      fd.append("rel_paths", (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name);
    });

    const xhr = new XMLHttpRequest();
    xhrRef.current = xhr;
    const t0 = performance.now();
    xhr.open("POST", `${API_BASE}/api/projects/upload`);
    xhr.setRequestHeader("Authorization", `Bearer ${getToken()}`);

    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable) {
        const pct = Math.round((ev.loaded / ev.total) * 100);
        const sec = Math.max((performance.now() - t0) / 1000, 0.05);
        setProgress(pct);
        setSpeed(`${((ev.loaded / (1024 * 1024)) / sec).toFixed(2)} MB/s`);
        setStatus(`Uploading ${formatBytes(ev.loaded)} / ${formatBytes(ev.total)}`);
      }
    };
    xhr.onload = () => {
      setUploading(false);
      try {
        const res = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) {
          router.push(`/projects/${res.project.id}`);
        } else {
          setError(res.error || "Upload failed");
        }
      } catch {
        setError("Invalid response from server");
      }
    };
    xhr.onerror = () => {
      setUploading(false);
      setError("Network error during upload");
    };
    xhr.onabort = () => {
      setUploading(false);
      setStatus("Upload cancelled");
    };
    xhr.send(fd);
  };

  const handleGithubImport = async (e: React.FormEvent) => {
    e.preventDefault();
    const url = githubUrl.trim();
    if (!url) {
      setError("Please paste a GitHub repository URL.");
      return;
    }
    setError("");

    const trimmedDom = autoDeploy ? domainName.trim() : "";
    if (trimmedDom) {
      const chk = await runDomainCheck(trimmedDom);
      if (chk && !chk.available && !updateExisting) {
        setError(chk.reason || "Selected domain name is already in use.");
        return;
      }
    }

    setCloning(true);
    setProgress(45);
    setSpeed("GitHub");
    setStatus("Cloning repository, auto-detecting runtime & starting deployment...");
    try {
      const res = await apiFetch<{ project: { id: string } }>("/api/projects/import-github", {
        method: "POST",
        json: {
          github_url: url,
          branch: githubBranch.trim(),
          name: name.trim(),
          domain_name: trimmedDom,
          auto_deploy: autoDeploy,
          async_deploy: true,
          update_existing: updateExisting,
        },
      });
      setProgress(100);
      router.push(`/projects/${res.project.id}`);
    } catch (err: unknown) {
      setError((err as Error).message || "GitHub import failed");
      setProgress(0);
    } finally {
      setCloning(false);
    }
  };

  const suggestedSlug = (name || "my-app")
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-|-$/g, "") || "my-app";

  return (
    <div className="rounded-[24px] border border-[#b4b4b4]/40 bg-[#191919] p-6 space-y-5">
      {/* Source Mode Switcher */}
      <div className="flex flex-wrap items-center gap-2 border-b border-[#303030] pb-4">
        <button
          type="button"
          onClick={() => {
            setSourceTab("files");
            setError("");
          }}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs font-medium border transition-colors ${
            sourceTab === "files"
              ? "bg-[#eeeeee] text-[#050505] border-[#eeeeee]"
              : "bg-[#303030] text-[#eeeeee] border-[#606060] hover:border-[#b4b4b4]"
          }`}
        >
          <UploadCloud className="w-3.5 h-3.5" />
          Upload Files / ZIP
        </button>
        <button
          type="button"
          onClick={() => {
            setSourceTab("github");
            setError("");
          }}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs font-medium border transition-colors ${
            sourceTab === "github"
              ? "bg-[#eeeeee] text-[#050505] border-[#eeeeee]"
              : "bg-[#303030] text-[#eeeeee] border-[#606060] hover:border-[#b4b4b4]"
          }`}
        >
          <GitBranch className="w-3.5 h-3.5" />
          GitHub Repository Link
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-[11px] uppercase tracking-wider text-[#7b7b7b] mb-1.5">
            Project Name (Optional)
          </label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={sourceTab === "github" ? "Auto-detected from repo name" : "my-python-or-node-app"}
            className="w-full px-3.5 py-2.5 rounded-[10px] bg-[#303030] border border-[#606060] text-sm text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
          />
        </div>

        <div className="flex flex-col gap-2 justify-end pb-1">
          <label className="flex items-center gap-2.5 text-sm text-[#eeeeee] cursor-pointer">
            <input
              type="checkbox"
              checked={autoDeploy}
              onChange={(e) => setAutoDeploy(e.target.checked)}
              className="rounded border-[#606060] bg-[#303030]"
            />
            <span className="inline-flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#b4b4b4]" />
              Auto-Detect runtime, dependencies &amp; host domain
            </span>
          </label>
          <label className="flex items-center gap-2.5 text-xs text-[#b4b4b4] cursor-pointer">
            <input
              type="checkbox"
              checked={updateExisting}
              onChange={(e) => setUpdateExisting(e.target.checked)}
              className="rounded border-[#606060] bg-[#303030]"
            />
            Reuse same DB &amp; env if matching project/domain exists
          </label>
        </div>
      </div>

      {/* Domain Option directly inside Auto-Detect flow */}
      {autoDeploy && (
        <div className="rounded-[16px] border border-[#606060] bg-[#000000]/70 p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="inline-flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-[#b4b4b4]">
              <Globe className="w-3.5 h-3.5" />
              Auto-Detect Hosted Domain / Subdomain
            </label>
            <span className="text-[11px] text-[#7b7b7b]">
              Serves automatically at <code className="text-[#eeeeee]">/site/&lt;slug&gt;/</code> &amp; custom domain
            </span>
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              value={domainName}
              onChange={(e) => setDomainName(e.target.value)}
              placeholder="e.g. hosting.myurl or mybrand (blank = auto-assign)"
              className="flex-1 px-3.5 py-2.5 rounded-[10px] bg-[#191919] border border-[#606060] text-sm text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
            />
            <button
              type="button"
              onClick={() => runDomainCheck(domainName)}
              disabled={!domainName.trim() || checkingDomain}
              className="px-4 py-2 rounded-[10px] bg-[#303030] border border-[#b4b4b4]/50 text-xs font-medium text-[#eeeeee] hover:bg-[#3f3f3f] disabled:opacity-50"
            >
              {checkingDomain ? "Checking..." : "Check Availability"}
            </button>
          </div>

          {!domainName.trim() && (
            <div className="text-xs text-[#7b7b7b]">
              Leave blank to auto-host under{" "}
              <code className="text-[#b4b4b4]">/site/{suggestedSlug}-.../</code> or enter a custom name like{" "}
              <code className="text-[#b4b4b4]">hosting.myurl</code>.
            </div>
          )}

          {domainCheck && (
            <div className="text-xs space-y-1.5">
              {domainCheck.available ? (
                <div className="flex flex-wrap items-center gap-2 text-emerald-400">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>
                    Available! Will host at <code className="text-[#eeeeee]">{domainCheck.custom_domain}</code>,{" "}
                    <code className="text-[#eeeeee]">/site/{domainCheck.normalized_slug}/</code> &amp;{" "}
                    <code className="text-[#eeeeee]">{domainCheck.normalized_slug}.localhost</code>
                  </span>
                </div>
              ) : (
                <div className="space-y-1.5">
                  <div className="flex items-center gap-1.5 text-rose-400">
                    <XCircle className="w-3.5 h-3.5 shrink-0" />
                    <span>
                      {domainCheck.reason}
                      {updateExisting ? " (Will update existing project because Reuse DB is checked.)" : ""}
                    </span>
                  </div>
                  {domainCheck.suggestions?.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5 text-[#b4b4b4]">
                      <span>Try available:</span>
                      {domainCheck.suggestions.map((s) => (
                        <button
                          key={s}
                          type="button"
                          onClick={() => setDomainName(s)}
                          className="px-2.5 py-0.5 rounded-full bg-[#303030] border border-[#b4b4b4]/40 text-[#eeeeee] hover:border-[#eeeeee]"
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {sourceTab === "github" ? (
        <form
          onSubmit={handleGithubImport}
          className="rounded-[24px] border border-[#b4b4b4]/50 bg-[#000000]/60 p-6 space-y-4"
        >
          <div className="flex items-center gap-2.5 text-[#eeeeee]">
            <GitBranch className="w-5 h-5 text-[#eeeeee]" />
            <div>
              <h3 className="text-base font-semibold">Paste GitHub Repository URL &amp; Run</h3>
              <p className="text-xs text-[#7b7b7b]">
                Clones any public GitHub repository, detects Python / Node.js / Next.js / Static files, installs dependencies, and starts it automatically.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
            <div className="md:col-span-9">
              <label className="block text-[11px] uppercase tracking-wider text-[#7b7b7b] mb-1.5">
                GitHub URL
              </label>
              <input
                type="text"
                required
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/username/repo (or owner/repo)"
                className="w-full px-4 py-3 rounded-[14px] bg-[#191919] border border-[#606060] text-sm text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
              />
            </div>
            <div className="md:col-span-3">
              <label className="block text-[11px] uppercase tracking-wider text-[#7b7b7b] mb-1.5">
                Branch (Optional)
              </label>
              <input
                type="text"
                value={githubBranch}
                onChange={(e) => setGithubBranch(e.target.value)}
                placeholder="default (main)"
                className="w-full px-4 py-3 rounded-[14px] bg-[#191919] border border-[#606060] text-sm text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <span className="text-xs text-[#7b7b7b]">
              Supports <code className="text-[#b4b4b4]">https://github.com/owner/repo</code>,{" "}
              <code className="text-[#b4b4b4]">/tree/branch</code> links, and <code className="text-[#b4b4b4]">owner/repo</code>.
            </span>
            <button
              type="submit"
              disabled={cloning || !githubUrl.trim()}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#eeeeee] hover:bg-[#ffffff] text-[#050505] text-sm font-medium transition-colors disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              {cloning ? "Cloning & Starting..." : autoDeploy ? "Clone & Run Now" : "Clone Repository"}
            </button>
          </div>
        </form>
      ) : (
        <motion.div
          whileHover={{ scale: 1.003 }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            if (e.dataTransfer.files.length) startUpload(e.dataTransfer.files);
          }}
          className={`rounded-[24px] border border-dashed p-10 text-center transition ${
            dragging ? "border-[#eeeeee] bg-[#303030]" : "border-[#b4b4b4]/60 bg-[#000000]/50"
          }`}
        >
          <UploadCloud className="w-10 h-10 mx-auto text-[#eeeeee] mb-3" />
          <p className="text-base font-semibold text-[#eeeeee]">
            Drag &amp; drop ZIP, TAR.GZ, single files, or complete folders
          </p>
          <p className="text-xs text-[#7b7b7b] mt-1">
            Supports Python, Node.js, Next.js, React, Vite, Express, Flask, FastAPI, Django, PHP, Go, Ruby, Java &amp; Static HTML
          </p>
          <div className="flex justify-center gap-3 mt-5">
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="px-4 py-2 rounded-full bg-[#eeeeee] hover:bg-[#ffffff] text-sm font-medium text-[#050505]"
            >
              Browse Files / Archive
            </button>
            <button
              type="button"
              onClick={() => folderRef.current?.click()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-[#303030] hover:bg-[#3f3f3f] border border-[#b4b4b4]/40 text-sm text-[#eeeeee]"
            >
              <FolderUp className="w-4 h-4" /> Upload Folder
            </button>
          </div>
          <input ref={fileRef} type="file" multiple className="hidden" onChange={(e) => e.target.files && startUpload(e.target.files)} />
          <input
            ref={folderRef}
            type="file"
            multiple
            webkitdirectory=""
            className="hidden"
            onChange={(e) => e.target.files && startUpload(e.target.files)}
          />
        </motion.div>
      )}

      {(uploading || cloning || status || error) && (
        <div className="p-4 rounded-[16px] bg-[#000000] border border-[#606060] space-y-2">
          <div className="flex justify-between text-xs text-[#eeeeee]">
            <span className={error ? "text-rose-400" : "text-[#eeeeee]"}>{error ? `Error: ${error}` : status}</span>
            <span className="text-[#b4b4b4]">{speed}</span>
          </div>
          <div className="h-2 rounded-full bg-[#303030] overflow-hidden">
            <div className="h-full bg-[#eeeeee] transition-all" style={{ width: `${progress}%` }} />
          </div>
          <div className="flex gap-2 pt-1">
            {uploading && (
              <button
                onClick={() => xhrRef.current?.abort()}
                className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-[#303030] text-[#eeeeee] text-xs"
              >
                <XCircle className="w-3.5 h-3.5" /> Cancel
              </button>
            )}
            {!uploading && !cloning && sourceTab === "files" && lastFilesRef.current && (
              <button
                onClick={() => lastFilesRef.current && startUpload(lastFilesRef.current)}
                className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-[#eeeeee] text-[#050505] text-xs font-medium"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Retry
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
