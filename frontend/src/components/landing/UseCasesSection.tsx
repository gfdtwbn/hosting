"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowUpRight } from "lucide-react";

const USE_CASES = [
  {
    title: "Web Applications",
    desc: "Run Next.js, React, Django, and full-stack SSR apps with automatic builds and health checks.",
    href: "/upload",
    tag: "SSR & Full-Stack",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <rect x="2" y="4" width="60" height="32" rx="5" fill="#0f172a" stroke="#38bdf8" strokeWidth="1.5" />
        <line x1="2" y1="12" x2="62" y2="12" stroke="#334155" strokeWidth="1.2" />
        <rect x="8" y="17" width="22" height="12" rx="2" fill="#6366f1" fillOpacity="0.45" />
        <rect x="34" y="17" width="22" height="5" rx="1.5" fill="#22d3ee" fillOpacity="0.55" />
        <rect x="34" y="25" width="14" height="4" rx="1.5" fill="#475569" />
      </svg>
    ),
  },
  {
    title: "Backend APIs",
    desc: "Host FastAPI, Express, NestJS, Flask, and Go microservices with private networking.",
    href: "/upload",
    tag: "REST & GraphQL",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <rect x="4" y="8" width="18" height="24" rx="4" fill="#0f172a" stroke="#818cf8" strokeWidth="1.5" />
        <rect x="42" y="8" width="18" height="24" rx="4" fill="#0f172a" stroke="#34d399" strokeWidth="1.5" />
        <path d="M22 20H42" stroke="#22d3ee" strokeWidth="1.6" strokeDasharray="3 2" />
        <circle cx="32" cy="20" r="3" fill="#22d3ee" />
      </svg>
    ),
  },
  {
    title: "Static Websites",
    desc: "Upload HTML, CSS, JS, or Vite bundles and serve on custom domains with zero config.",
    href: "/hosting",
    tag: "Edge Static",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <circle cx="32" cy="20" r="14" fill="#0f172a" stroke="#22d3ee" strokeWidth="1.5" />
        <ellipse cx="32" cy="20" rx="6" ry="14" stroke="#38bdf8" strokeWidth="1.2" fill="none" />
        <line x1="18" y1="20" x2="46" y2="20" stroke="#38bdf8" strokeWidth="1.2" />
      </svg>
    ),
  },
  {
    title: "Databases",
    desc: "Persist structured state, encrypted environment variables, and application storage safely.",
    href: "/docs",
    tag: "Persistent Data",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <ellipse cx="32" cy="11" rx="18" ry="5" fill="#1e293b" stroke="#34d399" strokeWidth="1.5" />
        <path d="M14 11V29C14 31.8 22 34 32 34C42 34 50 31.8 50 29V11" stroke="#34d399" strokeWidth="1.5" fill="none" />
        <path d="M14 20C14 22.8 22 25 32 25C42 25 50 22.8 50 20" stroke="#34d399" strokeWidth="1.2" fill="none" />
      </svg>
    ),
  },
  {
    title: "AI Applications",
    desc: "Deploy inference APIs, bot workers, and streaming LLM backends with automatic recovery.",
    href: "/upload",
    tag: "Python & Agents",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <polygon points="32,4 50,14 50,26 32,36 14,26 14,14" fill="#0f172a" stroke="#a78bfa" strokeWidth="1.5" />
        <circle cx="32" cy="20" r="5" fill="#22d3ee" fillOpacity="0.8" />
      </svg>
    ),
  },
  {
    title: "Developer Tools",
    desc: "Host webhooks, cron workers, internal dashboards, and CLI-triggered staging previews.",
    href: "/docs",
    tag: "Workers & CLI",
    svg: (
      <svg viewBox="0 0 64 40" className="w-14 h-9" aria-hidden="true">
        <rect x="6" y="6" width="52" height="28" rx="4" fill="#0f172a" stroke="#fbbf24" strokeWidth="1.5" />
        <path d="M16 16L22 20L16 24" stroke="#fbbf24" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        <line x1="27" y1="24" x2="39" y2="24" stroke="#94a3b8" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    ),
  },
];

export default function UseCasesSection() {
  return (
    <section id="use-cases" className="bg-[#06080d] py-24 border-b border-white/[0.06]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl mb-14">
          <p className="text-xs font-mono uppercase tracking-[0.2em] text-cyan-400 mb-3">Workloads</p>
          <h2 className="text-3xl sm:text-4xl font-semibold tracking-tight text-white">
            One platform for every workload.
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {USE_CASES.map((uc, idx) => (
            <motion.div
              key={uc.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.4, delay: idx * 0.05 }}
              className="group rounded-xl border border-white/10 bg-[#0b101b] p-6 hover:border-cyan-400/40 transition-colors flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-5">
                  {uc.svg}
                  <span className="text-[11px] font-mono text-slate-400 px-2.5 py-0.5 rounded-full border border-white/10">
                    {uc.tag}
                  </span>
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">{uc.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed mb-5">{uc.desc}</p>
              </div>
              <Link
                href={uc.href}
                className="inline-flex items-center gap-1 text-xs font-semibold text-cyan-300 group-hover:text-cyan-200"
              >
                Learn More <ArrowUpRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
              </Link>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
