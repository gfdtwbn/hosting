"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { Check, X } from "lucide-react";

const PLANS = [
  {
    name: "Starter",
    price: "$0",
    cadence: "per month (placeholder)",
    desc: "Host single Python scripts, bots, and static HTML ZIP websites with custom slugs.",
    features: ["Free tier", "ZIP & file upload", "Domain availability check", "Live SSE logs"],
    cta: "Get started for free",
    highlighted: false,
  },
  {
    name: "Pro",
    price: "$19",
    cadence: "per month (placeholder)",
    desc: "Run Next.js, FastAPI, Flask, and full-stack projects with crash recovery & persistent DB.",
    features: ["Unlimited projects", "Auto-recovery watchdog", "Same-DB re-upload backup", "Encrypted env variables"],
    cta: "Open Hosting Console",
    highlighted: true,
  },
  {
    name: "Enterprise",
    price: "Custom",
    cadence: "tailored VPS / Docker",
    desc: "Dedicated isolated container clusters, wildcard TLS, and private MongoDB/PostgreSQL.",
    features: ["Isolated Docker nodes", "CPU, RAM & PID quotas", "Admin panel & audit logs", "Dedicated support"],
    cta: "Contact sales",
    highlighted: false,
  },
];

export default function PricingSection({
  salesOpen,
  setSalesOpen,
}: {
  salesOpen: boolean;
  setSalesOpen: (open: boolean) => void;
}) {
  const [sent, setSent] = useState(false);

  return (
    <section id="pricing" className="bg-[#000000] py-16 lg:py-24">
      <div className="max-w-[1280px] mx-auto px-6">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="max-w-2xl mb-12 text-left"
        >
          <h2 className="font-editorial text-[42px] text-[#eeeeee] leading-[1.1] tracking-[-0.036em] mb-3">
            Hosting plans that <span className="font-editorial-italic">grow</span> with you
          </h2>
          <p className="text-[14px] text-[#7b7b7b]">
            Illustrative placeholder pricing tiers — configure production billing rules before launch.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {PLANS.map((plan, idx) => (
            <motion.div
              key={plan.name}
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.45, delay: idx * 0.08, ease: [0.22, 1, 0.36, 1] }}
              whileHover={{ y: -5 }}
              className={`rounded-[24px] p-6 border flex flex-col justify-between gap-8 text-left transition-colors duration-300 ${
                plan.highlighted
                  ? "bg-[#303030] border-[#eeeeee] shadow-[0_24px_60px_rgba(238,238,238,0.06)]"
                  : "bg-[#191919] border-[#b4b4b4]/75 hover:border-[#eeeeee]"
              }`}
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-[20px] font-semibold tracking-[-0.017em] text-[#eeeeee]">{plan.name}</span>
                  {plan.highlighted && (
                    <span className="bg-[#191919] border border-[#b4b4b4] rounded-[10px] px-2.5 py-0.5 text-[11px] font-medium text-[#eeeeee]">
                      Recommended
                    </span>
                  )}
                </div>

                <div className="flex items-baseline gap-2">
                  <span className="text-[42px] font-semibold leading-none tracking-[-0.03em] text-[#eeeeee]">
                    {plan.price}
                  </span>
                  <span className="text-[12px] text-[#7b7b7b]">{plan.cadence}</span>
                </div>

                <p className="text-[14px] leading-[1.37] text-[#b4b4b4]">{plan.desc}</p>

                <ul className="space-y-2.5 pt-2">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-center gap-2.5 text-[14px] text-[#eeeeee]">
                      <Check className="w-4 h-4 text-[#b4b4b4] shrink-0" />
                      {f}
                    </li>
                  ))}
                </ul>
              </div>

              {plan.name === "Enterprise" ? (
                <button
                  type="button"
                  onClick={() => {
                    setSent(false);
                    setSalesOpen(true);
                  }}
                  className="w-full bg-transparent hover:bg-[#303030] border border-[#b4b4b4] rounded-[10px] py-[10px] text-[14px] font-medium text-[#eeeeee] transition-colors"
                >
                  {plan.cta}
                </button>
              ) : (
                <Link
                  href="/dashboard"
                  className={`block text-center w-full py-[10px] text-[14px] font-medium transition-all hover:scale-[1.01] active:scale-[0.99] ${
                    plan.highlighted
                      ? "bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] rounded-full"
                      : "bg-[#000000] hover:bg-[#303030] border border-[#b4b4b4] text-[#eeeeee] rounded-full"
                  }`}
                >
                  {plan.cta}
                </Link>
              )}
            </motion.div>
          ))}
        </div>
      </div>

      <AnimatePresence>
        {salesOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 z-50 bg-[#000000]/80 backdrop-blur-sm grid place-items-center p-4"
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.94, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.94, y: 10 }}
              transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
              className="w-full max-w-md bg-[#191919] border border-[#b4b4b4] rounded-[24px] p-6 space-y-4 text-left"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-[20px] font-semibold tracking-[-0.017em] text-[#eeeeee]">
                  Contact sales (Demo)
                </h3>
                <button
                  type="button"
                  onClick={() => setSalesOpen(false)}
                  aria-label="Close modal"
                  className="p-1 text-[#b4b4b4] hover:text-[#eeeeee]"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
              {sent ? (
                <div className="p-4 rounded-[10px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee]">
                  Demo inquiry saved locally. Connect a backend CRM endpoint to route production inquiries.
                </div>
              ) : (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    setSent(true);
                  }}
                  className="space-y-3"
                >
                  <input
                    required
                    type="email"
                    placeholder="Work email"
                    className="w-full px-4 py-3 rounded-[24px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none"
                  />
                  <input
                    required
                    placeholder="Company or team"
                    className="w-full px-4 py-3 rounded-[24px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none"
                  />
                  <textarea
                    rows={3}
                    placeholder="Hosting workloads & scale requirements..."
                    className="w-full px-4 py-3 rounded-[24px] bg-[#303030] border border-[#b4b4b4] text-[14px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none"
                  />
                  <button
                    type="submit"
                    className="w-full bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] rounded-full py-2.5 text-[14px] font-medium transition-colors"
                  >
                    Submit inquiry
                  </button>
                </form>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}
