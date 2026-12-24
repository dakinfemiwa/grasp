import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata } from "next";
import { Geist, Lexend } from "next/font/google";

import { AgreementGate } from "@/components/agreement/agreement-gate";
import { SiteFooter } from "@/components/site-footer";

import "./globals.css";

// Body and interface text.
const geist = Geist({ variable: "--font-geist", subsets: ["latin"] });

// Headings, topic names and questions.
const lexend = Lexend({ variable: "--font-lexend", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "Grasp | Adaptive maths practice", template: "%s | Grasp" },
  description:
    "GCSE and A Level maths practice.",
};

// Clerk's own components, matched to the tokens in globals.css.
const clerkAppearance = {
  variables: {
    colorPrimary: "#366460",
    colorForeground: "#19252d",
    fontFamily: "var(--font-geist), system-ui, sans-serif",
    borderRadius: "6px",
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geist.variable} ${lexend.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <ClerkProvider appearance={clerkAppearance}>
          <AgreementGate>{children}</AgreementGate>
          <SiteFooter />
        </ClerkProvider>
      </body>
    </html>
  );
}
