import Link from "next/link";

import { cn } from "@/lib/utils";

/** The wordmark. Plain text on purpose: see DESIGN_SYSTEM.md. */
export function Brand({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cn("inline-flex items-center font-heading text-xl font-semibold tracking-tight pointer-coarse:min-h-11", className)}
    >
      Grasp
    </Link>
  );
}
