"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";

type ShowcaseTab = "preview" | "logs" | "recovery";

const LOG_LINES = [
  { tone: "text-[#7b7b7b]", dot: "bg-[#7b7b7b]", text: "[scanner] Deep recursive scan: Next.js 15 / Python 3 detected" },
  { tone: "text-[#b4b4b4]", dot: "bg-[#38bdf8]", text: "[installer] Creating isolated runtime & installing dependencies..." },
  { tone: "text-[#eeeeee]", dot: "bg-[#4ade80]", text: "[runtime] Starting service on allocated port · secret=[REDACTED]" },
  { tone: "text-[#b4b4b4]", dot: "bg-[#eeeeee]", text: "[proxy] Routed /site/sahil/ & custom subdomain Host header" },
];

export default function PlatformShowcase() {
  const [tab, setTab] = useState<ShowcaseTab>("preview");

  return (
    <section id="showcase" className="bg-[#000000] py-16 lg:py-24">
      <div className="max-w-[1280px] mx-auto px-6 space-y-10">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-end"
        >
          <div className="lg:col-span-7 text-left">
            <h2 className="font-editorial text-[42px] text-[#eeeeee] leading-[1.1] tracking-[-0.036em]">
              One control plane for <span className="font-editorial-italic">every</span> deploy
            </h2>
          </div>
          <div className="lg:col-span-5 text-left">
            <p className="text-[16px] leading-[1.4] tracking-[-0.01em] text-[#b4b4b4]">
              Inspect project files, stream live backend logs, manage encrypted env variables, and preview hosted
              websites without leaving the console.
            </p>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="bg-[#191919] border border-[#b4b4b4]/85 rounded-[24px] p-6 space-y-6 shadow-[0_24px_70px_rgba(0,0,0,0.85)]"
        >
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex flex-wrap gap-2">
              {[
                { id: "preview", label: "Hosted Websites" },
                { id: "logs", label: "Live Terminal & Logs" },
                { id: "recovery", label: "Recovery & MongoDB" },
              ].map((item) => {
                const active = tab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setTab(item.id as ShowcaseTab)}
                    className={`relative rounded-[10px] px-3.5 py-2 text-[14px] font-medium transition-colors border ${
                      active
                        ? "text-[#050505] border-[#eeeeee]"
                        : "bg-[#303030] text-[#eeeeee] border-[#606060] hover:border-[#b4b4b4]"
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="showcaseTabPill"
                        transition={{ type: "spring", stiffness: 380, damping: 32 }}
                        className="absolute inset-0 rounded-[9px] bg-[#eeeeee] z-0"
                      />
                    )}
                    <span className="relative z-10">{item.label}</span>
                  </button>
                );
              })}
            </div>
            <Link
              href="/dashboard"
              className="rounded-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] px-4 py-1.5 text-[12px] font-medium transition-all hover:scale-[1.03] active:scale-[0.98]"
            >
              Open Live Console
            </Link>
          </div>

          <AnimatePresence mode="wait">
            {tab === "preview" && (
              <motion.div
                key="preview"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25 }}
                className="grid grid-cols-1 md:grid-cols-12 gap-2"
              >
                <div className="group relative md:col-span-5 aspect-[4/5] rounded-[22px] overflow-hidden border border-[#303030] hover:border-[#eeeeee]/50 transition-colors bg-[#000000]">
                  <img
                    src="/gallery/hero-1.jpg"
                    alt="Hosted web application showcase"
                    className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                  />
                  <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/80 via-transparent to-transparent" />
                  <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between">
                    <span className="rounded-full bg-[#000000]/70 backdrop-blur-md border border-[#eeeeee]/20 px-3 py-1 text-[11px] font-medium text-[#eeeeee]">
                      Full-Stack Runtimes
                    </span>
                    <span className="text-[11px] text-[#b4b4b4] opacity-0 group-hover:opacity-100 transition-opacity">
                      Zero-config
                    </span>
                  </div>
                </div>

                <div className="md:col-span-7 grid grid-cols-2 gap-2">
                  <div className="group relative aspect-square rounded-[22px] overflow-hidden border border-[#303030] hover:border-[#eeeeee]/50 transition-colors bg-[#000000]">
                    <img
                      src="/gallery/hero-2.jpg"
                      alt="Hosted Next.js site"
                      className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                    />
                    <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/80 via-transparent to-transparent" />
                    <div className="absolute bottom-3.5 left-3.5 rounded-full bg-[#000000]/70 backdrop-blur-md border border-[#eeeeee]/20 px-3 py-1 text-[11px] font-medium text-[#eeeeee]">
                      Isolated Containers
                    </div>
                  </div>

                  <div className="group relative aspect-square rounded-[22px] overflow-hidden border border-[#303030] hover:border-[#eeeeee]/50 transition-colors bg-[#000000]">
                    <img
                      src="/gallery/hero-3.jpg"
                      alt="Hosted static archive"
                      className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                    />
                    <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/80 via-transparent to-transparent" />
                    <div className="absolute bottom-3.5 left-3.5 rounded-full bg-[#000000]/70 backdrop-blur-md border border-[#eeeeee]/20 px-3 py-1 text-[11px] font-medium text-[#eeeeee]">
                      Custom Subdomains
                    </div>
                  </div>

                  <div className="group relative col-span-2 aspect-[21/9] rounded-[22px] overflow-hidden border border-[#303030] hover:border-[#eeeeee]/50 transition-colors bg-[#000000]">
                    <img
                      src="/gallery/hero-5.jpg"
                      alt="Custom domain hosted preview"
                      className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                    />
                    <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/80 via-transparent to-transparent" />
                    <div className="absolute bottom-3.5 left-4 right-4 flex items-center justify-between">
                      <span className="rounded-full bg-[#000000]/70 backdrop-blur-md border border-[#eeeeee]/20 px-3 py-1 text-[11px] font-medium text-[#eeeeee]">
                        Persistent Edge Monolith &amp; Recovery
                      </span>
                      <span className="hidden sm:inline text-[11px] text-[#b4b4b4] opacity-0 group-hover:opacity-100 transition-opacity">
                        24/7 Uptime
                      </span>
                    </div>
                  </div>
                </div>
              </motion.div>
            )}

            {tab === "logs" && (
              <motion.div
                key="logs"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25 }}
                className="bg-[#000000] border border-[#606060] rounded-[24px] p-6 font-mono text-[13px] leading-6 text-left space-y-2"
              >
                {LOG_LINES.map((line, i) => (
                  <motion.div
                    key={line.text}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3, delay: i * 0.1 }}
                    className={`flex items-center gap-2.5 ${line.tone}`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${line.dot}`} aria-hidden="true" />
                    <span>{line.text}</span>
                  </motion.div>
                ))}
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.45 }}
                  className="pt-1 flex items-center gap-2 text-[#7b7b7b]"
                >
                  <span>$</span>
                  <span className="inline-block w-2 h-4 bg-[#eeeeee] animate-pulse" aria-hidden="true" />
                </motion.div>
              </motion.div>
            )}

            {tab === "recovery" && (
              <motion.div
                key="recovery"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25 }}
                className="grid grid-cols-1 md:grid-cols-3 gap-4 text-left"
              >
                {[
                  {
                    title: "Restart Policies",
                    desc: "Per-project policies: unless-stopped, always, on-failure, or never — manually stopped apps always stay stopped.",
                  },
                  {
                    title: "Same-DB Re-Upload",
                    desc: "Delete a source file or project and re-upload with the same name while preserving runtime DB files & encrypted env vars.",
                  },
                  {
                    title: "MongoDB Atlas Sync",
                    desc: "Projects, file blobs, logs, deployments, and preserved DB snapshots persist seamlessly inside the hosting database.",
                  },
                ].map((box, i) => (
                  <motion.div
                    key={box.title}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: i * 0.08 }}
                    whileHover={{ y: -3 }}
                    className="bg-[#303030] border border-[#606060] hover:border-[#eeeeee]/60 rounded-[24px] p-5 space-y-2 transition-colors"
                  >
                    <div className="text-[18px] font-semibold text-[#eeeeee]">{box.title}</div>
                    <p className="text-[14px] leading-[1.37] text-[#b4b4b4]">{box.desc}</p>
                  </motion.div>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </section>
  );
}
