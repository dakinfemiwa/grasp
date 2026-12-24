import type { ReactNode } from "react";

import { Brand } from "@/components/brand";

export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <main className="grid flex-1 place-items-center px-5 py-10">
      <div className="flex w-full max-w-md flex-col items-center gap-5">
        <Brand className="text-3xl" />
        <p className="text-center text-sm leading-6 text-muted">
          GCSE and A Level maths practice. An account keeps a record of what you have attempted.
        </p>
        {children}
      </div>
    </main>
  );
}
