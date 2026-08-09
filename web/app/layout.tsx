import type { Metadata } from "next";

import { SiteFooter, SiteHeader } from "@/components/SiteChrome";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Letters to the Thousand",
    template: "%s — Letters to the Thousand",
  },
  description:
    "265 anonymous participants in open EEG datasets, drawn at one bit, and the unreviewed letters a weak classifier addressed to them.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">
          Skip to the work
        </a>
        <SiteHeader />
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
