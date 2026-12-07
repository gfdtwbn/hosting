import type { Metadata } from "next";
import { Geist, Playfair_Display } from "next/font/google";
import "./globals.css";

const geist = Geist({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-geist",
});

const redaction = Playfair_Display({
  subsets: ["latin"],
  weight: ["400"],
  style: ["normal", "italic"],
  variable: "--font-redaction",
});

export const metadata: Metadata = {
  title: "AutoHost — Upload. Detect. Install. Run. Deploy.",
  description:
    "Universal auto hosting platform for Python, Node.js, Next.js, static websites, and ZIP archives with isolated execution, custom domains, and persistent recovery.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${geist.variable} ${redaction.variable}`}>
      <body className="min-h-screen bg-[#000000] text-[#eeeeee] font-geist-ui antialiased selection:bg-[#303030] selection:text-[#eeeeee]">
        {children}
      </body>
    </html>
  );
}
