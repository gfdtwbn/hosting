"use client";

import React, { useEffect, useState } from "react";
import { Eye, EyeOff, KeyRound, RefreshCw, Trash2, UserPlus } from "lucide-react";
import AppShell, { StatusBadge } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import type { Project } from "@/lib/types";

interface AdminOverview {
  stats: {
    total_users: number;
    total_projects: number;
    running_containers: number;
    stopped_containers: number;
    deployment_failures: number;
  };
  server_health: { load_1m: number; cpu_count: number; disk_free_gb: number };
}

interface AdminUser {
  id: string;
  email: string;
  username: string;
  role: "user" | "admin";
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export default function AdminPage() {
  const [ov, setOv] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loadError, setLoadError] = useState("");

  // Create new user ID & password form state
  const [newUsername, setNewUsername] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState<"user" | "admin">("user");
  const [showPassword, setShowPassword] = useState(false);
  const [creating, setCreating] = useState(false);
  const [formMsg, setFormMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Inline password reset state
  const [resetUid, setResetUid] = useState<string | null>(null);
  const [resetPasswordVal, setResetPasswordVal] = useState("");

  const load = async () => {
    try {
      const [o, u, p] = await Promise.all([
        apiFetch<AdminOverview>("/api/admin/overview"),
        apiFetch<{ users: AdminUser[] }>("/api/admin/users"),
        apiFetch<{ projects: Project[] }>("/api/admin/projects"),
      ]);
      setOv(o);
      setUsers(u.users);
      setProjects(p.projects);
      setLoadError("");
    } catch (err: unknown) {
      setLoadError((err as Error).message || "Admin access required");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const triggerRecovery = async () => {
    await apiFetch("/api/admin/recovery/trigger", { method: "POST", json: {} });
    await load();
  };

  const generatePassword = () => {
    const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789@#$";
    let out = "";
    for (let i = 0; i < 12; i++) {
      out += chars[Math.floor(Math.random() * chars.length)];
    }
    setNewPassword(out);
    setShowPassword(true);
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormMsg(null);
    setCreating(true);
    try {
      const res = await apiFetch<{ user: AdminUser }>("/api/admin/users", {
        method: "POST",
        json: {
          username: newUsername.trim(),
          email: newEmail.trim(),
          password: newPassword,
          role: newRole,
        },
      });
      setFormMsg({
        type: "ok",
        text: `Account created! User ID "${res.user.username}" (${res.user.email}) can now log in at /login.`,
      });
      setNewUsername("");
      setNewEmail("");
      setNewPassword("");
      setNewRole("user");
      await load();
    } catch (err: unknown) {
      setFormMsg({ type: "err", text: (err as Error).message });
    } finally {
      setCreating(false);
    }
  };

  const updateUser = async (uid: string, patch: { role?: string; is_active?: boolean; password?: string }) => {
    setFormMsg(null);
    try {
      await apiFetch(`/api/admin/users/${uid}`, { method: "PATCH", json: patch });
      if (patch.password) {
        setFormMsg({ type: "ok", text: "Password updated successfully." });
        setResetUid(null);
        setResetPasswordVal("");
      }
      await load();
    } catch (err: unknown) {
      setFormMsg({ type: "err", text: (err as Error).message });
    }
  };

  const deleteUser = async (u: AdminUser) => {
    if (!confirm(`Delete account "${u.username}" (${u.email})?`)) return;
    setFormMsg(null);
    try {
      await apiFetch(`/api/admin/users/${u.id}`, { method: "DELETE" });
      setFormMsg({ type: "ok", text: `Deleted account "${u.username}".` });
      await load();
    } catch (err: unknown) {
      setFormMsg({ type: "err", text: (err as Error).message });
    }
  };

  return (
    <AppShell title="Admin Panel">
      {!ov ? (
        <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-6 text-sm text-[#b4b4b4]">
          {loadError || "Loading Admin Panel..."}
        </div>
      ) : (
        <div className="space-y-6">
          {/* Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-4">
              <div className="text-xs text-[#7b7b7b]">Users</div>
              <div className="text-2xl font-bold text-[#eeeeee] mt-1">{ov.stats.total_users}</div>
            </div>
            <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-4">
              <div className="text-xs text-[#7b7b7b]">Projects</div>
              <div className="text-2xl font-bold text-[#eeeeee] mt-1">{ov.stats.total_projects}</div>
            </div>
            <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-4">
              <div className="text-xs text-[#7b7b7b]">Running</div>
              <div className="text-2xl font-bold text-[#4ade80] mt-1">{ov.stats.running_containers}</div>
            </div>
            <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-4">
              <div className="text-xs text-[#7b7b7b]">Failures</div>
              <div className="text-2xl font-bold text-[#eeeeee] mt-1">{ov.stats.deployment_failures}</div>
            </div>
            <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-4">
              <div className="text-xs text-[#7b7b7b]">Load / Disk Free</div>
              <div className="text-2xl font-bold text-[#eeeeee] mt-1">
                {ov.server_health.load_1m} / {ov.server_health.disk_free_gb}G
              </div>
            </div>
          </div>

          <div className="flex justify-end">
            <button
              onClick={triggerRecovery}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] text-xs font-medium transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Run Global Recovery Scan
            </button>
          </div>

          {/* Create User ID & Password */}
          <div className="rounded-[24px] border border-[#b4b4b4]/75 bg-[#191919] p-6 space-y-4">
            <div className="flex items-center justify-between gap-4">
              <div>
                <h2 className="text-[18px] font-semibold text-[#eeeeee] flex items-center gap-2">
                  <UserPlus className="w-4 h-4 text-[#b4b4b4]" />
                  Create New Login ID &amp; Password
                </h2>
                <p className="text-[13px] text-[#7b7b7b] mt-0.5">
                  Issue credentials here so team members or users can sign in on the login page.
                </p>
              </div>
            </div>

            {formMsg && (
              <div
                className={`p-3 rounded-[10px] border text-[13px] ${
                  formMsg.type === "ok"
                    ? "bg-[#303030] border-[#4ade80]/60 text-[#eeeeee]"
                    : "bg-[#303030] border-[#b4b4b4] text-[#eeeeee]"
                }`}
              >
                {formMsg.text}
              </div>
            )}

            <form onSubmit={handleCreateUser} className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
              <div className="md:col-span-3">
                <label className="block text-[12px] text-[#b4b4b4] mb-1.5">User ID (Username)</label>
                <input
                  type="text"
                  required
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                  placeholder="e.g. rohan"
                  className="w-full px-3.5 py-2.5 rounded-[12px] bg-[#303030] border border-[#606060] text-[13px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
                />
              </div>

              <div className="md:col-span-3">
                <label className="block text-[12px] text-[#b4b4b4] mb-1.5">Email (Optional)</label>
                <input
                  type="email"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  placeholder="auto: id@autohost.local"
                  className="w-full px-3.5 py-2.5 rounded-[12px] bg-[#303030] border border-[#606060] text-[13px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
                />
              </div>

              <div className="md:col-span-3">
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-[12px] text-[#b4b4b4]">Password</label>
                  <button
                    type="button"
                    onClick={generatePassword}
                    className="text-[11px] text-[#eeeeee] hover:underline"
                  >
                    Generate
                  </button>
                </div>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    minLength={4}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Min 4 chars"
                    className="w-full pl-3.5 pr-9 py-2.5 rounded-[12px] bg-[#303030] border border-[#606060] text-[13px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none focus:border-[#eeeeee]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label="Toggle password visibility"
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#b4b4b4] hover:text-[#eeeeee]"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div className="md:col-span-1">
                <label className="block text-[12px] text-[#b4b4b4] mb-1.5">Role</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value as "user" | "admin")}
                  className="w-full px-2.5 py-2.5 rounded-[12px] bg-[#303030] border border-[#606060] text-[13px] text-[#eeeeee] focus:outline-none focus:border-[#eeeeee]"
                >
                  <option value="user">User</option>
                  <option value="admin">Admin</option>
                </select>
              </div>

              <div className="md:col-span-2">
                <button
                  type="submit"
                  disabled={creating}
                  className="w-full py-2.5 px-4 rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] text-[13px] font-medium transition-colors disabled:opacity-60"
                >
                  {creating ? "Creating..." : "Create ID"}
                </button>
              </div>
            </form>
          </div>

          {/* Users Table */}
          <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-6 overflow-x-auto">
            <h3 className="text-[16px] font-semibold text-[#eeeeee] mb-4">Issued Accounts ({users.length})</h3>
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs text-[#7b7b7b] border-b border-[#303030]">
                  <th className="py-2.5 pr-4">User ID</th>
                  <th className="py-2.5 pr-4">Email</th>
                  <th className="py-2.5 pr-4">Role</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-[#303030]/60">
                    <td className="py-3 pr-4 font-medium text-[#eeeeee]">{u.username}</td>
                    <td className="py-3 pr-4 text-[#b4b4b4]">{u.email}</td>
                    <td className="py-3 pr-4">
                      <select
                        value={u.role}
                        onChange={(e) => updateUser(u.id, { role: e.target.value })}
                        className="px-2.5 py-1 rounded-[10px] bg-[#303030] border border-[#606060] text-xs text-[#eeeeee]"
                      >
                        <option value="user">user</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td className="py-3 pr-4">
                      <button
                        type="button"
                        onClick={() => updateUser(u.id, { is_active: !u.is_active })}
                        className={`px-2.5 py-1 rounded-full text-[11px] font-medium border ${
                          u.is_active
                            ? "bg-[#eeeeee] text-[#050505] border-[#eeeeee]"
                            : "bg-[#303030] text-[#7b7b7b] border-[#606060]"
                        }`}
                      >
                        {u.is_active ? "Active" : "Disabled"}
                      </button>
                    </td>
                    <td className="py-3 text-right">
                      {resetUid === u.id ? (
                        <div className="inline-flex items-center gap-2">
                          <input
                            type="text"
                            value={resetPasswordVal}
                            onChange={(e) => setResetPasswordVal(e.target.value)}
                            placeholder="New password"
                            className="px-2.5 py-1 rounded-[10px] bg-[#303030] border border-[#b4b4b4] text-xs text-[#eeeeee] w-32 focus:outline-none"
                          />
                          <button
                            type="button"
                            onClick={() => updateUser(u.id, { password: resetPasswordVal })}
                            className="px-2.5 py-1 rounded-[10px] bg-[#eeeeee] text-[#050505] text-xs font-medium"
                          >
                            Save
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setResetUid(null);
                              setResetPasswordVal("");
                            }}
                            className="px-2 py-1 text-xs text-[#b4b4b4] hover:text-[#eeeeee]"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => {
                              setResetUid(u.id);
                              setResetPasswordVal("");
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[10px] bg-[#303030] border border-[#606060] hover:border-[#b4b4b4] text-xs text-[#eeeeee]"
                          >
                            <KeyRound className="w-3 h-3" />
                            Reset Pass
                          </button>
                          <button
                            type="button"
                            onClick={() => deleteUser(u)}
                            aria-label={`Delete ${u.username}`}
                            className="p-1.5 rounded-[10px] bg-[#303030] border border-[#606060] hover:border-[#eeeeee] text-[#b4b4b4] hover:text-[#eeeeee]"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* All Platform Projects */}
          <div className="rounded-[24px] border border-[#303030] bg-[#191919] p-6 overflow-x-auto">
            <h3 className="text-[16px] font-semibold text-[#eeeeee] mb-4">All Platform Projects</h3>
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs text-[#7b7b7b] border-b border-[#303030]">
                  <th className="py-2 pr-4">Name</th>
                  <th className="py-2 pr-4">Owner</th>
                  <th className="py-2 pr-4">Runtime</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {projects.map((p) => (
                  <tr key={p.id} className="border-b border-[#303030]/60">
                    <td className="py-2.5 pr-4 text-[#eeeeee]">{p.name}</td>
                    <td className="py-2.5 pr-4 text-[#b4b4b4]">{p.owner_email}</td>
                    <td className="py-2.5 pr-4 text-[#b4b4b4]">{p.runtime}</td>
                    <td className="py-2.5">
                      <StatusBadge status={p.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </AppShell>
  );
}
