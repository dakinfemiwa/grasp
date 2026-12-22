import { PracticeSession } from "@/components/practice/practice-session";
import { SiteHeader } from "@/components/site-header";

export default function PracticePage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Modelling practice</h1>
        <p className="mt-3 max-w-xl leading-7 text-muted">
          Build a model from a situation, solve it and interpret the result. Each step is marked
          separately, so you can see which modelling skill needs work.
        </p>
        <div className="mt-8">
          <PracticeSession />
        </div>
      </main>
    </>
  );
}
