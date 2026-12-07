"use client";

import React from "react";
import { motion } from "framer-motion";
import { Cpu, Gauge, RefreshCw, Shield } from "lucide-react";

const PILLARS = [
  {
    title: "Fast deployments",
    desc: "Cached dependency layers and parallel container builds get updates live quickly.",
    icon: Gauge,
  },
  {
    title: "Reliable infrastructure",
    desc: "Health-checked rollouts and automatic process recovery protect active workloads.",
    icon: Shield,
  },
  {
    title: "Automated workflows",
    desc: "Framework detection, port allocation, and SSL routing happen without manual scripts.",
    icon: RefreshCw,
  },
  {
    title: "Flexible scaling",
    desc: "Adapt CPU, memory, and horizontal worker capacity smoothly as demand shifts.",
    icon: Cpu,
  },
];

export default function PerformanceSection() {
  return (
    <section id="performance" className="bg-white text-slate-900 py-24 border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
        <div className="lg:col-span-6 space-y-6">
          <p className="text-xs font-mono uppercase tracking-[0.2em] text-indigo-600">Architecture</p>
          <h2 className="text-3xl sm:text-4xl font-semibold tracking-tight text-slate-900">
            Built for performance. Designed for simplicity.
          </h2>
          <p className="text-slate-600 leading-relaxed">
            Skip brittle YAML pipelines and manual server patching. Every service runs inside isolated resource-bounded
            environments with deterministic routing.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            {PILLARS.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.title} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                  <Icon className="w-5 h-5 text-indigo-600 mb-2.5" />
                  <h3 className="text-sm font-semibold text-slate-900 mb-1">{item.title}</h3>
                  <p className="text-xs text-slate-600 leading-relaxed">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Animated SVG Performance Visual */}
        <div className="lg:col-span-6">
          <div className="rounded-2xl border border-slate-200 bg-[#0b101b] text-white p-6 shadow-xl">
            <div className="flex items-center justify-between mb-6">
              <div>
                <div className="text-xs font-mono text-cyan-400">ILLUSTRATIVE LATENCY PROFILE</div>
                <div className="text-lg font-semibold mt-0.5">Build &amp; Edge Response Pipeline</div>
              </div>
              <span className="text-xs font-mono text-slate-400 border border-white/10 px-2.5 py-1 rounded-full">
                Sample Chart
              </span>
            </div>

            <div className="space-y-5">
              {[
                { label: "Cold Container Boot", width: "72%", note: "Fast runtime init" },
                { label: "Cached Incremental Build", width: "86%", note: "Layer cache reuse" },
                { label: "Reverse Proxy Routing", width: "94%", note: "Direct port handoff" },
              ].map((row, idx) => (
                <div key={row.label} className="space-y-1.5">
                  <div className="flex justify-between text-xs font-mono">
                    <span className="text-slate-200">{row.label}</span>
                    <span className="text-cyan-300">{row.note}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-800 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      whileInView={{ width: row.width }}
                      viewport={{ once: true }}
                      transition={{ duration: 0.75, delay: idx * 0.12 }}
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-emerald-400"
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-6 pt-5 border-t border-white/10">
              <svg viewBox="0 0 400 90" className="w-full h-20" aria-hidden="true">
                <defs>
                  <linearGradient id="perfLine" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#6366F1" />
                    <stop offset="50%" stopColor="#22D3EE" />
                    <stop offset="100%" stopColor="#34D399" />
                  </linearGradient>
                </defs>
                <motion.path
                  d="M0 72 Q 55 68, 95 52 T 190 38 T 290 26 T 400 14"
                  fill="none"
                  stroke="url(#perfLine)"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeDasharray="500"
                  initial={{ opacity: 0.25, strokeDashoffset: 500 }}
                  whileInView={{ opacity: 1, strokeDashoffset: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 1.2, ease: "easeOut" }}
                />
              </svg>
              <div className="flex justify-between text-[11px] font-mono text-slate-400">
                <span>Commit</span>
                <span>Build Cache</span>
                <span>Health Probe</span>
                <span>Production Edge</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
