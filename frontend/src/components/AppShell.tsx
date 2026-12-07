"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Activity,
  BarChart3,
  BookOpen,
  FolderGit2,
  Globe,
  LayoutDashboard,
  LogOut,
  Moon,
  Play,
  RotateCw,
  ScrollText,
  Settings,
  ShieldAlert,
  Square,
  Sun,
  UploadCloud,
} from "lucide-react";
import { BrandLogo } from "@/components/landing/BrandLogo";
import { apiFetch, getToken, setToken } from "@/lib/api";
import type { User } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/projects", label: "My Projects", icon: FolderGit2 },
  { href: "/hosting", label: "Website Hosting", icon: Globe },
  { href: "/upload", label: "Upload Project", icon: UploadCloud },
  { href: "/deployments", label: "Deployments", icon: Activity },
  { href: "/logs", label: "Logs", icon: ScrollText },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/docs", label: "Documentation", icon: BookOpen },
];

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    running: "bg-[#eeeeee] text-[#050505] border-[#eeeeee] font-semibold",
    stopped: "bg-[#191919] text-[#7b7b7b] border-[#606060]",
    ready: "bg-[#303030] text-[#eeeeee] border-[#b4b4b4]",
    failed: "bg-[#191919] text-[#eeeeee] border-[#b4b4b4] font-semibold",
    crashed: "bg-[#191919] text-[#eeeeee] border-[#b4b4b4] font-semibold",
    installing: "bg-[#303030] text-[#bfbfbf] border-[#b4b4b4]",
    building: "bg-[#303030] text-[#bfbfbf] border-[#b4b4b4]",
    recovering: "bg-[#303030] text-[#bfbfbf] border-[#b4b4b4]",
  };
  const cls = styles[status] || "bg-[#191919] text-[#b4b4b4] border-[#606060]";
  const animated = ["running", "installing", "building", "recovering", "scanning"].includes(status);
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-[10px] text-[11px] border ${cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full bg-current ${animated ? "animate-pulse" : ""}`} />
      {status}
    </span>
  );
}

export default function AppShell({
  children,
  title = "AutoHost",
}: {
  children: React.ReactNode;
  title?: string;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [light, setLight] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    const tok = getToken();
    if (!tok) {
      router.push("/login");
      return;
    }
    apiFetch<{ user: User }>("/api/auth/me")
      .then((res) => setUser(res.user))
      .catch(() => {
        setToken("");
        router.push("/login");
      });
  }, [router]);

  const toggleTheme = () => {
    const next = !light;
    setLight(next);
    document.documentElement.classList.toggle("light", next);
  };

  const runBulk = async (action: "start-all" | "restart-all" | "stop-all") => {
    setToast(`Running ${action}...`);
    try {
      await apiFetch(`/api/recovery/${action}`, { method: "POST", json: {} });
      setToast(`${action} completed`);
      window.location.reload();
    } catch (e: unknown) {
      setToast((e as Error).message);
    }
  };

  const handleLogout = async () => {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {}
    setToken("");
    router.push("/login");
  };

  return (
    <div className="flex min-h-screen bg-[#000000] text-[#eeeeee]">
      <aside className="w-64 shrink-0 border-r border-[#303030] bg-[#191919] p-4 flex flex-col">
        <div className="pb-4 mb-4 border-b border-[#303030]">
          <Link href="/">
            <BrandLogo />
          </Link>
          <div className="text-[11px] text-[#7b7b7b] mt-1.5">Upload. Detect. Install. Run.</div>
        </div>

        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-[10px] text-[14px] font-medium transition-colors ${
                  active
                    ? "bg-[#303030] text-[#eeeeee] border border-[#b4b4b4]"
                    : "text-[#b4b4b4] hover:text-[#eeeeee] hover:bg-[#303030]/60"
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
          {user?.role === "admin" && (
            <Link
              href="/admin"
              className={`flex items-center gap-2.5 px-3 py-2 rounded-[10px] text-[14px] font-medium transition-colors ${
                pathname === "/admin"
                  ? "bg-[#303030] text-[#eeeeee] border border-[#b4b4b4]"
                  : "text-[#b4b4b4] hover:text-[#eeeeee] hover:bg-[#303030]/60"
              }`}
            >
              <ShieldAlert className="w-4 h-4 text-[#eeeeee]" />
              Admin Panel
            </Link>
          )}
        </nav>

        <div className="pt-4 border-t border-[#303030] space-y-2">
          {user && (
            <div className="text-xs text-[#7b7b7b] px-1">
              <div className="font-medium text-[#eeeeee]">{user.username}</div>
              <div className="truncate">{user.email}</div>
            </div>
          )}
          <div className="flex gap-2">
            <button
              onClick={toggleTheme}
              className="flex-1 flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-[10px] border border-[#b4b4b4] text-xs text-[#eeeeee] hover:bg-[#303030]"
            >
              {light ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
              Theme
            </button>
            <button
              onClick={handleLogout}
              className="flex-1 flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-[10px] border border-[#b4b4b4] text-[#eeeeee] text-xs hover:bg-[#303030]"
            >
              <LogOut className="w-3.5 h-3.5" />
              Logout
            </button>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-[#303030] bg-[#000000]/90 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-20">
          <h1 className="font-semibold text-[16px] text-[#eeeeee]">{title}</h1>
          <div className="flex items-center gap-2">
            <button
              onClick={() => runBulk("start-all")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-[#191919] border border-[#b4b4b4] text-[#eeeeee] text-xs hover:bg-[#303030]"
            >
              <Play className="w-3.5 h-3.5" /> Start All
            </button>
            <button
              onClick={() => runBulk("restart-all")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-[#191919] border border-[#b4b4b4] text-[#eeeeee] text-xs hover:bg-[#303030]"
            >
              <RotateCw className="w-3.5 h-3.5" /> Restart All
            </button>
            <button
              onClick={() => runBulk("stop-all")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-[#191919] border border-[#b4b4b4] text-[#eeeeee] text-xs hover:bg-[#303030]"
            >
              <Square className="w-3.5 h-3.5" /> Stop All
            </button>
            <Link
              href="/upload"
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] text-xs font-medium"
            >
              <UploadCloud className="w-3.5 h-3.5" /> Upload Project
            </Link>
          </div>
        </header>

        <motion.main
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="p-6 max-w-[1280px] w-full mx-auto"
        >
          {children}
        </motion.main>
      </div>

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-[24px] bg-[#191919] border border-[#b4b4b4] text-sm text-[#eeeeee]">
          {toast}
        </div>
      )}
    </div>
  );
}
