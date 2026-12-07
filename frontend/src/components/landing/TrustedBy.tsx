import React from "react";

const SUPPORTED_STACKS = [
  "PYTHON 3",
  "NEXT.JS 15",
  "FASTAPI",
  "FLASK",
  "DJANGO",
  "NODE.JS 22",
  "EXPRESS",
  "REACT & VITE",
  "STATIC ZIP",
  "MONGODB ATLAS",
];

export default function TrustedBy() {
  const repeated = [...SUPPORTED_STACKS, ...SUPPORTED_STACKS];

  return (
    <section className="bg-[#000000] py-12 overflow-hidden">
      <div className="max-w-[1280px] mx-auto px-6 mb-6">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#7b7b7b]">
          Auto-detected runtimes &amp; frameworks ready out of the box
        </p>
      </div>
      <div className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-y-0 left-0 w-24 bg-gradient-to-r from-[#000000] to-transparent z-10" />
        <div className="pointer-events-none absolute inset-y-0 right-0 w-24 bg-gradient-to-l from-[#000000] to-transparent z-10" />
        <div className="animate-marquee flex items-center gap-16 px-6">
          {repeated.map((name, i) => (
            <span
              key={`${name}-${i}`}
              className="text-[14px] tracking-[0.2em] text-[#7b7b7b] hover:text-[#eeeeee] transition-colors whitespace-nowrap select-none"
            >
              {name}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
