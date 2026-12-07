"use client";

import React from "react";
import { motion } from "framer-motion";

const SAMPLE_TESTIMONIALS = [
  {
    name: "Elena Vance",
    role: "VP of Engineering",
    company: "Northstar Labs (Sample)",
    initials: "EV",
    quote:
      "Moving our Python APIs and Next.js frontend onto a unified control plane cut deployment friction for every engineer on our team.",
  },
  {
    name: "Marcus Chen",
    role: "Principal Systems Architect",
    company: "HelixDB Systems (Sample)",
    initials: "MC",
    quote:
      "Having automatic runtime detection, isolated builds, and live terminal logs in one interface makes shipping daily releases effortless.",
  },
  {
    name: "Priya Nair",
    role: "Head of Platform",
    company: "Quarry AI (Sample)",
    initials: "PN",
    quote:
      "Zero-config custom domains and predictable container isolation let us focus on product velocity instead of babysitting servers.",
  },
];

export default function TestimonialsSection() {
  return (
    <section className="bg-[#080c15] py-24 border-b border-white/[0.06]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-12">
          <div>
            <p className="text-xs font-mono uppercase tracking-[0.2em] text-cyan-400 mb-3">Developer Stories</p>
            <h2 className="text-3xl sm:text-4xl font-semibold tracking-tight text-white">
              Designed for modern engineering teams.
            </h2>
          </div>
          <span className="text-xs font-mono text-slate-400 px-3 py-1 rounded-full border border-white/10 bg-white/[0.03]">
            Sample Testimonials (Illustrative Placeholder Content)
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {SAMPLE_TESTIMONIALS.map((t, idx) => (
            <motion.blockquote
              key={t.name}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.4, delay: idx * 0.08 }}
              className="rounded-xl border border-white/10 bg-[#0b101b] p-6 flex flex-col justify-between gap-6"
            >
              <p className="text-sm text-slate-300 leading-relaxed">&ldquo;{t.quote}&rdquo;</p>
              <footer className="flex items-center gap-3 pt-4 border-t border-white/[0.06]">
                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-indigo-500/30 to-cyan-500/30 border border-white/15 grid place-items-center text-xs font-semibold text-white">
                  {t.initials}
                </div>
                <div>
                  <div className="text-sm font-semibold text-white">{t.name}</div>
                  <div className="text-xs text-slate-400">
                    {t.role} · {t.company}
                  </div>
                </div>
              </footer>
            </motion.blockquote>
          ))}
        </div>
      </div>
    </section>
  );
}
