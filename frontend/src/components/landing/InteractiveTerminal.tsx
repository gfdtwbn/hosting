"use client";

import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Check, CheckCircle2, Copy, RotateCcw } from "lucide-react";

const TERMINAL_LINES = [
  { text: "$ git push origin main", type: "cmd" },
  { text: "$ Building application...", type: "info" },
  { text: "$ Installing dependencies...", type: "info" },
  { text: "$ Running production build...", type: "info" },
  { text: "$ Deploying application...", type: "info" },
  { text: "$ Deployment successful!", type: "success" },
];

export default function InteractiveTerminal() {
  const [visibleCount, setVisibleCount] = useState(1);
  const [typedChars, setTypedChars] = useState(0);
  const [copied, setCopied] = useState(false);
  const [runKey, setRunKey] = useState(0);

  useEffect(() => {
    setVisibleCount(1);
    setTypedChars(0);
    let lineIdx = 0;
    let charIdx = 0;

    const timer = setInterval(() => {
      const currentLine = TERMINAL_LINES[lineIdx];
      if (!currentLine) {
        clearInterval(timer);
        return;
      }
      if (charIdx < currentLine.text.length) {
        charIdx += 2;
        setTypedChars(charIdx);
      } else if (lineIdx < TERMINAL_LINES.length - 1) {
        lineIdx += 1;
        charIdx = 0;
        setVisibleCount(lineIdx + 1);
        setTypedChars(0);
      } else {
        clearInterval(timer);
      }
    }, 34);

    return () => clearInterval(timer);
  }, [runKey]);

  const progress = Math.round((visibleCount / TERMINAL_LINES.length) * 100);
  const completed = visibleCount === TERMINAL_LINES.length && typedChars >= TERMINAL_LINES[TERMINAL_LINES.length - 1].text.length;

  const copyCommand = () => {
    navigator.clipboard.writeText("git push origin main");
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <section id="terminal" className="bg-[#06080d] py-24 border-b border-white/[0.06]">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <p className="text-xs font-mono uppercase tracking-[0.2em] text-cyan-400 mb-3">Developer Workflow</p>
          <h2 className="text-3xl sm:text-4xl font-semibold tracking-tight text-white">
            Push code. Watch production go live.
          </h2>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.5 }}
          className="rounded-2xl border border-white/12 bg-[#090d16] shadow-[0_24px_80px_rgba(0,0,0,0.65)] overflow-hidden"
        >
          {/* Header */}
          <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 border-b border-white/[0.08] bg-[#0d1322]">
            <div className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-rose-400/80" />
              <span className="w-3 h-3 rounded-full bg-amber-400/80" />
              <span className="w-3 h-3 rounded-full bg-emerald-400/80" />
              <span className="ml-2 text-xs font-mono text-slate-400">strata-cli — bash</span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={copyCommand}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md border border-white/10 bg-white/[0.03] hover:bg-white/[0.08] text-xs font-mono text-slate-300 transition"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? "Copied" : "Copy command"}
              </button>
              <button
                type="button"
                onClick={() => setRunKey((k) => k + 1)}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md border border-white/10 bg-white/[0.03] hover:bg-white/[0.08] text-xs font-mono text-slate-300 transition"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Replay
              </button>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="h-1 bg-slate-900">
            <motion.div
              className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-emerald-400"
              animate={{ width: `${progress}%` }}
              transition={{ duration: 0.25 }}
            />
          </div>

          {/* Terminal Body */}
          <div className="p-6 font-mono text-sm leading-7 min-h-[250px] flex flex-col justify-between bg-[#05070c]">
            <div className="space-y-1">
              {TERMINAL_LINES.slice(0, visibleCount).map((line, i) => {
                const isLast = i === visibleCount - 1;
                const display = isLast ? line.text.slice(0, typedChars) : line.text;
                const colorClass =
                  line.type === "success"
                    ? "text-emerald-400 font-semibold"
                    : line.type === "cmd"
                      ? "text-white"
                      : "text-cyan-300/90";
                return (
                  <div key={`${runKey}-${i}`} className={colorClass}>
                    {display}
                    {isLast && (
                      <span className="inline-block w-2 h-4 ml-1 align-middle bg-cyan-400 animate-pulse" />
                    )}
                  </div>
                );
              })}
            </div>

            <div className="pt-4 mt-4 border-t border-white/[0.06] flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-slate-400">
                Pipeline progress: <span className="text-white">{progress}%</span>
              </span>
              {completed ? (
                <span className="inline-flex items-center gap-1.5 text-emerald-400">
                  <CheckCircle2 className="w-4 h-4" />
                  Live · https://app.stratacloud.example (Demo)
                </span>
              ) : (
                <span className="text-amber-300">Executing build stages...</span>
              )}
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
