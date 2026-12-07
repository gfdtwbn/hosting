import React from "react";

export function BrandLogo({ className = "h-8 w-auto" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width="26"
        height="26"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect x="1" y="1" width="26" height="26" rx="7" stroke="#eeeeee" strokeWidth="1.2" />
        <path d="M14 6.5L21 19.5H7L14 6.5Z" stroke="#eeeeee" strokeWidth="1.2" strokeLinejoin="round" />
        <line x1="10.2" y1="15.5" x2="17.8" y2="15.5" stroke="#b4b4b4" strokeWidth="1.1" />
      </svg>
      <span className="font-editorial text-[22px] leading-none tracking-[-0.03em] text-[#eeeeee]">
        AutoHost
      </span>
    </span>
  );
}
