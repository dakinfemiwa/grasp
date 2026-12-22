import Link from "next/link";

import { EvidenceOverview } from "@/components/evidence";
import { PracticePanel } from "@/components/practice-panel";
import { SiteHeader } from "@/components/site-header";
import { buttonVariants } from "@/components/ui/button";

export default function Home() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-5xl px-5 py-12 sm:px-8">
        <h1 className="max-w-2xl font-serif text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Mathematical modelling
        </h1>
        <p className="mt-4 max-w-xl leading-7 text-muted">
          Pure mathematics without calculus. Take a real situation, build a model, solve it and
          interpret the answer. Each step is marked against the skill it shows.
        </p>
        <Link href="/practice" className={`${buttonVariants()} mt-7`}>
          Start practising
        </Link>
        <PracticePanel />
        <EvidenceOverview />
      </main>
    </>
  );
}
