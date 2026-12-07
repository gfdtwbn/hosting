"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock } from "lucide-react";
import { apiFetch, setToken } from "@/lib/api";
import { BrandLogo } from "@/components/landing/BrandLogo";

export default function LoginPage() {
  const router = useRouter();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{ token: string }>("/api/auth/login", {
        method: "POST",
        json: { email: identifier, password },
      });
      setToken(res.token);
      router.push("/dashboard");
    } catch (err: unknown) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#000000] grid place-items-center p-6">
      <div className="w-full max-w-md rounded-[24px] border border-[#b4b4b4] bg-[#191919] p-7 space-y-6 shadow-[0_24px_70px_rgba(0,0,0,0.85)]">
        <div className="flex items-center justify-between">
          <Link href="/">
            <BrandLogo />
          </Link>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#303030] border border-[#606060] px-2.5 py-1 text-[11px] text-[#eeeeee]">
            <Lock className="w-3 h-3 text-[#b4b4b4]" />
            Admin Only
          </span>
        </div>

        <div className="space-y-1 text-left">
          <h1 className="font-editorial text-[28px] text-[#eeeeee] leading-[1.15]">Sign in to AutoHost</h1>
          <p className="text-[13px] text-[#7b7b7b]">
            Public sign-up is disabled. Sign in with your admin account or credentials created in the Admin Panel.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-[10px] bg-[#303030] border border-[#b4b4b4] text-[13px] text-[#eeeeee]">
            {error}
          </div>
        )}

        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="block text-[12px] text-[#b4b4b4] mb-1.5">User ID or Email</label>
            <input
              type="text"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              required
              autoComplete="username"
              placeholder="sahil or sahil@autohost.local"
              className="w-full px-4 py-3 rounded-[24px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
            />
          </div>
          <div>
            <label className="block text-[12px] text-[#b4b4b4] mb-1.5">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="current-password"
              placeholder="••••••••"
              className="w-full px-4 py-3 rounded-[24px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] text-[14px] font-medium transition-colors disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
