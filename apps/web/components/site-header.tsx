"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { AuthControls } from "@/components/auth-controls";
import { Brand } from "@/components/brand";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Overview" },
  { href: "/practice", label: "Practice" },
  { href: "/progress", label: "Progress" },
  { href: "/settings", label: "Settings" },
];

export function SiteHeader() {
  const pathname = usePathname();
  return (
    <header className="border-b border-rule">
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-sm focus:text-white"
      >
        Skip to content
      </a>
      {/* Phones: wordmark and account on one row, the four sections beneath. Wider: one row. */}
      <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-8 gap-y-1 px-5 pt-3 pb-1 sm:flex-nowrap sm:px-8 sm:py-4">
        <Brand />
        <nav aria-label="Main" className="order-last flex w-full justify-between text-sm sm:order-none sm:w-auto sm:justify-start sm:gap-5">
          {links.map((l) => {
            const active = l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
            return (
              // The link is taller than it looks on touch screens; the underline stays close to the word.
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className="group inline-flex items-center pointer-coarse:min-h-11"
              >
                <span
                  className={cn(
                    "border-b-2 py-1 transition-colors",
                    active ? "border-ink font-medium text-ink" : "border-transparent text-muted group-hover:text-ink",
                  )}
                >
                  {l.label}
                </span>
              </Link>
            );
          })}
        </nav>
        <div className="ml-auto" data-testid="account">
          <AuthControls />
        </div>
      </div>
    </header>
  );
}
