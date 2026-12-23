"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { AuthControls } from "@/components/auth-controls";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Overview" },
  { href: "/practice", label: "Practice" },
  { href: "/workings", label: "Workings" },
  { href: "/progress", label: "Progress" },
  { href: "/settings", label: "Settings" },
];

export function SiteHeader() {
  const pathname = usePathname();
  return (
    <header className="border-b border-rule">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-5 py-4 sm:px-8">
        <div className="flex items-center gap-8">
          <Link href="/" className="font-serif text-xl font-semibold tracking-tight">
            Grasp
          </Link>
          <nav aria-label="Main" className="flex items-center gap-5 text-sm">
            {links.map((l) => {
              const active = l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
              return (
                <Link
                  key={l.href}
                  href={l.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "border-b-2 py-1 transition-colors",
                    active
                      ? "border-ink font-medium text-ink"
                      : "border-transparent text-muted hover:text-ink",
                  )}
                >
                  {l.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <AuthControls />
      </div>
    </header>
  );
}
