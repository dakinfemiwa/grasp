import { CircleAlert } from "lucide-react";

import { cn } from "@/lib/utils";

/** Something went wrong and the student needs to know. Announced to screen readers. */
export function ErrorNotice({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <p
      role="alert"
      className={cn("flex gap-2.5 rounded-md border border-bad/30 bg-bad-soft px-4 py-3 text-sm leading-6 text-bad", className)}
    >
      <CircleAlert aria-hidden className="mt-1 size-4 shrink-0" />
      <span className="min-w-0 break-words">{children}</span>
    </p>
  );
}
