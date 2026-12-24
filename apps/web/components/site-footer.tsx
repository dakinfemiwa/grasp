import Link from "next/link";

const links = [
  { href: "/terms", label: "Terms and conditions" },
  { href: "/privacy", label: "Privacy policy" },
  { href: "/cookies", label: "Cookie policy" },
];

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-rule">
      <nav aria-label="Legal" className="mx-auto flex max-w-5xl flex-wrap gap-x-6 px-5 py-4 text-sm text-muted sm:px-8">
        {links.map((l) => (
          <Link key={l.href} href={l.href} className="inline-flex items-center py-1 hover:text-ink pointer-coarse:min-h-11">
            {l.label}
          </Link>
        ))}
      </nav>
    </footer>
  );
}
