import React from "react";
import Link from "next/link";
import { BrandLogo } from "./BrandLogo";

const FOOTER_COLUMNS = [
  {
    heading: "Hosting",
    links: [
      { label: "Web Apps", href: "#disciplines" },
      { label: "Website ZIP", href: "/hosting" },
      { label: "Bots & APIs", href: "#disciplines" },
      { label: "Deployments", href: "/deployments" },
    ],
  },
  {
    heading: "Workspace",
    links: [
      { label: "Dashboard", href: "/dashboard" },
      { label: "My Projects", href: "/projects" },
      { label: "Upload Project", href: "/upload" },
      { label: "Live Logs", href: "/logs" },
    ],
  },
  {
    heading: "Platform",
    links: [
      { label: "Documentation", href: "/docs" },
      { label: "Pricing", href: "#pricing" },
      { label: "FAQ", href: "#faq" },
      { label: "Sign In", href: "/login" },
    ],
  },
];

export default function Footer() {
  return (
    <footer className="bg-[#000000] pt-12 pb-16">
      <div className="max-w-[1280px] mx-auto px-6">
        <div className="border-t border-[#303030] pt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-10">
          <div className="lg:col-span-2 space-y-4 text-left">
            <BrandLogo />
            <p className="text-[14px] leading-[1.37] text-[#7b7b7b] max-w-xs">
              Universal auto hosting platform — Upload. Detect. Install. Run. Deploy.
            </p>
          </div>

          {FOOTER_COLUMNS.map((col) => (
            <div key={col.heading} className="space-y-3 text-left">
              <div className="text-[12px] font-medium text-[#eeeeee]">{col.heading}</div>
              <ul className="space-y-1.5">
                {col.links.map((item) => (
                  <li key={item.label}>
                    <Link href={item.href} className="text-[14px] text-[#7b7b7b] hover:text-[#eeeeee] transition-colors">
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-12 pt-6 border-t border-[#191919] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-[12px] text-[#7b7b7b]">
          <span>&copy; {new Date().getFullYear()} AutoHost Platform</span>
          <span>Obsidian #000000 · Carbon #191919 · Bone #eeeeee</span>
        </div>
      </div>
    </footer>
  );
}
