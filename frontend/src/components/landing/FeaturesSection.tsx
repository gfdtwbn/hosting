"use client";

import React from "react";
import { motion } from "framer-motion";

const CAPABILITIES = [
  {
    num: "01",
    title: "Detect",
    badge: "AST Scan",
    image: "/gallery/hero-1.jpg",
    alt: "Frosted obsidian glass slabs representing recursive file scanning",
    desc: "Recursively inspects ZIPs, folders, monorepos, package.json scripts, and Python AST imports to configure runtimes automatically.",
    bullet: "Zero-config language & framework discovery",
  },
  {
    num: "02",
    title: "Install",
    badge: "Isolated",
    image: "/gallery/hero-2.jpg",
    alt: "Smoked quartz geometric prisms representing isolated dependency builds",
    desc: "Provisions isolated Python virtual environments and Node.js builds with cached dependency layers and encrypted secrets.",
    bullet: "ZIP-slip, malware & secret-redaction guards",
  },
  {
    num: "03",
    title: "Deploy",
    badge: "Auto-Heal",
    image: "/gallery/hero-3.jpg",
    alt: "Brushed titanium concentric rings representing custom domain deployment",
    desc: "Allocates ports, checks custom domain availability, streams live logs, and auto-recovers apps across restarts and crashes.",
    bullet: "Same-DB re-upload & persistent MongoDB sync",
  },
];

export default function FeaturesSection() {
  return (
    <section id="capabilities" className="bg-[#000000] py-16 lg:py-24">
      <div className="max-w-[1280px] mx-auto px-6">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="max-w-2xl mb-12 text-left"
        >
          <h2 className="font-editorial text-[42px] text-[#eeeeee] leading-[1.1] tracking-[-0.036em] mb-4">
            Hosting that configures <span className="font-editorial-italic">itself</span>
          </h2>
          <p className="text-[16px] leading-[1.4] tracking-[-0.01em] text-[#b4b4b4]">
            Upload an individual script, full-stack folder, or website archive. AutoHost handles inspection, isolation,
            and recovery.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {CAPABILITIES.map((card, idx) => (
            <motion.article
              key={card.num}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.5, delay: idx * 0.1, ease: [0.22, 1, 0.36, 1] }}
              whileHover={{ y: -6 }}
              className="group relative bg-[#191919] border border-[#b4b4b4]/75 hover:border-[#eeeeee] rounded-[24px] p-6 flex flex-col justify-between gap-5 transition-colors duration-300 shadow-[0_16px_40px_rgba(0,0,0,0.6)] hover:shadow-[0_24px_60px_rgba(238,238,238,0.06)] overflow-hidden"
            >
              {/* Subtle top sheen on hover */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#eeeeee]/60 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500"
              />

              <div className="space-y-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-baseline gap-3">
                    <span className="text-[30px] font-semibold leading-[1.1] text-[#7b7b7b] group-hover:text-[#b4b4b4] transition-colors">
                      {card.num}
                    </span>
                    <h3 className="text-[30px] font-semibold leading-[1.1] text-[#eeeeee]">{card.title}</h3>
                  </div>
                  <span className="rounded-full bg-[#000000]/70 border border-[#303030] group-hover:border-[#606060] px-2.5 py-1 text-[11px] font-medium text-[#b4b4b4] group-hover:text-[#eeeeee] transition-colors">
                    {card.badge}
                  </span>
                </div>

                <div className="relative aspect-[4/3] w-full rounded-[16px] overflow-hidden bg-[#000000] border border-[#303030] group-hover:border-[#606060] transition-colors">
                  <img
                    src={card.image}
                    alt={card.alt}
                    className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.07]"
                  />
                  <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/65 via-transparent to-transparent opacity-70 group-hover:opacity-40 transition-opacity duration-500" />
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-1000 ease-out bg-gradient-to-r from-transparent via-[#ffffff]/10 to-transparent skew-x-[-20deg]"
                  />
                </div>

                <p className="text-[15px] leading-[1.4] text-[#b4b4b4] text-left">{card.desc}</p>
              </div>

              <div className="pt-3 border-t border-[#303030] group-hover:border-[#606060]/70 text-[14px] font-semibold text-[#eeeeee] text-left transition-colors flex items-center justify-between">
                <span>{card.bullet}</span>
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  );
}
