"use client";

import React, { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { ArrowUp, GitBranch, Globe, Layers, Sparkles, Terminal } from "lucide-react";

const QUICK_CHIPS = [
  {
    label: "Host a website ZIP",
    prompt: "Upload website ZIP and host at custom domain mybrand.autohost.local",
    target: "/hosting",
    icon: Globe,
    highlightIdx: 0,
  },
  {
    label: "Deploy Python / Bot",
    prompt: "Auto-detect Python imports, create isolated venv, and run 24/7 with crash recovery",
    target: "/upload",
    icon: Terminal,
    highlightIdx: 1,
  },
  {
    label: "Next.js + MongoDB",
    prompt: "Build Next.js production app with encrypted env vars and live SSE terminal logs",
    target: "/upload",
    icon: Layers,
    highlightIdx: 2,
  },
  {
    label: "Paste GitHub Link",
    prompt: "https://github.com/vercel/next.js",
    target: "/upload",
    icon: GitBranch,
    highlightIdx: 3,
  },
];

const GALLERY_TILES = [
  {
    src: "/gallery/hero-1.jpg",
    alt: "Frosted obsidian glass slabs and liquid chrome runtime showcase",
    tag: "Static & ZIP",
    posClass: "hidden md:block absolute -top-2 left-2 lg:left-6 w-40 lg:w-48 aspect-[3/4] -rotate-2",
    depth: 16,
    floatY: [-6, 6],
    duration: 6.2,
  },
  {
    src: "/gallery/hero-2.jpg",
    alt: "Smoked-quartz prism cubes refracting isolated container light",
    tag: "Python & Bots",
    posClass: "hidden md:block absolute top-12 right-2 lg:right-6 w-44 lg:w-52 aspect-[4/5] rotate-2",
    depth: -18,
    floatY: [7, -7],
    duration: 7.4,
  },
  {
    src: "/gallery/hero-3.jpg",
    alt: "Brushed titanium concentric rings with aurora edge glow",
    tag: "Next.js + DB",
    posClass: "hidden lg:block absolute bottom-4 left-10 w-52 aspect-[16/10] rotate-1",
    depth: 20,
    floatY: [-5, 7],
    duration: 6.8,
  },
  {
    src: "/gallery/hero-4.jpg",
    alt: "Luminous optical fiber network connecting matte basalt nodes",
    tag: "Edge Mesh",
    posClass: "hidden lg:block absolute bottom-2 right-12 w-44 aspect-[4/3] -rotate-1",
    depth: -15,
    floatY: [5, -6],
    duration: 7.9,
  },
];

function FloatingTile({
  tile,
  idx,
  isHighlighted,
  isDimmed,
  smoothX,
  smoothY,
}: {
  tile: (typeof GALLERY_TILES)[number];
  idx: number;
  isHighlighted: boolean;
  isDimmed: boolean;
  smoothX: ReturnType<typeof useSpring>;
  smoothY: ReturnType<typeof useSpring>;
}) {
  const x = useTransform(smoothX, [-1, 1], [-tile.depth, tile.depth]);
  const y = useTransform(smoothY, [-1, 1], [-tile.depth * 0.7, tile.depth * 0.7]);

  return (
    <motion.div
      style={{ x, y }}
      initial={{ opacity: 0, scale: 0.9, y: 22 }}
      animate={{
        opacity: isHighlighted ? 1 : isDimmed ? 0.45 : 0.92,
        scale: isHighlighted ? 1.07 : 1,
        y: 0,
      }}
      transition={{ duration: 0.55, delay: idx * 0.09, ease: [0.22, 1, 0.36, 1] }}
      className={`${tile.posClass} pointer-events-none select-none z-0`}
    >
      <motion.div
        animate={{ y: tile.floatY }}
        transition={{
          duration: tile.duration,
          repeat: Infinity,
          repeatType: "mirror",
          ease: "easeInOut",
          delay: idx * 0.4,
        }}
        className={`relative w-full h-full rounded-[24px] overflow-hidden border transition-all duration-500 shadow-[0_24px_60px_rgba(0,0,0,0.95)] ${
          isHighlighted
            ? "border-[#eeeeee]/65 shadow-[0_0_40px_rgba(238,238,238,0.16)]"
            : "border-[#eeeeee]/15"
        }`}
      >
        <img
          src={tile.src}
          alt={tile.alt}
          className="w-full h-full object-cover transition-transform duration-700"
        />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#000000]/75 via-transparent to-[#ffffff]/[0.05]" />
        <div className="absolute bottom-2.5 left-2.5 px-2.5 py-1 rounded-full bg-[#000000]/65 backdrop-blur-md border border-[#eeeeee]/15 text-[10px] tracking-[0.06em] uppercase text-[#eeeeee]/90">
          {tile.tag}
        </div>
      </motion.div>
    </motion.div>
  );
}

export default function HeroSection() {
  const router = useRouter();
  const sectionRef = useRef<HTMLElement>(null);
  const [command, setCommand] = useState("");
  const [activeChip, setActiveChip] = useState<number | null>(null);
  const [hoveredChip, setHoveredChip] = useState<number | null>(null);
  const [inputFocused, setInputFocused] = useState(false);
  const [routeTarget, setRouteTarget] = useState("/upload");
  const [statusNote, setStatusNote] = useState("");

  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);
  const smoothX = useSpring(mouseX, { stiffness: 70, damping: 20, mass: 0.6 });
  const smoothY = useSpring(mouseY, { stiffness: 70, damping: 20, mass: 0.6 });

  const spotlightIdx = hoveredChip !== null ? hoveredChip : activeChip;

  const handleMouseMove = (e: React.MouseEvent<HTMLElement>) => {
    if (!sectionRef.current) return;
    const rect = sectionRef.current.getBoundingClientRect();
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
    mouseX.set(nx);
    mouseY.set(ny);
  };

  const handleMouseLeave = () => {
    mouseX.set(0);
    mouseY.set(0);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = command.trim();
    if (q.toLowerCase().includes("github.com/")) {
      setStatusNote("Opening GitHub repository importer…");
      router.push(`/upload?github=${encodeURIComponent(q)}`);
      return;
    }
    const dest = q.toLowerCase().includes("domain") || q.toLowerCase().includes("site") ? "/hosting" : routeTarget;
    setStatusNote("Opening AutoHost deployment workspace…");
    router.push(dest);
  };

  return (
    <section
      ref={sectionRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      className="relative bg-[#000000] pt-16 pb-24 lg:pt-24 lg:pb-32 overflow-hidden"
    >
      {/* Subtle Ambient Monochrome Spotlight Behind Hero */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[680px] h-[420px] rounded-full bg-[radial-gradient(ellipse_at_center,rgba(238,238,238,0.08)_0%,rgba(96,96,96,0.04)_42%,transparent_72%)] blur-2xl animate-ambient-glow"
      />

      <div className="relative max-w-[1280px] mx-auto px-6">
        {/* Floating Hosted Site Artwork Tiles — Interactive Parallax + Levitation */}
        {GALLERY_TILES.map((tile, idx) => (
          <FloatingTile
            key={tile.src}
            tile={tile}
            idx={idx}
            isHighlighted={spotlightIdx !== null && spotlightIdx === idx}
            isDimmed={spotlightIdx !== null && spotlightIdx !== idx}
            smoothX={smoothX}
            smoothY={smoothY}
          />
        ))}

        {/* Centered Editorial Hero */}
        <div className="relative z-10 max-w-2xl mx-auto text-center space-y-8 pt-6 pb-4">
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="inline-flex items-center gap-2.5 rounded-full bg-[#191919]/80 backdrop-blur-md border border-[#303030] px-3.5 py-1.5 text-[11px] tracking-[0.14em] uppercase text-[#b4b4b4]"
          >
            <span className="relative flex h-2 w-2" aria-hidden="true">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#4ade80] opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-[#4ade80]" />
            </span>
            <span>Upload. Detect. Install. Run. Deploy.</span>
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 16, filter: "blur(8px)" }}
            animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
            transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            className="font-editorial text-[42px] sm:text-[58px] text-[#eeeeee] leading-[1.08] tracking-[-0.036em]"
          >
            What should we{" "}
            <span className="font-editorial-italic relative inline-block">
              deploy
              <motion.span
                aria-hidden="true"
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ duration: 0.7, delay: 0.45, ease: [0.22, 1, 0.36, 1] }}
                className="absolute -bottom-1 left-0 right-0 h-[1px] origin-left bg-gradient-to-r from-transparent via-[#eeeeee]/70 to-transparent"
              />
            </span>
            ?
          </motion.h1>

          {/* Hero Deploy Input — Carbon #191919, 24px radius, Interactive Focus Glow */}
          <motion.form
            onSubmit={handleSubmit}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.12, ease: [0.22, 1, 0.36, 1] }}
            className={`relative w-full bg-[#191919]/90 backdrop-blur-xl rounded-[24px] p-6 text-left border transition-all duration-300 ${
              inputFocused
                ? "border-[#eeeeee] shadow-[0_0_45px_rgba(238,238,238,0.12)]"
                : "border-[#b4b4b4]/80 hover:border-[#eeeeee]/80 shadow-[0_20px_50px_rgba(0,0,0,0.75)]"
            }`}
          >
            <div className="flex items-center gap-4">
              <Sparkles
                className={`w-4 h-4 shrink-0 transition-colors duration-300 ${
                  inputFocused ? "text-[#eeeeee]" : "text-[#7b7b7b]"
                }`}
              />
              <input
                type="text"
                value={command}
                onFocus={() => setInputFocused(true)}
                onBlur={() => setInputFocused(false)}
                onChange={(e) => setCommand(e.target.value)}
                placeholder="Paste a GitHub repo URL, drop a ZIP, Python bot, Next.js app, or domain…"
                aria-label="Deployment intent input"
                className="w-full bg-transparent text-[15px] text-[#eeeeee] placeholder-[#7b7b7b] focus:outline-none"
              />
              <motion.button
                type="submit"
                aria-label="Launch deployment"
                whileHover={{ scale: 1.08 }}
                whileTap={{ scale: 0.92 }}
                className="shrink-0 w-7 h-7 rounded-full bg-[#eeeeee] hover:bg-[#ffffff] text-[#050505] grid place-items-center transition-colors shadow-[0_0_20px_rgba(238,238,238,0.25)]"
              >
                <ArrowUp className="w-3.5 h-3.5 stroke-[2.2]" />
              </motion.button>
            </div>
            {statusNote && (
              <motion.div
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                className="mt-3 text-[12px] text-[#b4b4b4]"
              >
                {statusNote}
              </motion.div>
            )}
          </motion.form>

          {/* Pill Suggestion Chips */}
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="flex flex-wrap items-center justify-center gap-2.5"
          >
            {QUICK_CHIPS.map((chip) => {
              const Icon = chip.icon;
              const active = activeChip === chip.highlightIdx;
              return (
                <motion.button
                  key={chip.label}
                  type="button"
                  whileHover={{ y: -2 }}
                  whileTap={{ scale: 0.97 }}
                  onMouseEnter={() => setHoveredChip(chip.highlightIdx)}
                  onMouseLeave={() => setHoveredChip(null)}
                  onClick={() => {
                    setCommand(chip.prompt);
                    setRouteTarget(chip.target);
                    setActiveChip(chip.highlightIdx);
                  }}
                  className={`inline-flex items-center gap-2 rounded-full border px-[14px] py-[6px] text-[14px] text-[#eeeeee] transition-all duration-200 ${
                    active
                      ? "bg-[#303030] border-[#eeeeee] shadow-[0_0_24px_rgba(238,238,238,0.12)]"
                      : "bg-[#000000]/60 backdrop-blur-sm border-[#b4b4b4]/70 hover:bg-[#191919] hover:border-[#eeeeee]"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5 text-[#b4b4b4]" />
                  {chip.label}
                </motion.button>
              );
            })}
          </motion.div>

          {/* Mobile Gallery Strip */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.25 }}
            className="grid grid-cols-3 gap-2 md:hidden pt-4"
          >
            {[
              { src: "/gallery/hero-1.jpg", alt: "Hosted web preview" },
              { src: "/gallery/hero-2.jpg", alt: "Hosted studio site" },
              { src: "/gallery/hero-3.jpg", alt: "Hosted static site" },
            ].map((item) => (
              <div
                key={item.src}
                className="aspect-[3/4] rounded-[14px] overflow-hidden border border-[#eeeeee]/15 bg-[#191919]"
              >
                <img src={item.src} alt={item.alt} className="w-full h-full object-cover" />
              </div>
            ))}
          </motion.div>
        </div>
      </div>
    </section>
  );
}
