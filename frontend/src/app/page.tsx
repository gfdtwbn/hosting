"use client";

import React, { useState } from "react";
import { MotionConfig } from "framer-motion";
import Navbar from "@/components/landing/Navbar";
import HeroSection from "@/components/landing/HeroSection";
import TrustedBy from "@/components/landing/TrustedBy";
import FeaturesSection from "@/components/landing/FeaturesSection";
import HowItWorks from "@/components/landing/HowItWorks";
import PlatformShowcase from "@/components/landing/PlatformShowcase";
import PricingSection from "@/components/landing/PricingSection";
import FaqSection from "@/components/landing/FaqSection";
import FinalCta from "@/components/landing/FinalCta";
import Footer from "@/components/landing/Footer";

export default function LandingPage() {
  const [salesOpen, setSalesOpen] = useState(false);

  return (
    <MotionConfig reducedMotion="user">
      <div className="min-h-screen flex flex-col bg-[#000000] text-[#eeeeee]">
        <Navbar onContactSales={() => setSalesOpen(true)} />
        <main className="flex-1">
          <HeroSection />
          <TrustedBy />
          <FeaturesSection />
          <HowItWorks />
          <PlatformShowcase />
          <PricingSection salesOpen={salesOpen} setSalesOpen={setSalesOpen} />
          <FaqSection />
          <FinalCta />
        </main>
        <Footer />
      </div>
    </MotionConfig>
  );
}
