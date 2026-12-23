import { Suspense } from "react";

import { SiteHeader } from "@/components/site-header";
import { WorkingsSession } from "@/components/workings/workings-session";

export default function WorkingsPage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Show your working</h1>
        <p className="mt-3 max-w-xl leading-7 text-muted">
          Solve an equation one line at a time. Each line is checked against the one before it and
          against the original question. Any valid route is fine.
        </p>
        <div className="mt-8">
          <Suspense fallback={<p className="text-sm text-muted">Loading…</p>}>
            <WorkingsSession />
          </Suspense>
        </div>
      </main>
    </>
  );
}
