import type { Metadata } from "next";

import { SiteFooter, SiteHeader } from "@/components/SiteChrome";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "In Memoriam Anonymi",
    template: "%s — In Memoriam Anonymi",
  },
  description:
    "A constellation of 265 anonymous participants and the limits of machine interpretation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">
          Skip to the work
        </a>
        <SiteHeader />
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
