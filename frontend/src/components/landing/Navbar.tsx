"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, Menu, X } from "lucide-react";
import { BrandLogo } from "./BrandLogo";

interface DropdownItem {
  label: string;
  desc: string;
  href: string;
}

const DROPDOWNS: Record<string, DropdownItem[]> = {
  Hosting: [
    { label: "Web Apps", desc: "Next.js, React, Vite, FastAPI, Flask & Django", href: "#disciplines" },
    { label: "Static Websites", desc: "Upload a ZIP & claim a custom domain instantly", href: "/hosting" },
    { label: "Bots & Workers", desc: "24/7 Python & Node processes with auto-recovery", href: "#disciplines" },
  ],
  Runtimes: [
    { label: "Deep Scanner", desc: "Auto-detects frameworks, ports & Python imports", href: "#capabilities" },
    { label: "Isolated Installer", desc: "Isolated Python venvs & npm/pnpm/yarn/bun builds", href: "#capabilities" },
    { label: "Recovery Manager", desc: "Survives restarts, crashes & server reboots", href: "#scale-workflow" },
  ],
};

export default function Navbar({ onContactSales }: { onContactSales?: () => void }) {
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const onOutside = (e: MouseEvent) => {
      if (navRef.current && !navRef.current.contains(e.target as Node)) {
        setOpenMenu(null);
      }
    };
    document.addEventListener("mousedown", onOutside);
    return () => document.removeEventListener("mousedown", onOutside);
  }, []);

  return (
    <header ref={navRef} className="sticky top-0 z-50 bg-[#000000]/90 backdrop-blur-md">
      <div className="max-w-[1280px] mx-auto px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="focus:outline-none">
          <BrandLogo />
        </Link>

        <nav className="hidden lg:flex items-center gap-6" aria-label="Primary">
          {Object.keys(DROPDOWNS).map((key) => {
            const active = openMenu === key;
            const isNew = key === "Runtimes";
            return (
              <div
                key={key}
                className="relative"
                onMouseEnter={() => setOpenMenu(key)}
                onMouseLeave={() => setOpenMenu(null)}
              >
                <button
                  type="button"
                  onClick={() => setOpenMenu(key)}
                  aria-expanded={active}
                  className="inline-flex items-center gap-1.5 text-[14px] leading-[1.37] tracking-[-0.001em] text-[#eeeeee] hover:text-[#b4b4b4] transition-colors"
                >
                  <span>{key}</span>
                  {isNew && (
                    <span className="inline-flex items-center gap-1.5 bg-[#191919] rounded-[10px] px-[8px] py-[1px] text-[11px] font-medium text-[#eeeeee]">
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4ade80]" aria-hidden="true" />
                      New
                    </span>
                  )}
                  <ChevronDown className={`w-3.5 h-3.5 text-[#b4b4b4] transition-transform duration-150 ${active ? "rotate-180" : ""}`} />
                </button>

                <AnimatePresence>
                  {active && (
                    <motion.div
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: 4 }}
                      transition={{ duration: 0.15 }}
                      className="absolute left-0 top-full pt-3 w-72 z-50"
                    >
                      <div className="rounded-[24px] border border-[#b4b4b4] bg-[#191919] p-2">
                        {DROPDOWNS[key].map((item) => (
                          <Link
                            key={item.label}
                            href={item.href}
                            onClick={() => setOpenMenu(null)}
                            className="block p-3 rounded-[16px] hover:bg-[#303030] transition-colors"
                          >
                            <div className="text-[14px] font-medium text-[#eeeeee]">{item.label}</div>
                            <div className="text-[12px] text-[#7b7b7b] mt-0.5">{item.desc}</div>
                          </Link>
                        ))}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}

          <Link href="/hosting" className="text-[14px] text-[#eeeeee] hover:text-[#b4b4b4] transition-colors">
            Website ZIP
          </Link>
          <Link href="#pricing" className="text-[14px] text-[#eeeeee] hover:text-[#b4b4b4] transition-colors">
            Pricing
          </Link>
          <Link href="/docs" className="text-[14px] text-[#eeeeee] hover:text-[#b4b4b4] transition-colors">
            Docs
          </Link>
        </nav>

        <div className="hidden lg:flex items-center gap-2.5">
          <button
            type="button"
            onClick={onContactSales}
            className="bg-transparent hover:bg-[#191919] border border-[#b4b4b4] rounded-[10px] px-[13px] py-[9px] text-[14px] font-medium text-[#eeeeee] leading-none transition-colors"
          >
            Contact sales
          </button>
          <Link
            href="/dashboard"
            className="bg-[#eeeeee] hover:bg-[#bfbfbf] text-[#050505] rounded-full px-[14px] py-[9px] text-[14px] font-medium leading-none transition-colors"
          >
            Open Console
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-label="Toggle Menu"
          aria-expanded={mobileOpen}
          className="lg:hidden p-2 rounded-[10px] border border-[#b4b4b4] text-[#eeeeee] hover:bg-[#191919]"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="lg:hidden bg-[#000000] border-b border-[#b4b4b4]/40 overflow-hidden"
          >
            <div className="px-6 py-5 space-y-4">
              {Object.entries(DROPDOWNS).map(([group, items]) => (
                <div key={group} className="space-y-1.5">
                  <div className="text-[11px] uppercase tracking-wider text-[#7b7b7b]">{group}</div>
                  {items.map((item) => (
                    <Link key={item.label} href={item.href} onClick={() => setMobileOpen(false)} className="block py-1 text-[14px] text-[#eeeeee]">
                      {item.label}
                    </Link>
                  ))}
                </div>
              ))}
              <Link href="/hosting" onClick={() => setMobileOpen(false)} className="block py-1 text-[14px] text-[#eeeeee]">
                Website ZIP
              </Link>
              <Link href="#pricing" onClick={() => setMobileOpen(false)} className="block py-1 text-[14px] text-[#eeeeee]">
                Pricing
              </Link>
              <Link href="/docs" onClick={() => setMobileOpen(false)} className="block py-1 text-[14px] text-[#eeeeee]">
                Docs
              </Link>
              <div className="pt-3 flex flex-col gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    onContactSales?.();
                  }}
                  className="w-full border border-[#b4b4b4] rounded-[10px] py-[9px] text-[14px] font-medium text-[#eeeeee]"
                >
                  Contact sales
                </button>
                <Link
                  href="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="w-full text-center bg-[#eeeeee] text-[#050505] rounded-full py-[9px] text-[14px] font-medium"
                >
                  Open Console
                </Link>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}
