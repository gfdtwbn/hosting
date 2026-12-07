"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";

export default function FinalCta() {
  return (
    <section className="bg-[#000000] py-20 lg:py-28">
      <div className="max-w-[1280px] mx-auto px-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="relative overflow-hidden bg-[#191919] border border-[#b4b4b4]/85 rounded-[24px] p-8 sm:p-12 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-8 text-left shadow-[0_24px_70px_rgba(0,0,0,0.85)]"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-24 -top-24 w-72 h-72 rounded-full bg-[radial-gradient(circle,rgba(238,238,238,0.09)_0%,transparent_70%)] blur-2xl animate-ambient-glow"
          />

          <div className="relative z-10 space-y-3 max-w-2xl">
            <h2 className="font-editorial text-[42px] text-[#eeeeee] leading-[1.1] tracking-[-0.036em]">
              Upload once. Let it <span className="font-editorial-italic">run</span>.
            </h2>
            <p className="text-[16px] leading-[1.4] tracking-[-0.01em] text-[#b4b4b4]">
              Launch websites, APIs, Next.js apps, and 24/7 bots from one monochrome control plane.
            </p>
          </div>
          <div className="relative z-10 flex flex-wrap items-center gap-3">
            <Link
              href="/upload"
              className="bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] rounded-full px-[18px] py-[11px] text-[14px] font-medium transition-all hover:scale-[1.03] active:scale-[0.98]"
            >
              Upload Project
            </Link>
            <Link
              href="/hosting"
              className="bg-transparent hover:bg-[#303030] border border-[#b4b4b4] hover:border-[#eeeeee] rounded-[10px] px-[16px] py-[11px] text-[14px] font-medium text-[#eeeeee] transition-all hover:scale-[1.02] active:scale-[0.98]"
            >
              Host Website ZIP
            </Link>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
