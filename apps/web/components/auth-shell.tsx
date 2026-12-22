import Link from "next/link";
import type { ReactNode } from "react";

export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <main className="grid min-h-screen place-items-center px-4 py-10">
      <div className="flex w-full max-w-md flex-col items-center gap-5">
        <Link href="/" className="font-serif text-3xl font-semibold tracking-tight">
          Grasp
        </Link>
        <p className="text-center text-sm leading-6 text-muted">
          A-level Maths modelling practice. An account keeps a record of what you have attempted.
        </p>
        {children}
      </div>
    </main>
  );
}
