"use client";

import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Plus } from "lucide-react";

const FAQS = [
  {
    q: "What can I upload and host on AutoHost?",
    a: "Upload single .py/.js/.ts/.html/.rb/.sh files, complete project folders, or .zip/.tar/.tar.gz archives. AutoHost supports Python (FastAPI, Flask, Django, bots, scripts), Node.js (Next.js, React, Vite, Express), and static websites.",
  },
  {
    q: "How does custom domain availability checking work?",
    a: "When hosting a website ZIP or project, enter a domain or site slug (such as hosting.myurl). AutoHost checks existing projects in real time, blocks duplicates, and suggests available alternatives.",
  },
  {
    q: "What happens if I upload a Python file without requirements.txt?",
    a: "AutoHost inspects your Python AST imports, skips standard-library and optional try/except modules, and automatically installs required packages (such as httpx or python-telegram-bot) into an isolated virtual environment.",
  },
  {
    q: "What happens if I delete a file and re-upload it?",
    a: "You can delete and replace files directly inside the File Manager or re-upload with the same project name — AutoHost preserves your runtime database files, env variables, and project configuration.",
  },
  {
    q: "Do running apps survive server restarts and crashes?",
    a: "Yes. The Project Recovery Manager reconnects to running apps across backend restarts, restores persisted state from MongoDB/SQLite, and restarts crashed processes with exponential backoff.",
  },
];

export default function FaqSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section id="faq" className="bg-[#000000] py-16 lg:py-24">
      <div className="max-w-[1280px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 gap-12">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          className="lg:col-span-4 text-left"
        >
          <h2 className="font-editorial text-[42px] text-[#eeeeee] leading-[1.1] tracking-[-0.036em]">
            Hosting <span className="font-editorial-italic">questions</span>
          </h2>
        </motion.div>

        <div className="lg:col-span-8 space-y-3">
          {FAQS.map((item, idx) => {
            const isOpen = openIndex === idx;
            return (
              <motion.div
                key={item.q}
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ duration: 0.4, delay: idx * 0.05, ease: [0.22, 1, 0.36, 1] }}
                className={`bg-[#191919] border rounded-[24px] overflow-hidden transition-colors duration-200 ${
                  isOpen ? "border-[#eeeeee]/80" : "border-[#b4b4b4]/70 hover:border-[#eeeeee]/60"
                }`}
              >
                <button
                  type="button"
                  onClick={() => setOpenIndex(isOpen ? null : idx)}
                  aria-expanded={isOpen}
                  className="w-full px-6 py-5 text-left flex items-center justify-between gap-4"
                >
                  <span className="text-[16px] font-medium text-[#eeeeee]">{item.q}</span>
                  <Plus
                    className={`w-4 h-4 text-[#b4b4b4] shrink-0 transition-transform duration-200 ${
                      isOpen ? "rotate-45 text-[#eeeeee]" : ""
                    }`}
                  />
                </button>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.2 }}
                      className="overflow-hidden"
                    >
                      <div className="px-6 pb-5 text-[14px] leading-[1.4] text-[#b4b4b4] text-left">{item.a}</div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
