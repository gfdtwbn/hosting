"use client";

import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

const WORKLOADS = [
  {
    name: "Web Apps",
    caption: "Deploy Next.js, React, Vite, FastAPI, Flask, and Django projects with automatic port allocation and live previews.",
    nodes: [
      { id: "n1", label: "Upload Archive", img: "/gallery/hero-1.jpg" },
      { id: "n2", label: "Deep Scan", img: "/gallery/hero-2.jpg" },
      { id: "n3", label: "Build & Isolate", img: "/gallery/hero-3.jpg" },
      { id: "n4", label: "Reverse Proxy", img: "/gallery/hero-4.jpg" },
    ],
  },
  {
    name: "Static Sites",
    caption: "Upload a website ZIP, check domain uniqueness in real time, and publish instantly to your custom subdomain.",
    nodes: [
      { id: "n1", label: "Website ZIP", img: "/gallery/hero-3.jpg" },
      { id: "n2", label: "Domain Check", img: "/gallery/hero-5.jpg" },
      { id: "n3", label: "Edge Serve", img: "/gallery/hero-1.jpg" },
      { id: "n4", label: "Live /site/url", img: "/gallery/hero-3.jpg" },
    ],
  },
  {
    name: "Bots & APIs",
    caption: "Run 24/7 Python Telegram bots, workers, and REST APIs with automatic import detection and crash backoff recovery.",
    nodes: [
      { id: "n1", label: "Single .py File", img: "/gallery/hero-2.jpg" },
      { id: "n2", label: "AST Pip Install", img: "/gallery/hero-4.jpg" },
      { id: "n3", label: "Encrypted Env", img: "/gallery/hero-5.jpg" },
      { id: "n4", label: "24/7 Watchdog", img: "/gallery/hero-2.jpg" },
    ],
  },
];

export default function HowItWorks() {
  const [selected, setSelected] = useState(0);
  const current = WORKLOADS[selected];

  return (
    <section id="disciplines" className="bg-[#000000] py-20 lg:py-28">
      <div id="scale-workflow" className="max-w-[1280px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
        {/* Left: Text-Left Large Display Headers */}
        <motion.div
          initial={{ opacity: 0, x: -18 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="lg:col-span-6 space-y-10 text-left"
        >
          {WORKLOADS.map((item, idx) => {
            const active = selected === idx;
            return (
              <button
                key={item.name}
                type="button"
                onClick={() => setSelected(idx)}
                className="relative block w-full text-left group focus:outline-none pl-0 transition-all"
              >
                <div className="flex items-center gap-4">
                  {active && (
                    <motion.span
                      layoutId="workloadActiveBar"
                      transition={{ type: "spring", stiffness: 320, damping: 28 }}
                      className="hidden sm:block w-1.5 h-12 rounded-full bg-[#eeeeee] shrink-0"
                    />
                  )}
                  <div
                    className={`text-[48px] sm:text-[60px] xl:text-[78px] leading-none tracking-[-0.03em] font-normal transition-all duration-300 ${
                      active
                        ? "text-[#eeeeee] translate-x-0"
                        : "text-[#606060] group-hover:text-[#b4b4b4] group-hover:translate-x-1"
                    }`}
                  >
                    {item.name}
                  </div>
                </div>
                <AnimatePresence initial={false}>
                  {active && (
                    <motion.p
                      initial={{ opacity: 0, height: 0, y: -4 }}
                      animate={{ opacity: 1, height: "auto", y: 0 }}
                      exit={{ opacity: 0, height: 0, y: -4 }}
                      transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
                      className="mt-4 text-[16px] leading-[1.4] tracking-[-0.01em] text-[#b4b4b4] max-w-md overflow-hidden"
                    >
                      {item.caption}
                    </motion.p>
                  )}
                </AnimatePresence>
              </button>
            );
          })}
        </motion.div>

        {/* Right: Animated Workflow Diagram Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="lg:col-span-6"
        >
          <div className="relative bg-[#191919] border border-[#b4b4b4]/85 rounded-[24px] p-6 shadow-[0_24px_70px_rgba(0,0,0,0.85)] overflow-hidden">
            <div className="flex items-center justify-between mb-6">
              <AnimatePresence mode="wait">
                <motion.span
                  key={current.name}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.22 }}
                  className="text-[20px] font-semibold tracking-[-0.017em] text-[#eeeeee]"
                >
                  {current.name} Pipeline
                </motion.span>
              </AnimatePresence>
              <span className="inline-flex items-center gap-1.5 bg-[#303030] border border-[#606060]/50 rounded-[10px] px-2.5 py-1 text-[11px] font-medium text-[#eeeeee]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#4ade80] animate-pulse" aria-hidden="true" />
                4 automated stages
              </span>
            </div>

            <div className="relative">
              {/* Animated Connector Lines + Flowing Pulse */}
              <svg
                viewBox="0 0 480 280"
                className="hidden sm:block absolute inset-0 w-full h-full pointer-events-none"
                fill="none"
                aria-hidden="true"
              >
                <path d="M 110 70 C 200 70, 240 70, 360 70" stroke="#606060" strokeWidth="1" />
                <path d="M 360 70 C 420 120, 60 150, 110 210" stroke="#606060" strokeWidth="1" />
                <path d="M 110 210 C 200 210, 240 210, 360 210" stroke="#606060" strokeWidth="1" />

                <path d="M 110 70 C 200 70, 240 70, 360 70" stroke="#eeeeee" strokeWidth="1.25" className="animate-flow-line" opacity="0.7" />
                <path d="M 360 70 C 420 120, 60 150, 110 210" stroke="#eeeeee" strokeWidth="1.25" className="animate-flow-line" opacity="0.7" />
                <path d="M 110 210 C 200 210, 240 210, 360 210" stroke="#eeeeee" strokeWidth="1.25" className="animate-flow-line" opacity="0.7" />
              </svg>

              <AnimatePresence mode="wait">
                <motion.div
                  key={current.name}
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.98 }}
                  transition={{ duration: 0.25 }}
                  className="relative z-10 grid grid-cols-1 sm:grid-cols-2 gap-6"
                >
                  {current.nodes.map((node, i) => (
                    <motion.div
                      key={`${current.name}-${node.id}`}
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.35, delay: i * 0.06, ease: [0.22, 1, 0.36, 1] }}
                      whileHover={{ y: -3 }}
                      className="group bg-[#303030]/90 backdrop-blur-sm border border-[#606060] hover:border-[#eeeeee]/70 rounded-[14px] p-3 flex flex-col gap-2.5 transition-colors duration-200"
                    >
                      <div className="aspect-[16/10] rounded-[10px] overflow-hidden bg-[#000000] relative">
                        <img
                          src={node.img}
                          alt={node.label}
                          className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                        />
                        <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/50 via-transparent to-transparent" />
                      </div>
                      <div className="flex items-center justify-between text-[11px] leading-[1.2] text-[#eeeeee]">
                        <span className="font-medium">{node.label}</span>
                        <span className="text-[#b4b4b4] font-mono">0{i + 1}</span>
                      </div>
                    </motion.div>
                  ))}
                </motion.div>
              </AnimatePresence>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
