"use client";

import Link from "next/link";
import { useState, useSyncExternalStore } from "react";

import { ageFrom, BLOCK_KEY, BORN_KEY, MINIMUM_AGE } from "@/components/agreement/age";
import { DateOfBirth } from "@/components/agreement/date-of-birth";
import { Button } from "@/components/ui/button";

const listeners = new Set<() => void>();
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
function step(): "blocked" | "passed" | "ask" {
  if (localStorage.getItem(BLOCK_KEY)) return "blocked";
  return sessionStorage.getItem(BORN_KEY) ? "passed" : "ask";
}

/** Asks for age before the account form is shown. The API checks it again before giving any access. */
export function SignUpAgeStep({ children }: { children: React.ReactNode }) {
  const state = useSyncExternalStore(subscribe, step, () => null);
  const [born, setBorn] = useState("");

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (ageFrom(born) < MINIMUM_AGE) localStorage.setItem(BLOCK_KEY, "1");
    else sessionStorage.setItem(BORN_KEY, born);
    listeners.forEach((l) => l());
  }

  if (state === null) return null;
  if (state === "passed") return <>{children}</>;
  if (state === "blocked")
    return (
      <p role="alert" className="text-center text-sm leading-6">
        Sorry, you can’t create a Grasp account yet.
      </p>
    );
  return (
    <form onSubmit={submit} className="w-full space-y-4">
      <h1 className="font-serif text-xl font-semibold">Before you create an account</h1>
      <DateOfBirth value={born} onChange={setBorn} />
      <Button type="submit" disabled={!born}>
        Continue
      </Button>
      <p className="text-sm text-muted">
        Already have an account?{" "}
        <Link href="/sign-in" className="text-accent underline underline-offset-4">
          Sign in
        </Link>
      </p>
    </form>
  );
}
